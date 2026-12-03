"""Concurrent first-party dental website crawler & digital presence auditor."""

import asyncio
import json
import re
import time
from typing import Any
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup
from scrapling.fetchers import AsyncFetcher, StealthyFetcher

from pipeline.utils import (
    EMAIL_RE,
    check_email_mx,
    extract_domain,
    rank_emails,
)

BOOKING_PROVIDERS = {
    "nexhealth": "NexHealth",
    "localmed": "LocalMed",
    "flexbook": "Flex",
    "flexdental": "Flex",
    "revenuewell": "RevenueWell",
    "getweave": "Weave",
    "weavehelp": "Weave",
    "solutionreach": "Solutionreach",
    "zocdoc": "Zocdoc",
    "dentrix": "Dentrix",
    "opendental": "Open Dental",
    "calendly": "Calendly",
    "acuityscheduling": "Acuity",
    "doctible": "Doctible",
    "modento": "Modento",
    "patientpop": "PatientPop",
    "birdeye": "Birdeye",
    "podium": "Podium",
    "demandforce": "Demandforce",
    "lighthouse360": "Lighthouse 360",
    "swellcx": "Swell",
    "jarvisanalytics": "Jarvis",
    "orthofi": "OrthoFi",
    "simpleimpact": "SimpleImpact",
}

SUBPAGE_KEYWORDS = (
    "team",
    "doctor",
    "dentist",
    "staff",
    "about",
    "meet",
    "provider",
    "contact",
    "location",
    "office",
    "appointment",
    "book",
    "schedule",
    "career",
    "hiring",
    "join",
    "service",
)

DR_NAME_RE = re.compile(
    r"\bDr\.?\s+([A-Z][a-zA-Z'\-]{1,20}(?:\s+[A-Z]\.?)?\s+[A-Z][a-zA-Z'\-]{1,22})"
    r"(?:,?\s*(D\.?D\.?S\.?|D\.?M\.?D\.?|M\.?S\.?|F\.?A\.?G\.?D\.?))?"
)
CRED_NAME_RE = re.compile(
    r"\b([A-Z][a-zA-Z'\-]{1,20}(?:\s+[A-Z]\.?)?\s+[A-Z][a-zA-Z'\-]{1,22})"
    r",\s*(D\.?D\.?S\.?|D\.?M\.?D\.?)\b"
)
ROLE_PATTERNS = [
    ("Practice Owner", re.compile(r"\b(practice\s+owner|owner|co-owner)\b", re.I)),
    ("Founder", re.compile(r"\b(founder|co-founder)\b", re.I)),
    (
        "Managing Dentist",
        re.compile(
            r"\b(managing\s+dentist|lead\s+dentist|clinical\s+director|"
            r"managing\s+partner|partner\s+dentist|dental\s+director)\b",
            re.I,
        ),
    ),
    (
        "Practice Manager",
        re.compile(
            r"\b(practice\s+manager|office\s+manager|practice\s+administrator)\b",
            re.I,
        ),
    ),
    (
        "Operations Director",
        re.compile(r"\b(operations\s+director|director\s+of\s+operations|coo)\b", re.I),
    ),
    (
        "Marketing Director",
        re.compile(r"\b(marketing\s+director|director\s+of\s+marketing)\b", re.I),
    ),
]
ZIP_STATE_RE = re.compile(
    r"\b[A-Z][a-zA-Z.\s]{2,25},\s*(OH|IN|KY|MN|MO|KS|MI|CA)\s+\d{5}\b"
)
NAME_LINE_RE = re.compile(
    r"^(?:Dr\.?\s+)?([A-Z][a-zA-Z'\-]{1,18}\s+[A-Z][a-zA-Z'\-]{1,20})"
    r"(?:,\s*(?:D\.?D\.?S\.?|D\.?M\.?D\.?))?$"
)


_STEALTHY_SEMS: dict[int, asyncio.Semaphore] = {}


def _get_stealthy_sem() -> asyncio.Semaphore:
    loop_id = id(asyncio.get_running_loop())
    if loop_id not in _STEALTHY_SEMS:
        _STEALTHY_SEMS[loop_id] = asyncio.Semaphore(3)
    return _STEALTHY_SEMS[loop_id]


async def _fetch_page(url: str, use_stealthy: bool = False) -> tuple[Any | None, int]:
    """Fetch a single URL with hard asyncio timeout; return (Response|None, ms)."""
    t0 = time.perf_counter()
    try:
        if not use_stealthy:
            r = await asyncio.wait_for(
                AsyncFetcher.get(
                    url,
                    timeout=10,
                    retries=1,
                    stealthy_headers=True,
                    follow_redirects=True,
                ),
                timeout=18,
            )
            ms = int((time.perf_counter() - t0) * 1000)
            return r, ms
        async with _get_stealthy_sem():
            r = await asyncio.wait_for(
                StealthyFetcher.async_fetch(
                    url, headless=True, disable_resources=True, timeout=14000
                ),
                timeout=26,
            )
        ms = int((time.perf_counter() - t0) * 1000)
        return r, ms
    except Exception:
        ms = int((time.perf_counter() - t0) * 1000)
        return None, ms
        return None, ms


def _pick_subpages(base_url: str, response, site_domain: str) -> list[str]:
    """Select up to 5 high-signal internal links (team, contact, locations, etc.)."""
    scored: list[tuple[int, str]] = []
    seen: set[str] = {base_url.rstrip("/")}
    for a in response.css("a[href]"):
        href = (a.attrib.get("href") or "").strip()
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        full = urljoin(base_url, href)
        p = urlparse(full)
        if p.scheme not in ("http", "https"):
            continue
        dom = extract_domain(full)
        if dom != site_domain:
            continue
        clean = f"{p.scheme}://{p.netloc}{p.path}".rstrip("/")
        if clean in seen:
            continue
        low = (p.path + " " + "".join(a.css("::text").getall())).lower()
        if any(ext in p.path.lower() for ext in (".pdf", ".jpg", ".png", ".webp")):
            continue
        priority = 0
        if any(k in low for k in ("team", "doctor", "dentist", "meet", "staff")):
            priority += 5
        if any(k in low for k in ("contact", "location", "office")):
            priority += 4
        if any(k in low for k in ("about", "appointment", "book", "schedule")):
            priority += 3
        if any(k in low for k in ("career", "hiring", "join")):
            priority += 2
        if priority > 0:
            seen.add(clean)
            scored.append((priority, clean))

    scored.sort(key=lambda x: (-x[0], len(x[1])))
    return [u for _, u in scored[:5]]


def _safe_body_text(r: Any) -> str:
    """Extract clean body text, handling cp1252/malformed byte encodings safely."""
    try:
        return " ".join(t.strip() for t in r.css("body ::text").getall() if t.strip())
    except Exception:
        raw = r.body.decode("cp1252", "ignore") if isinstance(r.body, bytes) else str(r.body)
        return BeautifulSoup(raw, "html.parser").get_text(" ", strip=True)


def _extract_emails_from_page(r, page_url: str) -> list[tuple[str, str]]:
    """Extract (email, source_url) tuples from mailto links and page text."""
    found: list[tuple[str, str]] = []
    try:
        for a in r.css("a[href^='mailto:']"):
            raw = a.attrib.get("href", "")[7:].split("?", 1)[0].strip()
            if raw and "@" in raw:
                found.append((raw.lower(), page_url))
    except Exception:
        pass
    txt = _safe_body_text(r)
    for m in EMAIL_RE.findall(txt):
        found.append((m.lower(), page_url))
    return found


def _extract_people_from_page(r, page_url: str) -> tuple[list[dict], list[str]]:
    """Extract decision-makers and dentist names from JSON-LD and DOM."""
    decision_makers: list[dict] = []
    dentists: list[str] = []
    seen_dm: set[str] = set()
    seen_doc: set[str] = set()

    # 1. JSON-LD Person / Dentist / Founder
    for sc in r.css("script[type='application/ld+json']::text").getall():
        try:
            obj = json.loads(sc)
        except Exception:
            continue
        nodes = obj if isinstance(obj, list) else [obj]
        if isinstance(obj, dict) and "@graph" in obj:
            nodes.extend(obj["@graph"])
        for n in nodes:
            if not isinstance(n, dict):
                continue
            ntype = str(n.get("@type", ""))
            if ntype in ("Person", "Physician", "Dentist"):
                pname = str(n.get("name", "")).strip()
                title = str(n.get("jobTitle", "")).strip()
                if pname and len(pname.split()) >= 2:
                    pl = pname.lower()
                    if "dr" in pl or "dds" in pl or "dmd" in pl:
                        key = pl
                        if key not in seen_doc:
                            seen_doc.add(key)
                            dentists.append(pname)
                    for role_label, pat in ROLE_PATTERNS:
                        if pat.search(title):
                            k = f"{pname.lower()}|{role_label}"
                            if k not in seen_dm:
                                seen_dm.add(k)
                                decision_makers.append(
                                    {
                                        "name": pname,
                                        "role": role_label,
                                        "linkedin_url": "",
                                        "source_url": page_url,
                                    }
                                )
            for fkey, flabel in (("founder", "Founder"), ("founders", "Founder")):
                val = n.get(fkey)
                if isinstance(val, dict) and val.get("name"):
                    pname = str(val["name"]).strip()
                    k = f"{pname.lower()}|{flabel}"
                    if k not in seen_dm:
                        seen_dm.add(k)
                        decision_makers.append(
                            {
                                "name": pname,
                                "role": flabel,
                                "linkedin_url": "",
                                "source_url": page_url,
                            }
                        )

    # 2. Text-based dentist extraction
    body_text = _safe_body_text(r)
    for m in DR_NAME_RE.finditer(body_text):
        full = m.group(0).strip()
        last = m.group(1).split()[-1].lower()
        if last in ("office", "dental", "care", "smile", "family", "center"):
            continue
        if last not in seen_doc:
            seen_doc.add(last)
            dentists.append(full)
    for m in CRED_NAME_RE.finditer(body_text):
        full = f"Dr. {m.group(1).strip()}, {m.group(2).strip()}"
        last = m.group(1).split()[-1].lower()
        if last not in seen_doc:
            seen_doc.add(last)
            dentists.append(full)

    # 3. Role headings / cards (e.g. h2/h3/strong with Name + nearby role)
    for el in r.css("h1, h2, h3, h4, strong, .team-member, .doctor-card, .staff-card"):
        chunk = " ".join(t.strip() for t in el.css("::text").getall() if t.strip())
        if len(chunk) > 120 or len(chunk) < 5:
            continue
        parent_txt = (
            " ".join(t.strip() for t in el.parent.css("::text").getall() if t.strip())
            if el.parent
            else chunk
        )[:240]
        for role_label, pat in ROLE_PATTERNS:
            if pat.search(parent_txt):
                m_dr = DR_NAME_RE.search(chunk) or CRED_NAME_RE.search(chunk)
                m_nm = NAME_LINE_RE.match(chunk)
                cand_name = ""
                if m_dr:
                    cand_name = m_dr.group(0).strip()
                elif m_nm:
                    cand_name = m_nm.group(1).strip()
                if cand_name:
                    li_url = ""
                    if el.parent:
                        li_url = el.parent.css(
                            "a[href*='linkedin.com/in/']::attr(href)"
                        ).get("")
                    k = f"{cand_name.lower()}|{role_label}"
                    if k not in seen_dm:
                        seen_dm.add(k)
                        decision_makers.append(
                            {
                                "name": cand_name,
                                "role": role_label,
                                "linkedin_url": li_url,
                                "source_url": page_url,
                            }
                        )
                    break

    return decision_makers, dentists


def _analyze_site_pages(
    base_url: str,
    site_domain: str,
    pages: list[tuple[str, Any, int]],
) -> dict:
    """Aggregate digital presence, emails, people, and opportunities across pages."""
    home_url, home_r, home_ms = pages[0]
    raw_html_all = "\n".join(
        r.body.decode("utf-8", "ignore") if isinstance(r.body, bytes) else str(r.body)
        for _, r, _ in pages
    )
    low_html = raw_html_all.lower()
    all_text = " ".join(_safe_body_text(r) for _, r, _ in pages)
    low_text = all_text.lower()

    # Description
    desc = (
        home_r.css("meta[name='description']::attr(content)").get("")
        or home_r.css("meta[property='og:description']::attr(content)").get("")
        or ""
    ).strip()
    if not desc:
        for p_el in home_r.css("p"):
            pt = " ".join(p_el.css("::text").getall()).strip()
            if len(pt) >= 50:
                desc = pt[:280]
                break

    # Emails
    email_tuples: list[tuple[str, str]] = []
    for p_url, r, _ in pages:
        email_tuples.extend(_extract_emails_from_page(r, p_url))

    ranked = rank_emails([e for e, _ in email_tuples], site_domain=site_domain)
    best_email = ranked[0] if ranked else ""
    email_source = ""
    if best_email:
        for e, src in email_tuples:
            if e == best_email:
                email_source = src
                break
        mx_status, mx_host = check_email_mx(best_email)
        email_classification = "Publicly Published"
    else:
        mx_status, mx_host = "Unavailable", ""
        email_classification = "Unavailable"

    # Social Media links
    fb_url = ""
    ig_url = ""
    li_company = ""
    for _, r, _ in pages:
        for a in r.css("a[href]"):
            href = (a.attrib.get("href") or "").strip()
            hl = href.lower()
            if (
                not fb_url
                and "facebook.com/" in hl
                and "sharer" not in hl
                and "plugins" not in hl
            ):
                fb_url = href
            elif not ig_url and "instagram.com/" in hl:
                ig_url = href
            elif not li_company and "linkedin.com/company/" in hl:
                li_company = href

    # Mobile & Quality signals
    viewport = home_r.css("meta[name='viewport']::attr(content)").get("")
    mobile_responsive = "width=device-width" in viewport.lower()
    is_https = str(getattr(home_r, "url", base_url)).lower().startswith("https://")
    has_table_layout = low_html.count("<table") >= 4 and "flex" not in low_html
    m_copy = re.findall(r"(?:©|&copy;|copyright)\s*(20\d{2})", low_html)
    latest_year = max((int(y) for y in m_copy), default=0)

    outdated_reasons: list[str] = []
    if not is_https:
        outdated_reasons.append("No HTTPS")
    if not mobile_responsive:
        outdated_reasons.append("Missing responsive viewport meta")
    if home_ms > 4500:
        outdated_reasons.append(f"Slow load ({home_ms} ms)")
    if has_table_layout:
        outdated_reasons.append("Legacy table layout")
    if 0 < latest_year <= 2021:
        outdated_reasons.append(f"Stale copyright ({latest_year})")

    if len(outdated_reasons) >= 1:
        website_quality = "Outdated"
    elif home_ms > 2200 or (0 < latest_year <= 2023):
        website_quality = "Adequate"
    else:
        website_quality = "Modern"

    # Booking / Appointment Request / Contact Form
    booking_provider = ""
    for sig, label in BOOKING_PROVIDERS.items():
        if sig in low_html:
            booking_provider = label
            break

    has_booking_cta = bool(
        re.search(
            r"(book\s+online|schedule\s+online|online\s+booking|self[- ]schedule|"
            r"request\s+an?\s+appointment|make\s+an?\s+appointment|"
            r"schedule\s+an?\s+appointment|book\s+appointment)",
            low_text,
        )
    )
    form_sigs = ("wpcf7", "gform_", "hsforms", "wpforms", "jotform")
    has_contact_form = any(
        bool(r.css("form")) or any(k in low_html for k in form_sigs)
        for _, r, _ in pages
    )
    has_online_booking = bool(booking_provider) or bool(
        re.search(r"(book\s+online|online\s+scheduling|instant\s+book)", low_text)
    )
    has_appt_request = has_online_booking or has_booking_cta

    # Marketing signals
    mkt_signals: list[str] = []
    if "googletagmanager" in low_html or "gtag(" in low_html:
        mkt_signals.append("Google Analytics/GTM")
    if "fbq(" in low_html or "facebook.com/tr" in low_html:
        mkt_signals.append("Meta Pixel")
    if "googleadservices" in low_html or "gclid" in low_html:
        mkt_signals.append("Google Ads")
    chat_sigs = ("podium", "birdeye", "swellcx", "intercom", "livechat")
    if any(k in low_html for k in chat_sigs):
        mkt_signals.append("Patient Chat/Reviews Widget")
    if fb_url or ig_url:
        mkt_signals.append("Active Social Links")
    if "/blog" in low_html:
        mkt_signals.append("Dental Blog")

    # High-value services
    hv_services: list[str] = []
    for kw, label in [
        ("implant", "Dental Implants"),
        ("all-on-4", "All-on-4 Implants"),
        ("cosmetic", "Cosmetic Dentistry"),
        ("veneer", "Porcelain Veneers"),
        ("invisalign", "Invisalign"),
        ("orthodont", "Orthodontics"),
        ("endodont", "Endodontics"),
        ("periodont", "Periodontics"),
        ("smile makeover", "Smile Makeovers"),
    ]:
        if kw in low_text:
            hv_services.append(label)

    # Expansion / Recruitment signals
    exp_signals: list[str] = []
    for kw, label in [
        ("now hiring", "Now Hiring"),
        ("join our team", "Join Our Team"),
        ("careers", "Careers Page"),
        ("associate dentist", "Recruiting Associate Dentist"),
        ("new location", "New Location"),
        ("opening soon", "Opening Soon"),
    ]:
        if kw in low_text:
            exp_signals.append(label)

    # People (decision-makers + dentists)
    all_dms: list[dict] = []
    all_docs: list[str] = []
    seen_dm_keys: set[str] = set()
    seen_doc_keys: set[str] = set()
    for p_url, r, _ in pages:
        dms, docs = _extract_people_from_page(r, p_url)
        for dm in dms:
            k = f"{dm['name'].lower()}|{dm['role']}"
            if k not in seen_dm_keys:
                seen_dm_keys.add(k)
                all_dms.append(dm)
        for d in docs:
            last = d.split(",")[0].split()[-1].lower()
            if last not in seen_doc_keys:
                seen_doc_keys.add(last)
                all_docs.append(d)

    # Multi-location count heuristic from City, ST ZIP occurrences
    addr_hits = set(m.group(0).lower() for m in ZIP_STATE_RE.finditer(all_text))
    is_dental = any(
        kw in low_text
        for kw in (
            "dentist", "dental", "orthodont", "endodont", "periodont",
            "implant", "invisalign", "oral surgery", "prosthodont", "teeth",
        )
    )

    return {
        "website_available": True,
        "is_dental_site": is_dental,
        "http_status": getattr(home_r, "status", 200),
        "load_time_ms": home_ms,
        "mobile_responsive": mobile_responsive,
        "website_quality": website_quality,
        "outdated_reasons": outdated_reasons,
        "has_online_appointment_request": has_appt_request,
        "has_online_booking": has_online_booking,
        "booking_provider": booking_provider,
        "has_contact_form": has_contact_form,
        "public_email": best_email,
        "all_emails": ranked[:5],
        "email_source_url": email_source,
        "email_classification": email_classification,
        "email_verification_status": mx_status,
        "email_mx_host": mx_host,
        "facebook_url": fb_url,
        "instagram_url": ig_url,
        "linkedin_company_url": li_company,
        "business_description": desc,
        "website_decision_makers": all_dms[:6],
        "website_dentists": all_docs[:15],
        "website_dentist_count": len(all_docs),
        "website_location_hints": len(addr_hits),
        "marketing_signals": mkt_signals,
        "high_value_services": hv_services,
        "expansion_signals": exp_signals,
        "pages_crawled": len(pages),
    }


async def crawl_website_for_domain(url: str, sem: asyncio.Semaphore) -> dict:
    """Crawl homepage + subpages for one domain using Scrapling."""
    site_domain = extract_domain(url)
    empty_result = {
        "website_available": False,
        "http_status": 0,
        "load_time_ms": 0,
        "mobile_responsive": False,
        "website_quality": "Unavailable",
        "outdated_reasons": ["Website unreachable"],
        "has_online_appointment_request": False,
        "has_online_booking": False,
        "booking_provider": "",
        "has_contact_form": False,
        "public_email": "",
        "all_emails": [],
        "email_source_url": "",
        "email_classification": "Unavailable",
        "email_verification_status": "Unavailable",
        "email_mx_host": "",
        "facebook_url": "",
        "instagram_url": "",
        "linkedin_company_url": "",
        "business_description": "",
        "website_decision_makers": [],
        "website_dentists": [],
        "website_dentist_count": 0,
        "website_location_hints": 0,
        "marketing_signals": [],
        "high_value_services": [],
        "expansion_signals": [],
        "pages_crawled": 0,
    }
    if not url or not site_domain:
        return empty_result

    async with sem:
        r_home, ms_home = await _fetch_page(url, use_stealthy=False)
        # Fallback to StealthyFetcher only if blocked (403/429/503) or empty body
        if (
            r_home is None
            or getattr(r_home, "status", 0) in (403, 429, 503, 0)
            or len(getattr(r_home, "body", b"")) < 500
        ):
            r_s, ms_s = await _fetch_page(url, use_stealthy=True)
            if (
                r_s is not None
                and getattr(r_s, "status", 0) == 200
                and len(r_s.body) > 500
            ):
                r_home, ms_home = r_s, ms_s

        if (
            r_home is None
            or getattr(r_home, "status", 0) >= 400
            or len(r_home.body) < 200
        ):
            if r_home is not None:
                empty_result["http_status"] = getattr(r_home, "status", 0)
            return empty_result

        pages: list[tuple[str, Any, int]] = [(url, r_home, ms_home)]
        sub_urls = _pick_subpages(str(getattr(r_home, "url", url)), r_home, site_domain)
        if sub_urls:
            sub_res = await asyncio.gather(
                *[_fetch_page(su, use_stealthy=False) for su in sub_urls]
            )
            for su, (sr, sms) in zip(sub_urls, sub_res):
                if (
                    sr is not None
                    and getattr(sr, "status", 0) == 200
                    and len(sr.body) > 200
                ):
                    pages.append((su, sr, sms))

    try:
        return _analyze_site_pages(url, site_domain, pages)
    except Exception:
        return empty_result


async def crawl_unique_domains(
    clinics: list[dict], concurrency: int = 16
) -> dict[str, dict]:
    """Crawl every unique domain once and return domain -> audit dict."""
    domain_to_url: dict[str, str] = {}
    for c in clinics:
        dom = c.get("domain", "")
        u = c.get("official_website", "")
        if dom and u and dom not in domain_to_url:
            domain_to_url[dom] = u

    sem = asyncio.Semaphore(concurrency)
    domains = list(domain_to_url.keys())
    print(f"Crawling {len(domains)} unique practice websites...", flush=True)
    tasks = [crawl_website_for_domain(domain_to_url[d], sem) for d in domains]
    results = await asyncio.gather(*tasks)
    return dict(zip(domains, results))
