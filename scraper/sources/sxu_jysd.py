"""
山西大学就业创业网 (jysd.com 平台) 爬虫
URL: https://sxu.jysd.com/campus

jysd.com 是国内高校常用的标准化就业服务平台。
此爬虫尝试多种接口策略获取招聘数据。
"""

import re
import httpx
from datetime import datetime, date
from bs4 import BeautifulSoup
from typing import Optional

BASE_URL = "https://sxu.jysd.com"
CAMPUS_URL = f"{BASE_URL}/campus"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": CAMPUS_URL,
}


def _build_detail_url(relative_url: str) -> str:
    """将相对链接转为绝对链接"""
    if not relative_url:
        return ""
    if relative_url.startswith("http"):
        return relative_url
    if relative_url.startswith("/"):
        return f"{BASE_URL}{relative_url}"
    return f"{BASE_URL}/{relative_url}"


def _parse_date(date_str: str) -> Optional[str]:
    """解析日期字符串，返回 YYYY-MM-DD 格式"""
    if not date_str:
        return None
    date_str = date_str.strip()
    patterns = [
        (r"(\d{4})-(\d{2})-(\d{2})", "%Y-%m-%d"),
        (r"(\d{4})/(\d{2})/(\d{2})", "%Y/%m/%d"),
        (r"(\d{4})年(\d{1,2})月(\d{1,2})日", "%Y年%m月%d日"),
    ]
    for pattern, fmt in patterns:
        m = re.search(pattern, date_str)
        if m:
            try:
                return datetime.strptime(m.group(0), fmt).strftime("%Y-%m-%d")
            except ValueError:
                pass
    return date_str


def _extract_detail_content(detail_url: str, client: httpx.Client) -> str:
    """爬取详情页内容 HTML"""
    try:
        resp = client.get(detail_url, headers={**HEADERS, "X-Requested-With": ""}, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        # jysd.com 常见详情内容选择器（按优先级尝试）
        selectors = [
            ".job-detail",
            ".job-detail-content",
            ".detail-content",
            ".content-box",
            ".article-content",
            ".recruit-detail",
            ".main-content",
            "article",
        ]
        for sel in selectors:
            content = soup.select_one(sel)
            if content and len(content.get_text(strip=True)) > 30:
                # 清除脚本和样式
                for tag in content.find_all(["script", "style"]):
                    tag.decompose()
                return str(content)

        # 回退：取 body 主要内容
        body = soup.find("body")
        if body:
            for tag in body.find_all(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            return str(body)

        return ""
    except Exception:
        return ""


def scrape_jysd_api(client: httpx.Client) -> list[dict]:
    """
    策略一：尝试调用 jysd.com 常见 JSON API 接口
    """
    api_candidates = [
        f"{BASE_URL}/campus/getJobList",
        f"{BASE_URL}/campus/loadCalendarData",
        f"{BASE_URL}/jobfair/loadJobFairList",
        f"{BASE_URL}/campus/getRecruitList",
        f"{BASE_URL}/campus/queryJobList",
    ]

    all_jobs = []

    for api_url in api_candidates:
        try:
            page = 1
            while page <= 50:
                payload = {"page": page, "size": 20, "rows": 20}
                resp = client.post(api_url, json=payload, headers=HEADERS, timeout=15)

                if resp.status_code != 200:
                    break

                ct = resp.headers.get("content-type", "")
                if "json" not in ct:
                    # 可能返回了 HTML，尝试解析
                    break

                data = resp.json()
                # jysd.com 常见响应结构
                rows = (
                    data.get("data", {}).get("list")
                    or data.get("data", {}).get("rows")
                    or data.get("data")
                    or data.get("rows")
                    or data.get("list")
                    or []
                )
                if isinstance(rows, dict):
                    rows = rows.get("list") or rows.get("rows") or rows.get("records") or []

                if not rows:
                    break

                for item in rows:
                    job = {
                        "title": item.get("title") or item.get("jobName") or item.get("positionName", ""),
                        "company": item.get("company") or item.get("companyName") or item.get("orgName", ""),
                        "location": item.get("location") or item.get("workPlace") or item.get("city", ""),
                        "job_type": item.get("jobType") or item.get("recruitType", ""),
                        "post_date": _parse_date(item.get("publishDate") or item.get("createTime") or item.get("date", "")),
                        "deadline": _parse_date(item.get("deadline") or item.get("endDate") or item.get("expireDate", "")),
                        "salary": item.get("salary") or item.get("salaryDesc", ""),
                        "education_req": item.get("education") or item.get("degree", ""),
                        "detail_url": _build_detail_url(item.get("url") or item.get("link") or item.get("detailUrl", "")),
                        "source_system": "sxu_jysd",
                        "raw_data": item,
                    }
                    if job["title"] and job["company"]:
                        all_jobs.append(job)

                if len(rows) < 20:
                    break
                page += 1

            if all_jobs:
                # 找到了可用接口，停止尝试其他
                break
        except Exception:
            continue

    return all_jobs


def scrape_jysd_html(client: httpx.Client) -> list[dict]:
    """
    策略二：从 HTML 页面解析招聘列表（API 不可用时的回退方案）
    """
    all_jobs = []
    page = 1

    while page <= 50:
        try:
            url = f"{CAMPUS_URL}?page={page}" if page > 1 else CAMPUS_URL
            resp = client.get(url, headers={**HEADERS, "X-Requested-With": ""}, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")

            # jysd.com 常见列表项选择器
            items = soup.select(
                "ul.list li, "
                ".job-list .item, "
                ".recruit-list .item, "
                ".info-list li, "
                "table.table tr, "
                ".campus-list .list-item, "
                ".news-list li"
            )

            if not items:
                # 排除表头行
                items = soup.select("li, tr")
                items = [it for it in items if it.select_one("a") and it.select_one("span, td")]

            if not items:
                break

            for item in items:
                link = item.select_one("a")
                if not link:
                    continue

                title_el = item.select_one(".title, .job-name, h4, h5, a, td:first-child, strong")
                company_el = item.select_one(".company, .org-name, .org, td:nth-child(2)")
                date_el = item.select_one(".date, .time, .publish-date, td:nth-child(3), td:last-child")

                title = title_el.get_text(strip=True) if title_el else ""
                company = company_el.get_text(strip=True) if company_el else ""
                date_str = date_el.get_text(strip=True) if date_el else ""

                # 跳过非招聘条目
                skip_keywords = ["首页", "上一页", "下一页", "末页", "通知公告", "新闻", "下一页", "尾页"]
                if any(kw in title for kw in skip_keywords) or not title:
                    continue

                job = {
                    "title": title,
                    "company": company,
                    "location": "",
                    "job_type": "",
                    "post_date": _parse_date(date_str),
                    "deadline": None,
                    "salary": "",
                    "education_req": "",
                    "detail_url": _build_detail_url(link.get("href", "")),
                    "source_system": "sxu_jysd",
                    "raw_data": {},
                }

                if job["title"]:
                    all_jobs.append(job)

            # 检查是否有下一页
            next_page = soup.select_one(".next:not(.disabled), .pagination .next, a:contains('下一页')")
            if not next_page:
                break
            page += 1

        except Exception:
            break

    return all_jobs


def scrape() -> list[dict]:
    """
    主入口：爬取山大就业网所有 2027 年招聘信息。
    先尝试 API，失败后回退到 HTML 解析。
    """
    print("[山大] 开始爬取山西大学就业创业网...")

    with httpx.Client(timeout=30, follow_redirects=True) as client:
        # 先访问首页获取 Cookie
        try:
            client.get(CAMPUS_URL, headers={**HEADERS, "X-Requested-With": ""}, timeout=15)
        except Exception:
            pass

        # 策略一：尝试 JSON API
        jobs = scrape_jysd_api(client)
        if jobs:
            print(f"[山大] API 模式成功，获取到 {len(jobs)} 条记录")
        else:
            # 策略二：HTML 回退
            print("[山大] API 未获取到数据，切换到 HTML 解析模式...")
            jobs = scrape_jysd_html(client)
            print(f"[山大] HTML 模式获取到 {len(jobs)} 条记录")

    # 抓取详情页内容
    print(f"[山大] 开始抓取详情页内容...")
    detail_client = httpx.Client(timeout=30, follow_redirects=True)
    for i, job in enumerate(jobs):
        if job.get("detail_url") and not job.get("description"):
            job["description"] = _extract_detail_content(job["detail_url"], detail_client)
            if (i + 1) % 10 == 0:
                print(f"[山大] 详情页进度: {i + 1}/{len(jobs)}")
    detail_client.close()

    # 校园招聘页面上的所有岗位都面向应届毕业生，归入 2027 届招聘
    # 仅过滤：发布日期在 2026-01-01 之后（或无法解析日期的也保留）
    filtered_jobs = []
    for job in jobs:
        post_date = job.get("post_date", "")
        if post_date:
            try:
                if post_date >= "2026-01-01":
                    filtered_jobs.append(job)
            except Exception:
                filtered_jobs.append(job)
        else:
            # 无法解析日期的也保留（校园招聘页面本身就是应届招聘）
            filtered_jobs.append(job)

    print(f"[山大] 有效招聘信息: {len(filtered_jobs)} 条（共抓取 {len(jobs)} 条）")
    return filtered_jobs


if __name__ == "__main__":
    results = scrape()
    for j in results[:5]:
        print(f"  - {j['company']} | {j['title']} | {j.get('post_date', 'N/A')}")
