"""
StudentPosao.hr scraper: student jobs from every student service in Croatia
Pokreni: python studentposao_hr.py

studentposao.hr gathers the ads of all student services (SC Zagreb, SC Split,
SC Rijeka …) in one place. Its sitemap.xml lists every live ad (/oglas/…), so
the current set is one request, and each ad page carries a schema.org
JobPosting (JSON-LD) with the hourly pay, place, employer and deadline. Nearly
every student ad states its pay (93 % in a sample of 60).

robots.txt allows everything. Each job links to the studentposao.hr ad, which
links on to the student service's own.
"""

import asyncio
import html
import json
import re
from datetime import datetime, timedelta, timezone

try:
    from scraper import base_scraper as base
except Exception:
    import base_scraper as base

SOURCE = "studentposao"
SITE = "https://studentposao.hr"
SITEMAP_URL = SITE + "/sitemap.xml"
JOB_TYPE = "Studentski posao"

DETAIL_DELAY = (1.0, 2.0)
MAX_DETAILS_PER_RUN = 1200
"""The first run reads every ad (~900); later runs only the new ones."""
_HR_TZ = timezone(timedelta(hours=1))


def parse_sitemap(xml: str) -> list[str]:
    """Ad URLs from the sitemap, in its order, without repeats."""
    urls = re.findall(r"<loc>\s*([^<\s]+/oglas/[^<\s]+)\s*</loc>", xml)
    return list(dict.fromkeys(html.unescape(u) for u in urls))


def external_id(url: str) -> str:
    return f"{SOURCE}-{url.rstrip('/').rsplit('/', 1)[-1]}"


def _job_posting(page: str) -> dict | None:
    for block in re.findall(r'<script type="application/ld\+json"[^>]*>(.*?)</script>', page, re.S):
        try:
            data = json.loads(block)
        except ValueError:
            continue
        if isinstance(data, dict) and data.get("@type") == "JobPosting":
            return data
    return None


def _chip(page: str, href_prefix: str) -> str | None:
    """Label of a tag link such as /student-servis/split → "SC Split"."""
    m = re.search(rf'<a href="{re.escape(href_prefix)}[^"]*"[^>]*>(.*?)</a>', page, re.S)
    if not m:
        return None
    label = re.sub(r"<[^>]+>", " ", m.group(1).rsplit("</svg>", 1)[-1])
    label = re.sub(r"\s+", " ", html.unescape(label)).strip()
    return label or None


def _section(page: str, heading: str) -> str | None:
    """Text of a block that follows a heading span such as "Napomena vrijeme"."""
    m = re.search(rf"<span>{re.escape(heading)}</span>(.*?)(?:<span>[A-ZČĆŠĐŽ][^<]{{2,40}}</span><span class=\"flex-1|</section>)", page, re.S)
    if not m:
        return None
    text = re.sub(r"<br\s*/?>", "\n", m.group(1))
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = "\n".join(re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines())
    return re.sub(r"\n{2,}", "\n", text).strip() or None


def _int(raw) -> int | None:
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return None


def _openings(page: str) -> int | None:
    m = re.search(r"<dt[^>]*>\s*Radnici\s*</dt>\s*<dd[^>]*>\s*(\d+)", page)
    return int(m.group(1)) if m else None


def _deadline(raw: str | None) -> datetime | None:
    """validThrough is a day ("2026-12-21"): the ad runs to the end of it, Croatian time."""
    if not raw:
        return None
    try:
        day = datetime.strptime(raw[:10], "%Y-%m-%d")
    except ValueError:
        return None
    return day.replace(hour=23, minute=59, second=59, tzinfo=_HR_TZ)


def _money(v: float) -> str:
    return f"{v:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def _salary(posting: dict) -> tuple[float | None, float | None, str | None]:
    """(min, max, text) from baseSalary. Only hourly EUR pay is taken; anything
    else is left out rather than guessed."""
    base_salary = posting.get("baseSalary") or {}
    value = base_salary.get("value") or {}
    if (base_salary.get("currency") or "EUR") != "EUR" or (value.get("unitText") or "HOUR") != "HOUR":
        return None, None, None
    lo = value.get("minValue", value.get("value"))
    hi = value.get("maxValue", value.get("value"))
    try:
        lo = float(lo) if lo is not None else None
        hi = float(hi) if hi is not None else lo
    except (TypeError, ValueError):
        return None, None, None
    if not lo or lo <= 0:
        return None, None, None
    hi = max(hi or lo, lo)
    amount = _money(lo) if lo == hi else f"{_money(lo)} - {_money(hi)}"
    return lo, hi, f"{amount} €/h"


def parse_detail(page: str) -> dict | None:
    """Fields of one ad page, or None when it has no JobPosting data."""
    posting = _job_posting(page)
    if not posting or not posting.get("title"):
        return None
    address = ((posting.get("jobLocation") or {}).get("address")) or {}
    salary_min, salary_max, salary_text = _salary(posting)
    service = _chip(page, "/student-servis/")
    description = (posting.get("description") or "").strip() or None
    note = _section(page, "Napomena vrijeme")
    ad_text = "\n\n".join(x for x in (description, f"Napomena: {note}" if note else None, f"Student servis: {service}" if service else None) if x)
    return {
        "title": html.unescape(posting["title"]).strip(),
        "company": ((posting.get("hiringOrganization") or {}).get("name") or "").strip() or None,
        "location": (address.get("addressLocality") or "").strip() or None,
        "address_region": (address.get("addressRegion") or "").strip() or None,
        "category_raw": _chip(page, "/poslovi/kategorija-"),
        "description": description,
        "ad_text": base._tidy_text(ad_text) if ad_text else None,
        "openings": _openings(page),
        "posted_at": posting.get("datePosted"),
        "expires_at": _deadline(posting.get("validThrough")),
        "salary_min": salary_min,
        "salary_max": salary_max,
        "salary_text": salary_text,
        "service": service,
    }


def _reconcile(conn, current_ids: set[str]) -> int:
    """Deactivate studentposao jobs that are no longer in the sitemap."""
    from sqlalchemy import text

    rows = conn.execute(text("SELECT external_id FROM jobs WHERE source = :src AND is_active = :active"), {"src": SOURCE, "active": True})
    gone = {r[0] for r in rows.fetchall()} - current_ids
    for eid in gone:
        conn.execute(text("UPDATE jobs SET is_active = :inactive WHERE external_id = :eid"), {"inactive": False, "eid": eid})
    conn.commit()
    return len(gone)


async def scrape_studentposao(max_jobs=None):
    base.init_db()
    base.check_robots(SITE)

    db = base.ReconnectingDB()
    db.run(base.register_source, SOURCE, "StudentPosao.hr", SITE)
    log_id = db.run(base.start_scrape_log, SOURCE)
    new_jobs = []
    saved = processed = with_salary = 0

    http_client = base.new_http_client()
    try:
        resp = await base.retry_with_backoff(http_client.get, SITEMAP_URL)
        urls = parse_sitemap(resp.text)
        if not urls:
            raise RuntimeError("StudentPosao sitemap nema nijedan oglas")
        print(f"[studentposao] U sitemapu je {len(urls)} oglasa.")

        limit = min(max_jobs or MAX_DETAILS_PER_RUN, MAX_DETAILS_PER_RUN)
        for url in urls:
            if processed >= limit:
                print(f"[studentposao] Dosegnut limit od {limit} stranica za ovo pokretanje — nastavljam idući put.")
                break
            eid = external_id(url)
            if db.run(base.job_exists, eid):
                continue

            try:
                resp = await base.retry_with_backoff(http_client.get, url)
                detail = parse_detail(resp.text)
            except Exception as e:
                print(f"  ✗ {url}: {e}")
                continue
            finally:
                processed += 1
                await base.sleep_jitter(*DETAIL_DELAY)

            if not detail:
                continue
            detail.pop("service", None)
            job = {
                **detail,
                "external_id": eid,
                "url": url,
                "job_type": JOB_TYPE,
                "posted_at": detail["posted_at"] or datetime.now().isoformat(),
                "salary_shown": detail["salary_min"] is not None,
            }
            if detail["salary_min"] is None:
                # Saved hidden so the next run skips it instead of re-reading the page.
                db.run(base.save_job, job, SOURCE)
                continue

            with_salary += 1
            if db.run(base.save_job, job, SOURCE):
                saved += 1
                new_jobs.append({"title": job["title"], "url": url, "salary_text": job["salary_text"]})
                print(f"  ✓ {job['title'][:50]} | {job['location']} | 💰 {job['salary_text']}")

        if processed >= 50:
            db.run(base.save_salary_stat, SOURCE, processed, with_salary)

        if not max_jobs:
            gone = db.run(_reconcile, {external_id(u) for u in urls})
            if gone:
                print(f"[reconcile] Deaktivirano {gone} StudentPosao oglasa kojih više nema u sitemapu.")
    finally:
        await http_client.aclose()

    deactivated = db.run(base.deactivate_expired)
    if deactivated:
        print(f"[expiry] Deaktivirano {deactivated} isteklih oglasa.")

    db.run(base.finish_scrape_log, log_id, jobs_found=len(urls), jobs_saved=saved, status="success")
    db.close()
    print(f"\n✅ StudentPosao gotovo! Pregledano {processed}, s plaćom {with_salary}, novih {saved}.")
    return new_jobs


if __name__ == "__main__":
    print("🚀 Pokrećem StudentPosao scraper...")
    asyncio.run(scrape_studentposao())
