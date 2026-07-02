"""
PWA Web Push 推送模块

使用 Web Push API 向订阅了推送的 Android 浏览器用户发送通知。
依赖 pywebpush 库。

iOS Safari 不支持 Web Push API —— 此模块仅对 Android Chrome/Edge 生效。
"""

import os
import json
from supabase import Client


def get_vapid_claims() -> dict:
    """获取 VAPID 配置"""
    private_key = os.environ.get("VAPID_PRIVATE_KEY", "")
    email = os.environ.get("VAPID_EMAIL", "mailto:admin@example.com")

    if not private_key:
        raise RuntimeError("请设置环境变量 VAPID_PRIVATE_KEY")

    return {
        "vapid_private_key": private_key,
        "vapid_claims": {"sub": email},
    }


def get_active_subscriptions(client: Client, user_token: str = None) -> list[dict]:
    """获取活跃的 PWA 推送订阅"""
    try:
        query = client.table("push_subscriptions").select("*").eq("is_active", True)
        if user_token:
            query = query.eq("user_token", user_token)
        resp = query.execute()
        return resp.data or []
    except Exception as e:
        print(f"  [WebPush] 获取订阅失败: {e}")
        return []


def send_webpush(subscription_info: dict, payload: dict) -> bool:
    """
    向单个订阅发送 Web Push 通知。

    参数:
        subscription_info: PushSubscription 对象（含 endpoint, keys）
        payload: 通知内容 {title, body, icon, url}

    返回: 是否成功
    """
    try:
        from pywebpush import webpush, WebPushException

        vapid = get_vapid_claims()

        webpush(
            subscription_info=subscription_info,
            data=json.dumps(payload),
            vapid_private_key=vapid["vapid_private_key"],
            vapid_claims=vapid["vapid_claims"],
        )
        return True

    except WebPushException as ex:
        if hasattr(ex, "response") and ex.response is not None:
            status = ex.response.status_code
            # 410 = 订阅已过期
            if status == 410:
                return "expired"
        print(f"  [WebPush] 发送失败: {ex}")
        return False
    except ImportError:
        print("  [WebPush] pywebpush 未安装，跳过")
        return False
    except Exception as e:
        print(f"  [WebPush] 发送失败: {e}")
        return False


def send_bulk_webpush(client: Client, new_jobs: list[dict], app_url: str, push_type: str = "daily_new") -> dict:
    """
    向所有 Web Push 订阅者批量发送通知。

    注意：Web Push 的消息体很小，通常只发标题摘要并引导用户打开 PWA。
    """
    subscriptions = get_active_subscriptions(client)
    if not subscriptions:
        print("  [WebPush] 没有活跃的订阅，跳过")
        return {"sent": 0, "skipped": 0, "expired": 0, "errors": 0}

    stats = {"sent": 0, "skipped": 0, "expired": 0, "errors": 0}

    if push_type == "daily_new":
        title = f"📋 {len(new_jobs)} 条新招聘信息"
        body_parts = []
        for job in new_jobs[:5]:
            body_parts.append(f"{job.get('company', '')} - {job.get('title', '')}")
        body = "\n".join(body_parts)
        if len(new_jobs) > 5:
            body += f"\n... 还有 {len(new_jobs) - 5} 条"
    elif push_type == "deadline":
        title = f"⏰ {len(new_jobs)} 个岗位即将截止"
        body = "点击查看即将截止的岗位详情"
    else:
        title = f"📋 {len(new_jobs)} 条新招聘信息"
        body = "点击查看详情"

    for sub in subscriptions:
        try:
            subscription_info = sub.get("subscription", {})
            if not subscription_info:
                stats["skipped"] += 1
                continue

            payload = {
                "title": title,
                "body": body,
                "icon": f"{app_url}/icon-192.png",
                "badge": f"{app_url}/icon-192.png",
                "data": {"url": app_url, "type": push_type},
                "requireInteraction": False,
            }

            result = send_webpush(subscription_info, payload)

            if result == "expired":
                stats["expired"] += 1
                # 标记订阅失效
                client.table("push_subscriptions").update({"is_active": False}).eq(
                    "id", sub["id"]
                ).execute()
            elif result:
                stats["sent"] += 1
                # 更新最后使用时间
                client.table("push_subscriptions").update(
                    {"last_used_at": "now()"}
                ).eq("id", sub["id"]).execute()
            else:
                stats["errors"] += 1

        except Exception as e:
            print(f"  [WebPush] 处理订阅出错: {e}")
            stats["errors"] += 1

    print(f"  [WebPush] 推送完成: 成功 {stats['sent']}, 过期 {stats['expired']}, 跳过 {stats['skipped']}, 失败 {stats['errors']}")
    return stats
