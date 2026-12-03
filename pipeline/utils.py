"""Shared normalization, deduplication, DSO detection, and DNS/MX utilities."""

import re
from urllib.parse import urlparse
import dns.resolver

from pipeline.config import (
    DIRECTORY_DOMAINS,
    NATIONAL_DSO_DOMAINS,
    NATIONAL_DSO_NAME_PATTERNS,
)

# Cache DNS MX lookups per domain so we never re-query the same domain
_MX_CACHE: dict[str, tuple[str, str]] = {}

BAD_EMAIL_EXTS = (
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".svg",
    ".webp",
    ".css",
    ".js",
    ".woff",
    ".woff2",
    ".ttf",
    ".pdf",
    ".ico",
    ".avif",
)
BAD_EMAIL_DOMAINS = (
    "example.com",
    "sentry.io",
    "wixpress.com",
    "wix.com",
    "squarespace.com",
    "godaddy.com",
    "wordpress.com",
    "weebly.com",
    "domain.com",
    "email.com",
    "yoursite.com",
    "test.com",
    "dentistsranked.com",
    "schema.org",
    "w3.org",
    "googleapis.com",
    "googletagmanager.com",
    "facebook.com",
    "instagram.com",
)
EMAIL_RE = re.compile(r"\b[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,12}\b")

PRIORITY_EMAIL_PREFIXES = (
    "info@",
    "contact@",
    "office@",
    "hello@",
    "appointments@",
    "appointment@",
    "practice@",
    "marketing@",
    "smile@",
    "smiles@",
    "frontdesk@",
    "reception@",
    "admin@",
    "team@",
    "patientcare@",
    "care@",
    "newpatient@",
    "schedule@",
    "scheduling@",
    "support@",
)


def normalize_phone(raw: str | None) -> str:
    """Return 10-digit US phone string or empty string."""
    if not raw:
        return ""
    digits = re.sub(r"\D", "", str(raw))
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return digits
    return ""


def format_phone(digits: str) -> str:
    """Format 10-digit phone as (XXX) XXX-XXXX."""
    d = normalize_phone(digits)
    if len(d) == 10:
        return f"({d[:3]}) {d[3:6]}-{d[6:]}"
    return digits or ""


def extract_domain(url: str | None) -> str:
    """Extract normalized root domain (lowercase, no www.)."""
    if not url:
        return ""
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    try:
        host = (urlparse(u).hostname or "").lower().strip(".")
    except Exception:
        return ""
    if host.startswith("www."):
        host = host[4:]
    return host


def normalize_url(url: str | None) -> str:
    """Return clean base scheme+host(+path if non-root) URL."""
    if not url:
        return ""
    u = url.strip()
    if not u.startswith(("http://", "https://")):
        u = "https://" + u
    try:
        p = urlparse(u)
        if not p.hostname:
            return ""
        path = p.path.rstrip("/")
        if path in ("", "/"):
            return f"{p.scheme.lower()}://{p.hostname.lower()}/"
        return f"{p.scheme.lower()}://{p.hostname.lower()}{path}"
    except Exception:
        return ""


def is_directory_or_social(url: str | None) -> bool:
    """Return True if URL belongs to a known directory, aggregator, or social site."""
    dom = extract_domain(url)
    if not dom:
        return True
    if dom.endswith((".gov", ".edu", ".au", ".uk", ".in", ".cn", ".ru")):
        return True
    for bad in DIRECTORY_DOMAINS:
        if dom == bad or dom.endswith("." + bad):
            return True
    bad_subs = (
        "directory", "npino", "usbiz", "bizs.", "allbiz", "findatopdoc",
        "healthcare4ppl", "healthsoul", "ourhealth", "toprated", "dentistnear",
        "bestdentist", "practicefinder", "practicematch", "npiprofile",
        "dentalvitals", "findlocal", "dentistfinder", "specialistfinder",
        "dentist-network", "npidata", "nationalprovider", "findglocal",
        "whereorg", "medicaiddentist", "providerlookup", "localdentists",
        "businessyab", "dentalimplantslocal", "npiguide", "inofficedentalplans",
        "ariacarepartners", "npi-lookup", "sciencedirect", "childrensmn",
        "dentalclinics.org", "freeclinic", "pubmed", "researchgate",
        "aetnadental", "practo", "mylife", "aedit", "verview", "weence",
        "toothcompass", "patientconnect365", "lp-dentistry", "dentalpresence",
        "dentalprices", "dentistsok", "dentistsinfo", "us-info", "thewdentalgroup",
        "zivadoc", "myspecialty", "dentalnpi", "truedentist.net",
        "hubbiz", "stateslisting", "medassociates",
    )
    if any(sub in dom for sub in bad_subs):
        return True
    return False


def normalize_name(name: str | None) -> str:
    """Normalize business name for deduplication matching."""
    if not name:
        return ""
    s = name.lower()
    s = re.sub(
        r"\b(llc|inc|corp|ltd|pllc|pc|pa|dds|dmd|dr|group|dental|"
        r"dentistry|associates|family|cosmetic|care|center|clinic|"
        r"practice|of|and|the)\b",
        " ",
        s,
    )
    s = re.sub(r"[^a-z0-9]+", "", s)
    return s


def normalize_address(street: str | None, zip_code: str | None = "") -> str:
    """Normalize street address + ZIP5 for matching locations across sources."""
    if not street:
        return ""
    s = street.lower().strip()
    # Drop suite/unit/ste/apt/# suffix for building-level matching
    s = re.sub(r"\b(suite|ste|unit|apt|bldg|floor|fl|#)\b.*$", "", s)
    repl = {
        " street": " st",
        " avenue": " ave",
        " road": " rd",
        " boulevard": " blvd",
        " drive": " dr",
        " lane": " ln",
        " court": " ct",
        " parkway": " pkwy",
        " circle": " cir",
        " north ": " n ",
        " south ": " s ",
        " east ": " e ",
        " west ": " w ",
    }
    s = f" {s} "
    for k, v in repl.items():
        s = s.replace(k, v)
    s = re.sub(r"[^a-z0-9]+", "", s)
    z5 = re.sub(r"\D", "", str(zip_code or ""))[:5]
    return f"{s}|{z5}" if z5 else s


def parse_address_parts(full_addr: str) -> tuple[str, str, str, str]:
    """Parse 'Street, City, ST ZIP' -> (street, city, state, zip)."""
    if not full_addr:
        return "", "", "", ""
    parts = [p.strip() for p in full_addr.split(",")]
    if len(parts) >= 3:
        street = ", ".join(parts[:-2]).strip()
        city = parts[-2].strip()
        st_zip = parts[-1].strip()
        m = re.match(r"^([A-Z]{2})\s+(\d{5})(?:-\d{4})?$", st_zip)
        if m:
            return street, city, m.group(1), m.group(2)
        return street, city, st_zip[:2].upper(), ""
    return full_addr, "", "", ""


def is_national_dso(name: str | None, website: str | None = None) -> bool:
    """Detect large national corporate dental chains / DSOs to exclude/deprioritize."""
    dom = extract_domain(website)
    if dom:
        for d in NATIONAL_DSO_DOMAINS:
            if dom == d or dom.endswith("." + d):
                return True
    low = (name or "").lower()
    for pat in NATIONAL_DSO_NAME_PATTERNS:
        if pat in low:
            return True
    return False


def is_valid_business_email(email: str) -> bool:
    """Check email syntax and reject asset filenames or platform emails."""
    if not email or "@" not in email:
        return False
    e = email.strip().lower()
    if len(e) > 80 or ".." in e:
        return False
    if any(e.endswith(ext) for ext in BAD_EMAIL_EXTS):
        return False
    local, dom = e.split("@", 1)
    if not local or not dom or "." not in dom:
        return False
    if any(dom == b or dom.endswith("." + b) for b in BAD_EMAIL_DOMAINS):
        return False
    bad_locals = (
        "noreply",
        "no-reply",
        "donotreply",
        "privacy",
        "abuse",
        "postmaster",
        "webmaster",
        "example",
    )
    if local in bad_locals:
        return False
    return True


def rank_emails(emails: list[str], site_domain: str = "") -> list[str]:
    """Rank business emails: domain-matching and generic business inboxes first."""
    unique = []
    seen = set()
    for e in emails:
        el = e.strip().lower()
        if el not in seen and is_valid_business_email(el):
            seen.add(el)
            unique.append(el)

    def score_email(e: str) -> tuple[int, int, str]:
        dom = e.split("@", 1)[1]
        same_dom = (
            0
            if site_domain and (dom == site_domain or dom.endswith("." + site_domain))
            else 1
        )
        prefix_rank = 0 if e.startswith(PRIORITY_EMAIL_PREFIXES) else 1
        return (same_dom, prefix_rank, e)

    return sorted(unique, key=score_email)


def check_email_mx(email: str) -> tuple[str, str]:
    """Perform non-intrusive DNS/MX verification (no SMTP probing, no test emails)."""
    if not email or "@" not in email:
        return "Unavailable", ""
    e = email.strip().lower()
    if not EMAIL_RE.fullmatch(e):
        return "Invalid Syntax", ""
    dom = e.split("@", 1)[1]
    if dom in _MX_CACHE:
        return _MX_CACHE[dom]
    try:
        answers = dns.resolver.resolve(dom, "MX", lifetime=4.0)
        mx_hosts = sorted([str(r.exchange).rstrip(".") for r in answers])
        if mx_hosts:
            res = ("MX Valid", mx_hosts[0])
            _MX_CACHE[dom] = res
            return res
    except Exception:
        pass
    try:
        dns.resolver.resolve(dom, "A", lifetime=3.0)
        res = ("Domain Valid (No MX)", "")
        _MX_CACHE[dom] = res
        return res
    except Exception:
        res = ("DNS Lookup Failed", "")
        _MX_CACHE[dom] = res
        return res
