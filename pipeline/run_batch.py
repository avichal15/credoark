"""Batch execution runner for US Dental Practice Lead Generation."""

import argparse
import asyncio
import json
from collections import Counter
from pathlib import Path

from pipeline.config import METROS, MetroConfig
from pipeline.discovery import (
    discover_metro_candidates,
    resolve_websites_via_ddg_async,
)
from pipeline.scoring import deduplicate_and_score
from pipeline.website_crawler import crawl_unique_domains

DATA_DIR = Path("c:/credoark/data/batches")


async def run_metro_batch(metro: MetroConfig) -> dict:
    """Execute discovery, website crawling, deduplication, and scoring for 1 metro."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    print(
        f"\n=== BATCH {metro.batch_num}: {metro.name} (Target: {metro.target}) ===",
        flush=True,
    )

    clinics, extra_info = await discover_metro_candidates(metro)
    extra_nppes = extra_info["extra_nppes"]

    # 1. Resolve missing websites on DentistsRanked clinics via DuckDuckGo first
    dr_missing = [c for c in clinics if not c.get("official_website")]
    if dr_missing:
        print(
            f"[{metro.name}] Resolving websites for {len(dr_missing)} "
            "DentistsRanked clinics via DuckDuckGo...",
            flush=True,
        )
        await resolve_websites_via_ddg_async(dr_missing, max_queries=len(dr_missing))

    # 2. Crawl all DentistsRanked clinics
    audits = await crawl_unique_domains(clinics, concurrency=16)
    prospects, skipped = deduplicate_and_score(clinics, audits)
    print(
        f"[{metro.name}] After DR crawl: qualified={len(prospects)}, "
        f"skip reasons={dict(Counter(s['reason'] for s in skipped))}",
        flush=True,
    )

    # 3. If still below target, resolve websites for NPPES multi-dentist/specialty orgs
    if len(prospects) < metro.target and extra_nppes:
        max_q = len(extra_nppes)
        print(
            f"[{metro.name}] Have {len(prospects)}/{metro.target} qualified; "
            f"resolving up to {max_q} extra NPPES orgs via DuckDuckGo...",
            flush=True,
        )
        await resolve_websites_via_ddg_async(extra_nppes, max_queries=max_q)
        resolved = [c for c in extra_nppes if c.get("official_website")]
        if resolved:
            extra_audits = await crawl_unique_domains(resolved, concurrency=12)
            audits.update(extra_audits)
            clinics.extend(resolved)
            prospects, skipped = deduplicate_and_score(clinics, audits)
            print(
                f"[{metro.name}] After NPPES DDG resolve: qualified={len(prospects)}, "
                f"skip reasons={dict(Counter(s['reason'] for s in skipped))}",
                flush=True,
            )

    # Trim only if significantly above target? Keep up to target (top scored)
    # Wait: keep all qualified prospects in raw file, and cap at target if > target
    all_qualified_count = len(prospects)
    selected = prospects[: metro.target] if len(prospects) > metro.target else prospects

    n_email = sum(1 for p in selected if p["public_email"] not in ("", "Unavailable"))
    n_dm = sum(
        1 for p in selected if p["decision_maker_name"] not in ("", "Unavailable")
    )
    n_named_dm = sum(
        1
        for p in selected
        if p["decision_maker_name"] not in ("", "Unavailable")
        and "Inferred" not in p["decision_maker_role"]
    )
    n_a = sum(1 for p in selected if p["priority"] == "Priority A")
    n_b = sum(1 for p in selected if p["priority"] == "Priority B")
    n_c = sum(1 for p in selected if p["priority"] == "Priority C")
    n_multi = sum(1 for p in selected if p["num_locations"] >= 2)

    summary = {
        "batch_num": metro.batch_num,
        "metro_id": metro.id,
        "metro_name": metro.name,
        "target": metro.target,
        "total_qualified_found": all_qualified_count,
        "selected_count": len(selected),
        "shortfall": max(0, metro.target - len(selected)),
        "with_public_email": n_email,
        "with_decision_maker": n_dm,
        "with_named_leadership_dm": n_named_dm,
        "multi_location_groups": n_multi,
        "priority_a": n_a,
        "priority_b": n_b,
        "priority_c": n_c,
        "skipped_count": len(skipped),
        "nppes_stats": extra_info["nppes_stats"],
    }

    out_path = DATA_DIR / f"batch_{metro.batch_num}_{metro.id}.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(
            {
                "summary": summary,
                "prospects": selected,
                "reserve_prospects": prospects[metro.target :],
                "skipped_sample": skipped[:50],
            },
            f,
            indent=2,
        )

    print(
        f"\n[BATCH {metro.batch_num} SUMMARY - {metro.name}]\n"
        f"  Qualified selected : {len(selected)} / {metro.target} "
        f"(total qualified pool: {all_qualified_count})\n"
        f"  Publicly listed email: {n_email}\n"
        f"  Decision-makers      : {n_dm} (named leadership/owner: {n_named_dm})\n"
        f"  Multi-location (2+)  : {n_multi}\n"
        f"  Priority breakdown   : A={n_a}, B={n_b}, C={n_c}\n"
        f"  Saved to             : {out_path}",
        flush=True,
    )
    return summary


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--batches",
        type=str,
        default="1",
        help="Comma-separated batch numbers (e.g. 1 or 2,3 or all)",
    )
    args = parser.parse_args()

    if args.batches.strip().lower() == "all":
        target_nums = {m.batch_num for m in METROS}
    else:
        target_nums = {int(x.strip()) for x in args.batches.split(",") if x.strip()}

    for m in METROS:
        if m.batch_num in target_nums:
            asyncio.run(run_metro_batch(m))


if __name__ == "__main__":
    main()
