"""
太原理工大学就业服务网爬虫
URL: https://career.tyut.edu.cn/Zhaopin/zhiweiList.html?jobtype=1

自定义系统，尝试 JSON 接口 + HTML 回退。
"""

import re
import httpx
from datetime import datetime
from bs4 import BeautifulSoup
from typing import Optional

BASE_URL = "https://career.tyut.edu.cn"
LIST_URL = f"{BASE_URL}/Zhaopin/zhiweiList.html"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "X-Requested-With": "XMLHttpRequest",
    "Referer": LIST_URL,
}


def _build_detail_url(relative_url: str) -> str:
    """将相对链接转为绝对链接"""
    if not relative_url:
        return ""
    if relative_url.startswith("http"):
        return relative_url
    # 处理各种相对路径格式
    if relative_url.startswith("/"):
        return f"{BASE_URL}{relative_url}"
    if relative_url.startswith("../"):
        return f"{BASE_URL}/{relative_url[3:]}"
    return f"{BASE_URL}/{relative_url}"


def _parse_date(date_str: str) -> Optional[str]:
    """解析日期字符串"""
    if not date_str:
        return None
    date_str = date_str.strip()
    patterns = [
        (r"(\d{4})-(\d{2})-(\d{2})", "%Y-%m-%d"),
        (r"(\d{4})/(\d{2})/(\d{2})", "%Y/%m/%d"),
        (r"(\d{4})年(\d{1,2})月(\d{1,2})日", "%Y年%m月%d日"),
        (r"(\d{2,4})-(\d{2})-(\d{2})", None),  # 可能是短年份
    ]
    for pattern, fmt in patterns:
        m = re.search(pattern, date_str)
        if m:
            try:
                if fmt:
                    return datetime.strptime(m.group(0), fmt).strftime("%Y-%m-%d")
                else:
                    return m.group(0)
            except ValueError:
                pass
    return date_str


def _extract_detail_content(detail_url: str, client: httpx.Client) -> str:
    """爬取详情页内容"""
    try:
        resp = client.get(detail_url, headers={**HEADERS, "X-Requested-With": ""}, timeout=15)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        # 常见详情内容选择器（太原理工大学就业网）
        selectors = [
            ".content",
            ".job-content",
            ".detail",
            ".detail-content",
            ".article-content",
            ".job-detail",
            ".zhiwei-content",
            ".main-content",
            "article",
            ".info-content",
        ]
        for sel in selectors:
            content = soup.select_one(sel)
            if content and len(content.get_text(strip=True)) > 30:
                for tag in content.find_all(["script", "style"]):
                    tag.decompose()
                return str(content)

        # 回退
        body = soup.find("body")
        if body:
            for tag in body.find_all(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            return str(body)

        return ""
    except Exception:
        return ""


def scrape_tyut_api(client: httpx.Client) -> list[dict]:
    """
    策略一：尝试 JSON API 接口
    太原理工大学就业网常见 API 模式：
    - GET /Zhaopin/zhiweiList?jobtype=1&page=1&rows=20
    - POST /Zhaopin/queryJobList
    """
    api_candidates = [
        {
            "method": "GET",
            "url": f"{BASE_URL}/Zhaopin/zhiweiList",
            "params": {"jobtype": "1", "page": "{page}", "rows": 20},
        },
        {
            "method": "POST",
            "url": f"{BASE_URL}/Zhaopin/queryJobList",
            "json": {"jobtype": "1", "page": "{page}", "rows": 20},
        },
        {
            "method": "GET",
            "url": f"{BASE_URL}/Zhaopin/list",
            "params": {"jobtype": "1", "page": "{page}", "limit": 20},
        },
        {
            "method": "GET",
            "url": f"{BASE_URL}/Zhaopin/getJobList",
            "params": {"type": "1", "pageNo": "{page}", "pageSize": 20},
        },
        {
            "method": "POST",
            "url": f"{BASE_URL}/Zhaopin/getZhiweiList",
            "json": {"page": "{page}", "size": 20, "jobtype": "1"},
        },
    ]

    all_jobs = []

    for candidate in api_candidates:
        try:
            page = 1
            while page <= 50:
                if candidate["method"] == "GET":
                    params = {
                        k: str(v).replace("{page}", str(page))
                        for k, v in candidate.get("params", {}).items()
                    }
                    resp = client.get(candidate["url"], params=params, headers=HEADERS, timeout=15)
                else:
                    body = candidate.get("json", {})
                    import json
                    body_str = json.dumps(body).replace('"{page}"', str(page))
                    body = json.loads(body_str)
                    resp = client.post(candidate["url"], json=body, headers=HEADERS, timeout=15)

                if resp.status_code != 200:
                    break

                ct = resp.headers.get("content-type", "")
                if "json" not in ct:
                    break

                data = resp.json()
                rows = (
                    data.get("rows")
                    or data.get("data", {}).get("rows")
                    or data.get("data", {}).get("list")
                    or data.get("data")
                    or data.get("list")
                    or []
                )
                if isinstance(rows, dict):
                    rows = rows.get("rows") or rows.get("list") or rows.get("records") or []

                if not rows:
                    break

                for item in rows:
                    job = {
                        "title": item.get("title") or item.get("jobName") or item.get("zhiweiName") or item.get("positionName", ""),
                        "company": item.get("company") or item.get("companyName") or item.get("orgName") or item.get("dwmc", ""),
                        "location": item.get("location") or item.get("workPlace") or item.get("city") or item.get("gzdd", ""),
                        "job_type": item.get("jobType") or item.get("recruitType") or item.get("type", ""),
                        "post_date": _parse_date(item.get("publishDate") or item.get("createTime") or item.get("fbrq") or item.get("date", "")),
                        "deadline": _parse_date(item.get("deadline") or item.get("endDate") or item.get("expireDate") or item.get("jzrq", "")),
                        "salary": item.get("salary") or item.get("salaryDesc") or item.get("xz", ""),
                        "education_req": item.get("education") or item.get("degree") or item.get("xl", ""),
                        "detail_url": _build_detail_url(item.get("url") or item.get("link") or item.get("detailUrl") or item.get("href", "")),
                        "source_system": "tyut",
                        "raw_data": item,
                    }
                    if job["title"] and job["company"]:
                        all_jobs.append(job)

                if len(rows) < 20:
                    break
                page += 1

            if all_jobs:
                break
        except Exception:
            continue

    return all_jobs


def scrape_tyut_html(client: httpx.Client) -> list[dict]:
    """
    策略二：HTML 解析回退方案
    """
    all_jobs = []
    page = 1

    while page <= 50:
        try:
            url = f"{LIST_URL}?jobtype=1&page={page}" if page > 1 else LIST_URL
            resp = client.get(url, headers={**HEADERS, "X-Requested-With": ""}, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "lxml")

            # 太原理工大学就业网常见列表结构
            items = soup.select(
                "ul.list li, "
                ".job-list li, "
                ".zhiwei-list .item, "
                "table tr, "
                ".info-list li, "
                ".news-list li, "
                ".list-item"
            )

            if not items:
                items = soup.select("li, tr")
                items = [
                    it for it in items
                    if it.select_one("a") and len(it.get_text(strip=True)) > 5
                ]

            if not items:
                break

            for item in items:
                link = item.select_one("a")
                if not link:
                    continue

                title_el = (
                    item.select_one(".title, .job-name, h4, a, td:first-child, .zhiwei-title, strong")
                )
                company_el = item.select_one(".company, .org-name, .dwmc, td:nth-child(2)")
                date_el = item.select_one(".date, .time, .publish-date, td:nth-child(3), td:last-child, .fbrq")

                title = title_el.get_text(strip=True) if title_el else ""
                company = company_el.get_text(strip=True) if company_el else ""
                date_str = date_el.get_text(strip=True) if date_el else ""

                skip_keywords = ["首页", "上一页", "下一页", "末页", "通知公告", "尾页", "下页"]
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
                    "source_system": "tyut",
                    "raw_data": {},
                }

                if job["title"]:
                    all_jobs.append(job)

            # 检查下一页
            next_page = soup.select_one(".next:not(.disabled), .pagination .next, a:contains('下一页')")
            if not next_page:
                # 检查是否有更多数据
                pagination = soup.select_one(".pagination, .page, .pager")
                if pagination:
                    page_links = pagination.select("a")
                    max_page = page
                    for pl in page_links:
                        try:
                            pn = int(pl.get_text(strip=True))
                            max_page = max(max_page, pn)
                        except ValueError:
                            pass
                    if page >= max_page:
                        break

            page += 1

        except Exception:
            break

    return all_jobs


def scrape() -> list[dict]:
    """
    主入口：爬取太原理工大学就业网所有 2027 年招聘信息。
    """
    print("[理工] 开始爬取太原理工大学就业服务网...")

    with httpx.Client(timeout=30, follow_redirects=True) as client:
        # 先访问首页获取 Cookie
        try:
            client.get(LIST_URL, headers={**HEADERS, "X-Requested-With": ""}, timeout=15)
        except Exception:
            pass

        # 策略一：尝试 JSON API
        jobs = scrape_tyut_api(client)
        if jobs:
            print(f"[理工] API 模式成功，获取到 {len(jobs)} 条记录")
        else:
            # 策略二：HTML 回退
            print("[理工] API 未获取到数据，切换到 HTML 解析模式...")
            jobs = scrape_tyut_html(client)
            print(f"[理工] HTML 模式获取到 {len(jobs)} 条记录")

    # 抓取详情页内容
    print(f"[理工] 开始抓取详情页内容...")
    detail_client = httpx.Client(timeout=30, follow_redirects=True)
    for i, job in enumerate(jobs):
        if job.get("detail_url") and not job.get("description"):
            job["description"] = _extract_detail_content(job["detail_url"], detail_client)
            if (i + 1) % 10 == 0:
                print(f"[理工] 详情页进度: {i + 1}/{len(jobs)}")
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

    print(f"[理工] 有效招聘信息: {len(filtered_jobs)} 条（共抓取 {len(jobs)} 条）")
    return filtered_jobs


if __name__ == "__main__":
    results = scrape()
    for j in results[:5]:
        print(f"  - {j['company']} | {j['title']} | {j.get('post_date', 'N/A')}")
