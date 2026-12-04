import json
from pathlib import Path

BATCH_DIR = Path("c:/credoark/data/batches")
SUS_WORDS = (
    "npi", "vital", "whereorg", "biz", "doc", "find", "rank", "rate",
    "list", "dir", "map", "yelp", "med", "network", "lookup", "provider",
    "healthgrade", "opencare", "webmd", "chamber", "bbb", "manta",
)

for p in sorted(BATCH_DIR.glob("batch_*.json")):
    d = json.loads(p.read_text(encoding="utf-8"))
    sel = d["prospects"]
    res = d.get("reserve_prospects", [])
    sus = [
        f"{x['domain']} -> {x['business_name']}"
        for x in sel
        if any(w in x["domain"] for w in SUS_WORDS)
    ]
    print(f"=== {p.name}: selected={len(sel)}, reserve={len(res)} ===")
    for s in sus:
        print(" ", s)
