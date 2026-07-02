#!/usr/bin/env python3
"""
校园招聘信息聚合器 - 主入口

每天定时运行，执行以下流程：
  1. 爬取山西大学就业创业网
  2. 爬取太原理工大学就业服务网
  3. 去重合并
  4. 存入 Supabase 数据库
  5. 记录每日统计

用法:
  python main.py
"""

import sys
from sources import scrape_sxu, scrape_tyut
from store import store_jobs, record_daily_stats


def main():
    print("=" * 50)
    print("  校园招聘信息聚合器 - 开始运行")
    print("=" * 50)

    # 1. 爬取山大
    print("\n[1/4] 爬取山西大学就业创业网...")
    sxu_jobs = scrape_sxu()

    # 2. 爬取太原理工
    print("\n[2/4] 爬取太原理工大学就业服务网...")
    tyut_jobs = scrape_tyut()

    # 3. 合并所有岗位
    all_jobs = sxu_jobs + tyut_jobs
    print(f"\n[3/4] 合并结果: 山大 {len(sxu_jobs)} 条 + 理工 {len(tyut_jobs)} 条 = 共 {len(all_jobs)} 条")

    if not all_jobs:
        print("未获取到任何招聘信息，可能是2027年数据尚未发布。")
        record_daily_stats(len(sxu_jobs), len(tyut_jobs), 0, 0)
        print("=" * 50)
        return

    # 4. 存储（含去重）
    print("\n[4/4] 存储到数据库（含去重合并）...")
    stats = store_jobs(all_jobs)

    # 5. 记录统计
    record_daily_stats(
        sxu_count=len(sxu_jobs),
        tyut_count=len(tyut_jobs),
        new_count=stats["new"],
        dup_count=stats["duplicates"],
    )

    print("\n" + "=" * 50)
    print(f"  运行完成！新增 {stats['new']} 条，合并重复 {stats['duplicates']} 条")
    print("=" * 50)


if __name__ == "__main__":
    main()
