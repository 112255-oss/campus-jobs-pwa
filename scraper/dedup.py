"""
三级去重算法

在同一家公司于两所大学发布相同招聘信息时，自动识别并合并。

去重策略：
  L1 - 精确匹配：标准化后的 "公司名|岗位名" 哈希
  L2 - 模糊匹配：前缀匹配 + 文本相似度 > 75%
  L3 - 语义指纹：公司名前4字 + 岗位关键词 + 地点的 MD5
"""

import re
import hashlib
from difflib import SequenceMatcher


def normalize(text: str) -> str:
    """标准化文本，用于对比"""
    if not text:
        return ""
    text = text.lower().strip()
    # 移除多余空白
    text = re.sub(r"\s+", " ", text)
    # 移除特殊字符，保留中文、英文、数字
    text = re.sub(r"[^\w一-鿿]", "", text)
    return text


def _shorten(text: str, max_len: int) -> str:
    """截取文本前 max_len 个字符"""
    if not text:
        return ""
    return text[:max_len] if len(text) > max_len else text


def generate_dedup_keys(job: dict) -> list[str]:
    """
    为一条招聘信息生成多级去重键。

    返回 [L1_key, L2_key, L3_key]
    """
    company_norm = normalize(job.get("company", ""))
    title_norm = normalize(job.get("title", ""))
    location_norm = normalize(job.get("location", ""))

    keys = []

    # L1: 精确匹配键
    keys.append(f"L1:{company_norm}|{title_norm}")

    # L2: 模糊匹配键（取前几个字符）
    company_short = _shorten(company_norm, 6)
    title_short = _shorten(title_norm, 8)
    keys.append(f"L2:{company_short}|{title_short}")

    # L3: 语义指纹
    fp_text = f"{_shorten(company_norm, 4)}|{_shorten(title_norm, 6)}|{_shorten(location_norm, 4)}"
    fp_hash = hashlib.md5(fp_text.encode()).hexdigest()[:12]
    keys.append(f"L3:{fp_hash}")

    return keys


def check_duplicate(new_job: dict, existing_jobs: list[dict]) -> dict | None:
    """
    检查 new_job 是否与 existing_jobs 中的某条重复。

    返回:
        None  -> 不重复，新数据
        dict   -> 与之重复的已有记录
    """
    if not existing_jobs:
        return None

    new_keys = set(generate_dedup_keys(new_job))

    for existing in existing_jobs:
        existing_keys = set(generate_dedup_keys(existing))

        # L1 碰撞检查
        l1_new = {k for k in new_keys if k.startswith("L1:")}
        l1_existing = {k for k in existing_keys if k.startswith("L1:")}
        if l1_new & l1_existing:
            return existing

        # L2 碰撞 + 相似度确认
        l2_new = {k for k in new_keys if k.startswith("L2:")}
        l2_existing = {k for k in existing_keys if k.startswith("L2:")}
        if l2_new & l2_existing:
            title_sim = SequenceMatcher(
                None,
                normalize(new_job.get("title", "")),
                normalize(existing.get("title", "")),
            ).ratio()
            company_sim = SequenceMatcher(
                None,
                normalize(new_job.get("company", "")),
                normalize(existing.get("company", "")),
            ).ratio()
            if title_sim > 0.75 and company_sim > 0.7:
                return existing

        # L3 碰撞 + 高阈值确认
        l3_new = {k for k in new_keys if k.startswith("L3:")}
        l3_existing = {k for k in existing_keys if k.startswith("L3:")}
        if l3_new & l3_existing:
            title_sim = SequenceMatcher(
                None,
                normalize(new_job.get("title", "")),
                normalize(existing.get("title", "")),
            ).ratio()
            company_sim = SequenceMatcher(
                None,
                normalize(new_job.get("company", "")),
                normalize(existing.get("company", "")),
            ).ratio()
            if title_sim > 0.85 and company_sim > 0.8:
                return existing

    return None


def merge_duplicate(existing_job: dict, new_job: dict) -> dict:
    """
    合并重复的招聘信息：将新来源添加到已有记录。

    - 追加 source_urls
    - 追加 source_systems
    - 合并 raw_data
    - 保留更完整的 description
    """
    merged = dict(existing_job)

    # 合并来源 URL
    existing_urls = set(existing_job.get("source_urls", []))
    new_urls = set(new_job.get("source_urls", []))
    merged["source_urls"] = list(existing_urls | new_urls)

    # 合并来源系统
    existing_systems = set(existing_job.get("source_systems", []))
    new_systems = set(new_job.get("source_systems", []))
    merged["source_systems"] = list(existing_systems | new_systems)

    # 保留更长的描述
    existing_desc = existing_job.get("description", "") or ""
    new_desc = new_job.get("description", "") or ""
    if len(new_desc) > len(existing_desc):
        merged["description"] = new_desc

    # 合并 deadline（取更早的）
    existing_deadline = existing_job.get("deadline")
    new_deadline = new_job.get("deadline")
    if new_deadline and (not existing_deadline or new_deadline < existing_deadline):
        merged["deadline"] = new_deadline

    return merged
