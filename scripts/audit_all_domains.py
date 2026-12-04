import json
from pathlib import Path

bad_desc_phrases = [
    "see free details",
    "find accepted dental",
    "free clinic information",
    "dental practice profile at",
    "view patient reviews, services offered",
    "learn about dr.",
    "book an appointment with",
    "conveniently located at",
    "get doctor contact",
    "practo",
]
sus_words = (
    "aetna", "practo", "mylife", "aedit", "verview", "weence", "toothcompass",
    "patientconnect", "lp-dentistry", "dentalpresence", "dentalprices",
    "dentistsok", "dentistsinfo", "us-info", "thewdentalgroup", "zivadoc",
    "myspecialty", "yellow", "whitepages", "superpages", "bbb", "yelp",
    "npi", "finder", "directory", "provider", "lookup", "vitals", "carecredit",
    "cigna", "metlife", "humana", "deltadental", "solstice", "freeclinic",
    "healthprofs", "theravive", "sharecare", "doximity", "doctor", "dentist",
)
ok_words = (
    "dentalcare", "dentistry", "familydental", "dentalgroup",
    "periospecialists", "orthodontics", "endodontics", "valleyspecialists",
    "rosevillespecialists", "theocdoc", "cincytoothdoc", "immediatecare",
    "dentists", "dentalarts", "dentalspecialists", "pediatricdentist",
    "cosmeticdentist", "holisticdentist", "kidsdentist", "implant",
)

for p in sorted(Path("c:/credoark/data/batches").glob("batch_*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    for r in d["prospects"] + d.get("reserve_prospects", []):
        dl = r["business_description"].lower()
        dom = r["domain"]
        hit_desc = any(ph in dl for ph in bad_desc_phrases)
        hit_dom = any(w in dom for w in sus_words) and not any(
            ok in dom for ok in ok_words
        )
        if hit_desc or hit_dom:
            print(
                f"{p.name[:12]} | {dom:32s} | {r['business_name'][:32]:32s} | "
                f"{r['business_description'][:60]}"
            )
