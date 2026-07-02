"""
Supabase 数据存储模块
负责将爬取的招聘信息写入数据库，处理去重和合并。
"""

import os
from datetime import date
from supabase import create_client, Client

from dedup import generate_dedup_keys, check_duplicate, merge_duplicate


def get_client() -> Client:
    """获取 Supabase 客户端（使用 service_role key 绕过 RLS）"""
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_KEY")
    if not url or not key:
        raise RuntimeError("请设置环境变量 SUPABASE_URL 和 SUPABASE_SERVICE_KEY")
    return create_client(url, key)


def fetch_existing_jobs(client: Client, year_tag: int = 2027) -> list[dict]:
    """获取数据库中已有的招聘信息（用于内存去重对比）"""
    all_jobs = []
    offset = 0
    limit = 1000

    while True:
        resp = (
            client.table("jobs")
            .select("id,dedup_key_l1,title,company,location,description,deadline,source_urls,source_systems")
            .eq("year_tag", year_tag)
            .eq("is_active", True)
            .range(offset, offset + limit - 1)
            .execute()
        )
        rows = resp.data or []
        all_jobs.extend(rows)
        if len(rows) < limit:
            break
        offset += limit

    return all_jobs


def insert_job(client: Client, job: dict) -> dict | None:
    """
    插入一条新招聘信息。
    返回插入的记录，失败返回 None。
    """
    dedup_keys = generate_dedup_keys(job)

    record = {
        "dedup_key_l1": dedup_keys[0].replace("L1:", ""),
        "title": job.get("title", ""),
        "company": job.get("company", ""),
        "location": job.get("location", ""),
        "job_type": job.get("job_type", ""),
        "description": job.get("description", ""),
        "post_date": job.get("post_date"),
        "deadline": job.get("deadline"),
        "source_urls": job.get("source_urls", [job.get("detail_url", "")]),
        "source_systems": job.get("source_systems", [job.get("source_system", "")]),
        "salary": job.get("salary", ""),
        "education_req": job.get("education_req", ""),
        "raw_data": job.get("raw_data", {}),
        "year_tag": 2027,
    }

    # 过滤空值
    record = {k: v for k, v in record.items() if v is not None and v != ""}

    try:
        resp = client.table("jobs").insert(record).execute()
        if resp.data:
            return resp.data[0]
    except Exception as e:
        # 可能是唯一键冲突，忽略
        error_msg = str(e)
        if "duplicate" in error_msg.lower() or "unique" in error_msg.lower():
            pass
        else:
            print(f"  [存储] 插入失败: {e}")

    return None


def update_job_sources(client: Client, job_id: str, source_urls: list[str], source_systems: list[str], description: str = "", deadline: str = None):
    """更新已有记录的来源链接和描述"""
    updates = {
        "source_urls": source_urls,
        "source_systems": source_systems,
        "last_updated_at": "now()",
    }
    if description:
        updates["description"] = description
    if deadline:
        updates["deadline"] = deadline

    try:
        client.table("jobs").update(updates).eq("id", job_id).execute()
    except Exception as e:
        print(f"  [存储] 更新失败: {e}")


def store_jobs(jobs: list[dict]) -> dict:
    """
    批量存储招聘信息，处理去重。

    返回统计信息:
        { "new": N, "duplicates": N, "errors": N }
    """
    client = get_client()
    stats = {"new": 0, "duplicates": 0, "errors": 0}

    print(f"[存储] 正在加载已有数据用于去重对比...")
    existing_jobs = fetch_existing_jobs(client)
    print(f"[存储] 已有 {len(existing_jobs)} 条记录")

    for i, job in enumerate(jobs):
        try:
            # 确保 source_urls 和 source_systems 为数组
            if "source_urls" not in job:
                job["source_urls"] = [job.get("detail_url", "")]
            if "source_systems" not in job:
                job["source_systems"] = [job.get("source_system", "")]

            # 检查重复
            duplicate = check_duplicate(job, existing_jobs)

            if duplicate:
                # 合并并更新
                merged = merge_duplicate(duplicate, job)
                update_job_sources(
                    client,
                    duplicate["id"],
                    merged["source_urls"],
                    merged["source_systems"],
                    merged.get("description", ""),
                    merged.get("deadline"),
                )
                stats["duplicates"] += 1
                # 更新内存缓存
                for idx, ej in enumerate(existing_jobs):
                    if ej["id"] == duplicate["id"]:
                        existing_jobs[idx] = merged
                        break
            else:
                # 新记录，插入
                result = insert_job(client, job)
                if result:
                    stats["new"] += 1
                    # 加入内存缓存
                    existing_jobs.append(result)
                else:
                    stats["errors"] += 1

            if (i + 1) % 50 == 0:
                print(f"  [存储] 进度: {i + 1}/{len(jobs)} (新增 {stats['new']}, 重复 {stats['duplicates']})")

        except Exception as e:
            print(f"  [存储] 处理第 {i+1} 条时出错: {e}")
            stats["errors"] += 1

    print(f"[存储] 完成。新增 {stats['new']} 条，重复合并 {stats['duplicates']} 条，出错 {stats['errors']} 条")
    return stats


def record_daily_stats(sxu_count: int, tyut_count: int, new_count: int, dup_count: int):
    """记录每日爬取统计"""
    client = get_client()
    today = date.today().isoformat()

    record = {
        "date": today,
        "new_jobs": new_count,
        "sxu_count": sxu_count,
        "tyut_count": tyut_count,
        "dedup_skipped": dup_count,
    }

    try:
        client.table("daily_stats").upsert(record, on_conflict="date").execute()
    except Exception as e:
        print(f"  [统计] 记录失败: {e}")
