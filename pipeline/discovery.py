"""Multi-source dental practice discovery via DentistsRanked + CMS NPPES + Search."""

import asyncio
import json
import re
from collections import defaultdict
from urllib.parse import quote_plus

from scrapling.fetchers import AsyncFetcher, AsyncStealthySession

from pipeline.config import MetroConfig
from pipeline.utils import (
    extract_domain,
    format_phone,
    is_directory_or_social,
    is_national_dso,
    normalize_address,
    normalize_phone,
    normalize_url,
    parse_address_parts,
)


async def _fetch_dr_city_page(slug: str, sem: asyncio.Semaphore) -> list[dict]:
    """Fetch a DentistsRanked city/suburb listing page and extract clinic stubs."""
    url = f"https://www.dentistsranked.com/dentists/{slug}"
    async with sem:
        try:
            r = await AsyncFetcher.get(
                url, timeout=15, retries=2, stealthy_headers=True
            )
            if r.status != 200:
                return []
            stubs: list[dict] = []
            for sc in r.css("script[type='application/ld+json']::text").getall():
                try:
                    data = json.loads(sc)
                except Exception:
                    continue
                for item in data.get("@graph", []):
                    if item.get("@type") == "ItemList":
                        for el in item.get("itemListElement", []):
                            it = el.get("item", {})
                            c_url = it.get("url", "")
                            if c_url and "/dental-clinic/" in c_url:
                                stubs.append(
                                    {
                                        "name": it.get("name", "").strip(),
                                        "dr_url": c_url.strip(),
                                        "slug": slug,
                                    }
                                )
            return stubs
        except Exception:
            return []


async def _fetch_dr_clinic_detail(stub: dict, sem: asyncio.Semaphore) -> dict | None:
    """Fetch a DentistsRanked clinic detail page and parse structured fields."""
    url = stub["dr_url"]
    async with sem:
        try:
            r = await AsyncFetcher.get(
                url, timeout=15, retries=2, stealthy_headers=True
            )
            if r.status != 200:
                return None
        except Exception:
            return None

    # Name from h1 or stub
    h1_text = "".join(r.css("h1::text").getall()).strip()
    name = stub["name"]
    if not name and h1_text:
        name = re.sub(r",\s*[^,]+dentist.*$", "", h1_text, flags=re.I).strip()

    # Key facts table rows (th -> td)
    address_full = ""
    phone_raw = ""
    website_raw = ""
    for tr in r.css("tr"):
        th = "".join(tr.css("th::text").getall()).strip().lower()
        td = tr.css("td")
        if not td:
            continue
        td_node = td[0]
        if th == "address":
            # Exclude "Get directions" link text
            parts = [
                t.strip()
                for t in td_node.css("::text").getall()
                if t.strip() and "get directions" not in t.strip().lower()
            ]
            if parts:
                address_full = parts[0]
        elif th == "phone":
            tel = td_node.css("a[href^='tel:']::attr(href)").get("")
            phone_raw = (
                tel.replace("tel:", "").strip()
                or "".join(td_node.css("::text").getall()).strip()
            )
        elif th == "website":
            href = td_node.css("a[href^='http']::attr(href)").get("")
            if href and not is_directory_or_social(href):
                website_raw = href

    if not website_raw:
        # Fallback: look for "Website" CTA link in main
        for a in r.css("a[href^='http']"):
            txt = "".join(a.css("::text").getall()).strip().lower()
            href = a.attrib.get("href", "")
            if "website" in txt and not is_directory_or_social(href):
                website_raw = href
                break

    maps_url = ""
    for a in r.css("a[href*='maps.google.com'], a[href*='google.com/maps']"):
        maps_url = a.attrib.get("href", "")
        break

    # Rating & review count from intro text
    main_text = " ".join(t.strip() for t in r.css("main ::text").getall() if t.strip())
    rating = None
    review_count = None
    m_rev = re.search(
        r"(\d\.\d)\s*★?\s*rating\s*from\s*([\d,]+)\s*Google\s*reviews",
        main_text,
        re.I,
    )
    if not m_rev:
        m_rev = re.search(
            r"(\d\.\d)\s*★\s*from\s*([\d,]+)\s*Google\s*reviews",
            main_text,
            re.I,
        )
    if m_rev:
        try:
            rating = float(m_rev.group(1))
            review_count = int(m_rev.group(2).replace(",", ""))
        except ValueError:
            pass

    # Services listed
    services: list[str] = []
    seen_srv: set[str] = set()
    for a in r.css("a[href*='/dental-services/']"):
        s_txt = "".join(a.css("::text").getall()).strip()
        # Ignore ranking badges like "#1 for general dentistry"
        if not s_txt or s_txt.startswith("#") or "·" in s_txt:
            continue
        if s_txt.lower() not in seen_srv:
            seen_srv.add(s_txt.lower())
            services.append(s_txt)

    # Check if permanently closed
    if "permanently closed" in main_text.lower():
        return None

    street, city, state, zip_code = parse_address_parts(address_full)
    phone_norm = normalize_phone(phone_raw)
    website_clean = normalize_url(website_raw)

    return {
        "business_name": name,
        "official_website": website_clean,
        "domain": extract_domain(website_clean),
        "phone": format_phone(phone_norm) if phone_norm else phone_raw,
        "phone_norm": phone_norm,
        "street_address": street,
        "city": city,
        "state": state,
        "zip_code": zip_code,
        "google_rating": rating,
        "google_review_count": review_count,
        "google_maps_url": maps_url,
        "services": services,
        "source_url": url,
        "source_type": "DentistsRanked",
    }


async def _query_nppes_city(
    city: str,
    state: str,
    enum_type: str,
    sem: asyncio.Semaphore,
    max_skip: int = 800,
) -> list[dict]:
    """Query CMS NPPES API v2.1 for a city/state and enumeration_type."""
    results: list[dict] = []
    skip = 0
    while skip <= max_skip:
        url = (
            "https://npiregistry.cms.hhs.gov/api/?version=2.1"
            f"&city={quote_plus(city)}&state={state}"
            f"&taxonomy_description=Dentist&enumeration_type={enum_type}"
            f"&limit=200&skip={skip}"
        )
        async with sem:
            try:
                r = await AsyncFetcher.get(url, timeout=15, retries=2)
                if r.status != 200:
                    break
                data = r.json()
            except Exception:
                break
        batch = data.get("results", [])
        if not batch:
            break
        for item in batch:
            if item.get("basic", {}).get("status") == "A":
                results.append(item)
        if len(batch) < 200:
            break
        skip += 200
    return results


async def fetch_nppes_metro(metro: MetroConfig) -> dict:
    """Pull active NPI-2 organizations and NPI-1 individual dentists for a metro."""
    sem = asyncio.Semaphore(8)
    npi2_tasks = [
        _query_nppes_city(c, s, "NPI-2", sem, max_skip=600)
        for c, s in metro.nppes_cities
    ]
    npi1_tasks = [
        _query_nppes_city(c, s, "NPI-1", sem, max_skip=800)
        for c, s in metro.nppes_cities
    ]
    npi2_lists = await asyncio.gather(*npi2_tasks)
    npi1_lists = await asyncio.gather(*npi1_tasks)

    npi2_by_npi: dict[str, dict] = {}
    for lst in npi2_lists:
        for item in lst:
            npi2_by_npi[item["number"]] = item

    npi1_by_npi: dict[str, dict] = {}
    for lst in npi1_lists:
        for item in lst:
            npi1_by_npi[item["number"]] = item

    # Build lookup indices for fast cross-referencing
    npi1_by_addr: dict[str, list[dict]] = defaultdict(list)
    npi1_by_phone: dict[str, list[dict]] = defaultdict(list)
    for item in npi1_by_npi.values():
        basic = item.get("basic", {})
        fname = basic.get("first_name", "").title()
        lname = basic.get("last_name", "").title()
        cred = basic.get("credential", "")
        full_doc = f"Dr. {fname} {lname}".strip()
        if cred:
            full_doc = f"{full_doc}, {cred}"
        tax = ""
        for t in item.get("taxonomies", []):
            if t.get("primary"):
                tax = t.get("desc", "")
                break
        if not tax and item.get("taxonomies"):
            tax = item["taxonomies"][0].get("desc", "")

        doc_info = {
            "npi": item["number"],
            "name": full_doc,
            "specialty": tax,
        }
        loc_addrs = [
            a
            for a in item.get("addresses", [])
            if a.get("address_purpose") == "LOCATION"
        ]
        if not loc_addrs and item.get("addresses"):
            loc_addrs = [item["addresses"][0]]
        for a in loc_addrs:
            na = normalize_address(a.get("address_1", ""), a.get("postal_code", ""))
            np = normalize_phone(a.get("telephone_number", ""))
            if na:
                npi1_by_addr[na].append(doc_info)
            if np:
                npi1_by_phone[np].append(doc_info)

    npi2_by_addr: dict[str, list[dict]] = defaultdict(list)
    npi2_by_phone: dict[str, list[dict]] = defaultdict(list)
    for item in npi2_by_npi.values():
        loc_addrs = [
            a
            for a in item.get("addresses", [])
            if a.get("address_purpose") == "LOCATION"
        ]
        if not loc_addrs and item.get("addresses"):
            loc_addrs = [item["addresses"][0]]
        for a in loc_addrs:
            na = normalize_address(a.get("address_1", ""), a.get("postal_code", ""))
            np = normalize_phone(a.get("telephone_number", ""))
            if na:
                npi2_by_addr[na].append(item)
            if np:
                npi2_by_phone[np].append(item)

    return {
        "npi2_by_npi": npi2_by_npi,
        "npi1_by_npi": npi1_by_npi,
        "npi1_by_addr": dict(npi1_by_addr),
        "npi1_by_phone": dict(npi1_by_phone),
        "npi2_by_addr": dict(npi2_by_addr),
        "npi2_by_phone": dict(npi2_by_phone),
    }


def _enrich_with_nppes(clinic: dict, nppes: dict) -> dict:
    """Attach NPPES organization official, NPI, and individual dentist counts."""
    na = normalize_address(clinic.get("street_address"), clinic.get("zip_code"))
    np = clinic.get("phone_norm", "")

    # Match NPI-1 individual dentists at this location/phone
    docs_seen: dict[str, dict] = {}
    for d in nppes["npi1_by_addr"].get(na, []):
        docs_seen[d["npi"]] = d
    for d in nppes["npi1_by_phone"].get(np, []):
        docs_seen[d["npi"]] = d

    clinic["npi_dentist_count"] = len(docs_seen)
    clinic["npi_dentists"] = list(docs_seen.values())[:15]

    # Match NPI-2 organization
    org_matches = nppes["npi2_by_phone"].get(np, []) or nppes["npi2_by_addr"].get(
        na, []
    )
    if org_matches:
        org = org_matches[0]
        basic = org.get("basic", {})
        ao_first = basic.get("authorized_official_first_name", "").title()
        ao_last = basic.get("authorized_official_last_name", "").title()
        ao_cred = basic.get("authorized_official_credential", "")
        ao_title = basic.get("authorized_official_title_or_position", "")
        ao_name = f"{ao_first} {ao_last}".strip()
        if ao_cred and ao_name:
            ao_name = f"{ao_name}, {ao_cred}"
        tax = ""
        for t in org.get("taxonomies", []):
            if t.get("primary"):
                tax = t.get("desc", "")
                break
        clinic["npi_number"] = org.get("number", "")
        clinic["npi_org_name"] = basic.get("organization_name", "")
        clinic["npi_official_name"] = ao_name
        clinic["npi_official_title"] = ao_title or "Authorized Official"
        clinic["npi_specialty"] = tax
        clinic["npi_url"] = (
            f"https://npiregistry.cms.hhs.gov/provider-view/{org.get('number')}"
        )
        clinic["npi_extra_locations"] = len(org.get("practiceLocations", []))
    else:
        clinic["npi_number"] = ""
        clinic["npi_org_name"] = ""
        clinic["npi_official_name"] = ""
        clinic["npi_official_title"] = ""
        clinic["npi_specialty"] = ""
        clinic["npi_url"] = ""
        clinic["npi_extra_locations"] = 0

    return clinic


BAD_GENERIC_DOMAINS = {
    "wikipedia.org", "youtube.com", "merriam-webster.com", "dictionary.com",
    "microsoft.com", "office.com", "live.com", "outlook.com", "apple.com",
    "amazon.com", "nih.gov", "cdc.gov", "cms.gov", "ada.org", "mouthhealthy.org",
    "webmd.com", "mayoclinic.org", "colgate.com", "crest.com", "invisalign.com",
    "deltadental.com", "uhc.com", "indeed.com", "glassdoor.com", "ziprecruiter.com",
}


async def resolve_websites_via_ddg_async(
    clinics: list[dict], max_queries: int = 120
) -> list[dict]:
    """Use Scrapling AsyncStealthySession on DuckDuckGo JS to resolve websites."""
    targets = [c for c in clinics if not c.get("official_website")][:max_queries]
    if not targets:
        return clinics

    sem = asyncio.Semaphore(4)

    async with AsyncStealthySession(
        headless=True, disable_resources=True, max_pages=4
    ) as session:

        async def _lookup(c: dict) -> None:
            name = re.sub(
                r"\b(llc|inc|corp|ltd|pllc|pc|pa|dds|dmd)\b",
                "",
                c["business_name"],
                flags=re.IGNORECASE,
            ).strip()
            city = c.get("city", "")
            state = c.get("state", "")
            q = f"{name} {city} {state}"
            async with sem:
                try:
                    r = await asyncio.wait_for(
                        session.fetch(
                            f"https://duckduckgo.com/?q={quote_plus(q)}&ia=web",
                            network_idle=True,
                            timeout=14000,
                        ),
                        timeout=22,
                    )
                    for a in r.css(
                        "a[data-testid='result-title-a'], article h2 a"
                    )[:6]:
                        href = a.attrib.get("href", "")
                        dom = extract_domain(href)
                        if (
                            href.startswith("http")
                            and not is_directory_or_social(href)
                            and not any(
                                dom == b or dom.endswith("." + b)
                                for b in BAD_GENERIC_DOMAINS
                            )
                            and not is_national_dso(name, href)
                        ):
                            c["official_website"] = normalize_url(href)
                            c["domain"] = dom
                            break
                except Exception:
                    return

        await asyncio.gather(*[_lookup(c) for c in targets])
    return clinics


async def discover_metro_candidates(metro: MetroConfig) -> tuple[list[dict], dict]:
    """Discover dental practice locations in a metro from DentistsRanked + NPPES."""
    sem = asyncio.Semaphore(10)
    city_tasks = [_fetch_dr_city_page(slug, sem) for slug in metro.dr_slugs]
    city_results = await asyncio.gather(*city_tasks)

    # Deduplicate DentistsRanked clinic URLs
    stubs_by_url: dict[str, dict] = {}
    for lst in city_results:
        for st in lst:
            if st["dr_url"] not in stubs_by_url:
                stubs_by_url[st["dr_url"]] = st

    print(
        f"[{metro.name}] Found {len(stubs_by_url)} unique clinic pages "
        f"across {len(metro.dr_slugs)} DentistsRanked slugs",
        flush=True,
    )

    detail_tasks = [_fetch_dr_clinic_detail(st, sem) for st in stubs_by_url.values()]
    nppes_task = fetch_nppes_metro(metro)
    details_raw, nppes = await asyncio.gather(asyncio.gather(*detail_tasks), nppes_task)

    clinics: list[dict] = []
    matched_addrs: set[str] = set()
    matched_phones: set[str] = set()

    for c in details_raw:
        if not c:
            continue
        if is_national_dso(c["business_name"], c.get("official_website")):
            continue
        _enrich_with_nppes(c, nppes)
        c["metro"] = metro.name
        c["metro_id"] = metro.id
        clinics.append(c)
        na = normalize_address(c.get("street_address"), c.get("zip_code"))
        if na:
            matched_addrs.add(na)
        if c.get("phone_norm"):
            matched_phones.add(c["phone_norm"])

    # Also gather high-value specialty / multi-dentist NPI-2 orgs not in DR
    metro_city_set = {(c.lower(), s.upper()) for c, s in metro.nppes_cities}
    extra_nppes: list[dict] = []
    for org in nppes["npi2_by_npi"].values():
        basic = org.get("basic", {})
        org_name = basic.get("organization_name", "").strip()
        if not org_name or is_national_dso(org_name):
            continue
        # Skip obvious billing/holding/lab entities
        low_org = org_name.lower()
        bad_words = ("laboratory", "dental lab", "supply", "staffing")
        if any(w in low_org for w in bad_words):
            continue
        loc = next(
            (
                a
                for a in org.get("addresses", [])
                if a.get("address_purpose") == "LOCATION"
            ),
            org.get("addresses", [{}])[0],
        )
        street = loc.get("address_1", "").title()
        city = loc.get("city", "").title()
        state = loc.get("state", "").upper()
        if (city.lower(), state) not in metro_city_set:
            continue
        zip5 = re.sub(r"\D", "", loc.get("postal_code", ""))[:5]
        phone_norm = normalize_phone(loc.get("telephone_number", ""))
        na = normalize_address(street, zip5)
        if (na and na in matched_addrs) or (
            phone_norm and phone_norm in matched_phones
        ):
            continue

        docs_here = {
            d["npi"]: d
            for d in (
                nppes["npi1_by_addr"].get(na, [])
                + nppes["npi1_by_phone"].get(phone_norm, [])
            )
        }
        tax = ""
        for t in org.get("taxonomies", []):
            if t.get("primary"):
                tax = t.get("desc", "")
                break
        is_specialty = any(
            k in tax.lower()
            for k in ("orthodont", "periodont", "endodont", "prosthodont", "oral")
        )
        # Keep only multi-dentist or specialty orgs from extra NPPES
        if len(docs_here) < 2 and not is_specialty and not org.get("practiceLocations"):
            continue

        # Prefer DBA other_name if available
        dba = ""
        for oname in org.get("other_names", []):
            if oname.get("organization_name"):
                dba = oname["organization_name"].strip()
                break
        display_name = (dba or org_name).title()
        if is_national_dso(display_name):
            continue
        c_extra = {
            "business_name": display_name,
            "official_website": "",
            "domain": "",
            "phone": format_phone(phone_norm) if phone_norm else "",
            "phone_norm": phone_norm,
            "street_address": street,
            "city": city,
            "state": state,
            "zip_code": zip5,
            "google_rating": None,
            "google_review_count": None,
            "google_maps_url": "",
            "services": [tax] if tax else [],
            "source_url": (
                f"https://npiregistry.cms.hhs.gov/provider-view/{org['number']}"
            ),
            "source_type": "NPPES",
            "metro": metro.name,
            "metro_id": metro.id,
        }
        _enrich_with_nppes(c_extra, nppes)
        extra_nppes.append(c_extra)
        if na:
            matched_addrs.add(na)
        if phone_norm:
            matched_phones.add(phone_norm)

    print(
        f"[{metro.name}] DentistsRanked clinics (non-DSO): {len(clinics)} | "
        f"NPPES extra multi-dentist/specialty orgs: {len(extra_nppes)} | "
        f"Total NPI-2={len(nppes['npi2_by_npi'])}, "
        f"NPI-1={len(nppes['npi1_by_npi'])}",
        flush=True,
    )
    return clinics, {
        "extra_nppes": extra_nppes,
        "nppes_stats": {
            "npi2_count": len(nppes["npi2_by_npi"]),
            "npi1_count": len(nppes["npi1_by_npi"]),
        },
    }
