#!/usr/bin/env python3
"""
推送调度模块

在爬虫运行完成后执行，负责：
  1. 查询今日新增的岗位
  2. 检查即将截止的岗位
  3. 分别通过 WxPusher 和 Web Push 推送给用户

用法:
  python send_push.py [--type daily_new|deadline|all]
"""

import os
import sys
from datetime import date, datetime, timedelta
from supabase import create_client, Client

from push_providers.wxpusher import send_to_all_users
from push_providers.webpush import send_bulk_webpush


def get_client() -> Client:
    """获取 Supabase 客户端"""
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_KEY")
    if not url or not key:
        raise RuntimeError("请设置环境变量 SUPABASE_URL 和 SUPABASE_SERVICE_KEY")
    return create_client(url, key)


def get_app_url() -> str:
    """获取应用地址"""
    return os.environ.get("APP_URL", "http://localhost:5173")


def fetch_today_new_jobs(client: Client) -> list[dict]:
    """获取今日新增的岗位"""
    today = date.today().isoformat()
    try:
        resp = (
            client.table("jobs")
            .select("*")
            .eq("year_tag", 2027)
            .eq("is_active", True)
            .gte("first_seen_at", f"{today}T00:00:00Z")
            .order("first_seen_at", desc=True)
            .limit(200)
            .execute()
        )
        return resp.data or []
    except Exception as e:
        print(f"  [推送] 查询今日新增失败: {e}")
        return []


def fetch_expiring_jobs(client: Client, days: int = 3) -> list[dict]:
    """获取即将截止的岗位（days 天内）"""
    today = date.today()
    deadline_max = today + timedelta(days=days)

    try:
        resp = (
            client.table("jobs")
            .select("*")
            .eq("year_tag", 2027)
            .eq("is_active", True)
            .not_.is_("deadline", None)
            .gte("deadline", today.isoformat())
            .lte("deadline", deadline_max.isoformat())
            .order("deadline")
            .limit(100)
            .execute()
        )
        return resp.data or []
    except Exception as e:
        print(f"  [推送] 查询截止提醒失败: {e}")
        return []


def main():
    push_type = "all"
    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg.startswith("--type="):
            push_type = arg.split("=", 1)[1]
        elif arg in ("daily_new", "deadline", "all"):
            push_type = arg

    print("=" * 50)
    print(f"  推送调度 - 类型: {push_type}")
    print("=" * 50)

    client = get_client()
    app_url = get_app_url()

    if push_type in ("daily_new", "all"):
        # 当日新增推送
        print("\n[1/2] 当日新增推送...")
        today_jobs = fetch_today_new_jobs(client)
        print(f"  今日新增: {len(today_jobs)} 条")

        if today_jobs:
            print("  → WxPusher 推送...")
            wxpusher_send(client, today_jobs, app_url, "daily_new")

            print("  → Web Push 推送...")
            send_bulk_webpush(client, today_jobs, app_url, "daily_new")
        else:
            print("  今日无新增岗位，跳过推送")

    if push_type in ("deadline", "all"):
        # 截止提醒推送
        print("\n[2/2] 截止提醒推送...")
        expiring_jobs = fetch_expiring_jobs(client, days=3)
        print(f"  即将截止: {len(expiring_jobs)} 条")

        if expiring_jobs:
            print("  → WxPusher 推送...")
            wxpusher_send(client, expiring_jobs, app_url, "deadline")

            print("  → Web Push 推送...")
            send_bulk_webpush(client, expiring_jobs, app_url, "deadline")
        else:
            print("  无即将截止的岗位，跳过推送")

    print("\n" + "=" * 50)
    print("  推送调度完成")
    print("=" * 50)


if __name__ == "__main__":
    main()
