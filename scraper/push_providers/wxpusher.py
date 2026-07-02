"""
WxPusher 推送集成
https://wxpusher.zjiecode.com

免费的微信推送服务，支持：
- 通过微信公众号推送消息到用户手机
- Markdown 格式消息
- iOS + Android 通用

使用方式：
1. 在 wxpusher.zjiecode.com 注册并创建应用
2. 获取 APP_TOKEN
3. 用户扫描应用二维码关注后获得 UID
"""

import os
import httpx
import time

WXPUSHER_API = "https://wxpusher.zjiecode.com/api"
WXPUSHER_SEND = f"{WXPUSHER_API}/send/message"
WXPUSHER_QUERY = f"{WXPUSHER_API}/send/query"


def get_app_token() -> str:
    """获取 WxPusher APP_TOKEN"""
    token = os.environ.get("WXPUSHER_APP_TOKEN", "")
    if not token:
        raise RuntimeError("请设置环境变量 WXPUSHER_APP_TOKEN")
    return token


def send_message(
    content: str,
    summary: str,
    uids: list[str],
    url: str = "",
    content_type: int = 3,
) -> dict:
    """
    发送 WxPusher 消息。

    参数:
        content: 消息正文（支持 Markdown，当 content_type=3 时）
        summary: 消息摘要（显示在通知栏）
        uids: 目标用户 UID 列表
        url: 点击消息跳转的链接（可选）
        content_type: 1=纯文本, 2=HTML, 3=Markdown

    返回: API 响应
    """
    if not uids:
        return {"code": -1, "msg": "no uids provided"}

    token = get_app_token()
    payload = {
        "appToken": token,
        "content": content,
        "summary": summary,
        "contentType": content_type,
        "uids": uids,
    }
    if url:
        payload["url"] = url

    try:
        resp = httpx.post(
            WXPUSHER_SEND,
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        print(f"  [WxPusher] 发送失败: {e}")
        return {"code": -1, "msg": str(e)}


def build_daily_summary_content(
    new_jobs: list[dict],
    app_url: str,
    max_items: int = 10,
) -> str:
    """
    构建每日招聘信息摘要（Markdown 格式）。

    参数:
        new_jobs: 匹配用户关键词的新岗位列表
        app_url: PWA 应用地址
        max_items: 最多展示的条目数
    """
    if not new_jobs:
        return ""

    total = len(new_jobs)
    display_jobs = new_jobs[:max_items]

    lines = [
        f"## 📋 今日新增招聘信息 ({total}条)\n",
    ]

    for job in display_jobs:
        company = job.get("company", "未知公司")
        title = job.get("title", "未知岗位")
        location = job.get("location", "")
        deadline = job.get("deadline", "")
        job_id = job.get("id", "")

        loc_str = f" 📍{location}" if location else ""
        dl_str = f" ⏰截止: {deadline}" if deadline else ""

        detail_url = f"{app_url}/job/{job_id}" if job_id else app_url
        lines.append(f"- **{company}** - {title}{loc_str}{dl_str}  \\n  [查看详情]({detail_url})")

    if total > max_items:
        lines.append(f"\n> ... 还有 {total - max_items} 条，[点击查看全部]({app_url})")

    lines.append(f"\n---\n💡 回复关键词设置过滤条件，精准获取感兴趣的岗位")

    return "\n".join(lines)


def build_deadline_reminder_content(expiring_jobs: list[dict], app_url: str) -> str:
    """构建截止日期提醒消息"""
    if not expiring_jobs:
        return ""

    lines = [
        f"## ⚠️ 即将截止 ({len(expiring_jobs)}条)\n",
        "以下岗位将在 **3天内** 截止投递：\n",
    ]

    for job in expiring_jobs[:8]:
        company = job.get("company", "未知公司")
        title = job.get("title", "未知岗位")
        deadline = job.get("deadline", "")
        job_id = job.get("id", "")

        detail_url = f"{app_url}/job/{job_id}" if job_id else app_url
        lines.append(f"- **{company}** - {title}  \\n  ⏰ 截止: {deadline}  \\n  [查看详情]({detail_url})")

    return "\n".join(lines)


def get_subscribed_users(client) -> list[dict]:
    """从数据库获取所有订阅了 WxPusher 推送的用户"""
    try:
        resp = (
            client.table("user_filters")
            .select("*")
            .eq("push_enabled", True)
            .not_.is_("wxpusher_uid", None)
            .execute()
        )
        return resp.data or []
    except Exception as e:
        print(f"  [WxPusher] 获取订阅用户失败: {e}")
        return []


def send_to_all_users(
    client,
    new_jobs: list[dict],
    app_url: str,
    push_type: str = "daily_new",
):
    """
    向所有订阅用户推送消息。

    push_type:
        - "daily_new": 当日新增摘要
        - "deadline": 截止提醒
    """
    users = get_subscribed_users(client)
    if not users:
        print("  [WxPusher] 没有已订阅的用户，跳过推送")
        return {"sent": 0, "skipped": 0, "errors": 0}

    stats = {"sent": 0, "skipped": 0, "errors": 0}

    for user in users:
        uid = user.get("wxpusher_uid")
        if not uid:
            stats["skipped"] += 1
            continue

        # 按用户关键词过滤
        keywords = user.get("keywords", [])
        exclude_keywords = user.get("exclude_keywords", [])
        locations = user.get("locations", [])

        if push_type == "daily_new":
            filtered_jobs = filter_jobs_by_user(new_jobs, keywords, exclude_keywords, locations)
            if not filtered_jobs:
                stats["skipped"] += 1
                continue
            content = build_daily_summary_content(filtered_jobs, app_url)
            summary = f"新增{len(filtered_jobs)}条招聘信息"
        elif push_type == "deadline":
            content = build_deadline_reminder_content(new_jobs, app_url)
            summary = f"{len(new_jobs)}个岗位即将截止"
        else:
            content = build_daily_summary_content(new_jobs, app_url)
            summary = f"新增{len(new_jobs)}条招聘信息"

        if not content:
            stats["skipped"] += 1
            continue

        result = send_message(content, summary, [uid])
        if result.get("code") == 1000:
            stats["sent"] += 1
            # 记录推送日志
            try:
                job_ids = [j.get("id", "") for j in (filtered_jobs if push_type == "daily_new" else new_jobs)]
                client.table("push_log").insert({
                    "user_token": user.get("user_token", ""),
                    "job_ids": job_ids,
                    "push_type": push_type,
                    "channel": "wxpusher",
                    "status": "sent",
                }).execute()
            except Exception:
                pass
        else:
            stats["errors"] += 1
            print(f"  [WxPusher] 用户 {uid[:8]}... 推送失败: {result.get('msg')}")

        # WxPusher 限制 1 QPS，加延迟
        time.sleep(1.2)

    print(f"  [WxPusher] 推送完成: 成功 {stats['sent']}, 跳过 {stats['skipped']}, 失败 {stats['errors']}")
    return stats


def filter_jobs_by_user(
    jobs: list[dict],
    keywords: list[str],
    exclude_keywords: list[str],
    locations: list[str],
) -> list[dict]:
    """
    按用户设置的关键词过滤岗位。

    - keywords: 岗位标题或公司名中包含任一关键词即匹配
    - exclude_keywords: 排除包含这些词的结果
    - locations: 工作地点筛选
    """
    if not keywords and not locations:
        return jobs  # 无过滤条件，返回全部

    filtered = []
    for job in jobs:
        title = job.get("title", "")
        company = job.get("company", "")
        desc = job.get("description", "")
        location = job.get("location", "")

        # 检查排除关键词
        if exclude_keywords:
            text = f"{title} {company} {desc}"
            if any(kw.lower() in text.lower() for kw in exclude_keywords):
                continue

        # 检查地点
        if locations:
            if not any(loc in location for loc in locations):
                continue

        # 检查关键词
        if keywords:
            text = f"{title} {company}"
            if any(kw.lower() in text.lower() for kw in keywords):
                filtered.append(job)
        else:
            filtered.append(job)

    return filtered
