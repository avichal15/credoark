"""Clean directory/foreign/non-practice entries and enforce global deduplication."""

import json
import re
from pathlib import Path

from pipeline.utils import is_directory_or_social, is_national_dso, normalize_phone

BATCH_DIR = Path("c:/credoark/data/batches")
BAD_NAMES = (
    "high school",
    "elementary school",
    "health department",
    "college of dentistry",
    "training academy",
    "assisting school",
    "assisting academy",
    "dental assistant pro",
    "free clinic",
    "dental lab",
    "global medical center",
    "coventry square",
    "city of cincinnati",
)
BAD_DOMAINS = (
    "fairfaxvirginiadentist.com",
    "celebratedental.com",
    "truedentist.net",
    "americasmiles.com",
    "splinternetmarketing.com",
    "dentalassistantpro.com",
    "lincolndentalassistingacademy.com",
    "mercy.com",
    "kansascitymag.com",
    "healthcare6.com",
    "rubyhome.com",
    "dentistreg.com",
    "opennpi.com",
    "smiledoctors.com",
)
BAD_DESC_PHRASES = (
    "see free details",
    "find accepted dental",
    "free clinic information",
    "dental practice profile at",
    "view patient reviews, services offered",
    "learn about dr.",
    "get doctor contact",
)


def _is_clean(r: dict) -> bool:
    dom = (r.get("domain") or "").lower()
    url = r.get("official_website") or ""
    name = (r.get("business_name") or "").lower()
    desc = (r.get("business_description") or "").lower()
    if is_directory_or_social(url) or is_national_dso(name, url):
        return False
    if any(dom == b or dom.endswith("." + b) for b in BAD_DOMAINS):
        return False
    if any(w in name for w in BAD_NAMES):
        return False
    if any(ph in desc for ph in BAD_DESC_PHRASES):
        return False
    if "domain" in desc and "for sale" in desc:
        return False
    # Reject non-ASCII spam (e.g. CJK descriptions)
    if re.search(r"[\u4e00-\u9fff]", desc):
        return False
    return True


def clean_all():
    seen_domains: set[str] = set()
    seen_phones: set[str] = set()
    total_selected = 0

    for p in sorted(BATCH_DIR.glob("batch_*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        target = d["summary"]["target"]
        pool = d["prospects"] + d.get("reserve_prospects", [])

        clean: list[dict] = []
        removed = 0
        for r in pool:
            # Strip JSON unicode escape artifacts like u0022 from scraped emails
            em = r.get("public_email", "")
            if em.startswith(("u0022", "u003e", "u003c")):
                em = em[5:]
                r["public_email"] = em
                if r.get("decision_maker_email", "").startswith(("u0022", "u003e", "u003c")):
                    r["decision_maker_email"] = em
            if not _is_clean(r):
                removed += 1
                continue
            dom = (r.get("domain") or "").lower()
            ph = normalize_phone(r.get("main_phone"))
            if (dom and dom in seen_domains) or (ph and ph in seen_phones):
                removed += 1
                continue
            if dom:
                seen_domains.add(dom)
            if ph:
                seen_phones.add(ph)
            clean.append(r)

        sel = clean[:target]
        res = clean[target:]
        total_selected += len(sel)

        s = d["summary"]
        s["total_qualified_found"] = len(clean)
        s["selected_count"] = len(sel)
        s["shortfall"] = max(0, target - len(sel))
        s["with_public_email"] = sum(
            1 for x in sel if x["public_email"] not in ("", "Unavailable")
        )
        s["with_decision_maker"] = sum(
            1 for x in sel if x["decision_maker_name"] not in ("", "Unavailable")
        )
        s["with_named_leadership_dm"] = sum(
            1
            for x in sel
            if x["decision_maker_name"] not in ("", "Unavailable")
            and "Inferred" not in x["decision_maker_role"]
        )
        s["multi_location_groups"] = sum(
            1 for x in sel if x["num_locations"] >= 2
        )
        s["priority_a"] = sum(1 for x in sel if x["priority"] == "Priority A")
        s["priority_b"] = sum(1 for x in sel if x["priority"] == "Priority B")
        s["priority_c"] = sum(1 for x in sel if x["priority"] == "Priority C")
        d["prospects"] = sel
        d["reserve_prospects"] = res
        p.write_text(json.dumps(d, indent=2), encoding="utf-8")
        print(
            f"{p.name}: {len(sel)}/{target} (pool={len(clean)}, "
            f"removed={removed}, email={s['with_public_email']}, "
            f"dm={s['with_decision_maker']}, named_dm={s['with_named_leadership_dm']}, "
            f"multi={s['multi_location_groups']}, "
            f"A={s['priority_a']} B={s['priority_b']} C={s['priority_c']})"
        )
    print(f"TOTAL CLEAN DEDUPED PROSPECTS: {total_selected} / 1000")


if __name__ == "__main__":
    clean_all()
