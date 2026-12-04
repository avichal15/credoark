"""Generate all 4 final deliverables from completed batch JSON files."""

import csv
import json
from collections import Counter
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from pipeline.config import METROS

BATCH_DIR = Path("c:/credoark/data/batches")
OUT_DIR = Path("c:/credoark")

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)
ALT_FILL = PatternFill("solid", fgColor="F5F8FC")


def load_all_batches() -> tuple[list[dict], list[dict]]:
    """Load prospects and batch summaries from saved batch files."""
    prospects: list[dict] = []
    summaries: list[dict] = []
    seen_domains: set[str] = set()
    seen_names: set[str] = set()

    for m in METROS:
        p = BATCH_DIR / f"batch_{m.batch_num}_{m.id}.json"
        if not p.exists():
            continue
        with open(p, encoding="utf-8") as f:
            data = json.load(f)
        summaries.append(data["summary"])
        for rec in data.get("prospects", []):
            dom = (rec.get("domain") or "").lower()
            nm_key = f"{rec.get('business_name','').lower()}|{rec.get('phone','')}"
            if (dom and dom in seen_domains) or nm_key in seen_names:
                continue
            if dom:
                seen_domains.add(dom)
            seen_names.add(nm_key)
            prospects.append(rec)

    return prospects, summaries


def _style_sheet(ws, rows: list[list], col_widths: list[int] | None = None):
    """Write rows with clean header styling, freeze pane, and auto-widths."""
    for r_idx, row in enumerate(rows, 1):
        for c_idx, val in enumerate(row, 1):
            cell = ws.cell(row=r_idx, column=c_idx, value=val)
            if r_idx == 1:
                cell.fill = HEADER_FILL
                cell.font = HEADER_FONT
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            else:
                cell.alignment = Alignment(vertical="top", wrap_text=False)
                if r_idx % 2 == 0:
                    cell.fill = ALT_FILL
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(rows[0]))}{len(rows)}"
    for c_idx in range(1, len(rows[0]) + 1):
        if col_widths and c_idx - 1 < len(col_widths):
            ws.column_dimensions[get_column_letter(c_idx)].width = col_widths[c_idx - 1]
        else:
            max_len = max(
                len(str(rows[r][c_idx - 1] or ""))
                for r in range(min(len(rows), 80))
            )
            ws.column_dimensions[get_column_letter(c_idx)].width = min(max(max_len + 4, 14), 45)


MASTER_HEADERS = [
    "Business Name", "Official Website", "Main Phone", "Public Business Email",
    "Email Classification", "Email Verification Status", "Street Address",
    "City", "State", "ZIP Code", "Metropolitan Area",
    "Practice Locations", "Estimated Dentists", "Dental Specialty",
    "Services Offered", "Business Description",
    "Decision Maker Name", "Decision Maker Role", "Decision Maker Email",
    "Decision Maker LinkedIn", "Decision Maker Source URL",
    "Website Available", "HTTP Status", "Load Time (ms)", "Website Quality",
    "Mobile Responsive", "Online Appt Request", "Contact Form",
    "Online Booking", "Booking Provider", "Facebook URL", "Instagram URL",
    "LinkedIn Company URL", "Google Maps URL", "Google Rating",
    "Google Review Count",
    "Opp: Outdated Website", "Opp: Lacks Appt Request", "Opp: Poor Mobile",
    "Opp: Multi-Loc Uncentralised", "Opp: Active Marketing",
    "Opp: Automated Enquiry", "Opp: CRM/Workflow Hypothesis",
    "Opp: High-Value Services", "Expansion/Recruitment Signals",
    "Lead Score (0-100)", "Priority Tier", "Contactability Score (0-100)",
    "Score Breakdown", "Main Identified Opportunity", "Suggested Service",
    "Personalisation Angle", "NPI Number", "Primary Source URL",
    "Confidence Score", "Missing Fields", "Data Quality Status",
    "Date Collected", "Last Verification Date",
]


def _prospect_to_master_row(p: dict) -> list:
    return [
        p["business_name"], p["official_website"], p["main_phone"],
        p["public_email"], p["email_classification"], p["email_verification_status"],
        p["street_address"], p["city"], p["state"], p["zip_code"],
        p["metro_area"], p["num_locations"], p["estimated_dentists"],
        p["dental_specialty"], p["services_offered"], p["business_description"],
        p["decision_maker_name"], p["decision_maker_role"],
        p["decision_maker_email"], p["decision_maker_linkedin"],
        p["decision_maker_source"], p["website_available"], p["http_status"],
        p["load_time_ms"], p["website_quality"], p["mobile_responsive"],
        p["has_online_appointment_request"], p["has_contact_form"],
        p["has_online_booking"], p["booking_provider"], p["facebook_url"],
        p["instagram_url"], p["linkedin_company_url"], p["google_maps_url"],
        p["google_rating"], p["google_review_count"],
        p["opp_outdated_website"], p["opp_lacks_appt_request"],
        p["opp_poor_mobile"], p["opp_multi_loc_uncentralised"],
        p["opp_active_marketing"], p["opp_automated_enquiry"],
        p["opp_crm_workflow_hypothesis"], p["opp_high_value_services"],
        p["expansion_signals"], p["lead_score"], p["priority"],
        p["contactability_score"], p["score_breakdown"],
        p["main_identified_opportunity"], p["suggested_service"],
        p["personalisation_angle"], p["npi_number"], p["source_url"],
        p["confidence_score"], p["missing_fields"], p["data_quality_status"],
        p["date_collected"], p["last_verification_date"],
    ]


def export_master_xlsx(prospects: list[dict], summaries: list[dict]) -> Path:
    """Build US_Dental_Leads_Master.xlsx with all 9 required sheets."""
    wb = openpyxl.Workbook()
    # 1. Master Leads
    ws_master = wb.active
    assert ws_master is not None
    ws_master.title = "Master Leads"
    _style_sheet(
        ws_master, [MASTER_HEADERS] + [_prospect_to_master_row(p) for p in prospects]
    )

    # 2-4. Priority A, B, C
    for tier, sname in [
        ("Priority A", "Priority A Leads"),
        ("Priority B", "Priority B Leads"),
        ("Priority C", "Priority C Leads"),
    ]:
        ws = wb.create_sheet(sname)
        sub = [p for p in prospects if p["priority"] == tier]
        _style_sheet(ws, [MASTER_HEADERS] + [_prospect_to_master_row(p) for p in sub])

    # 5. City-wise Breakdown
    ws_city = wb.create_sheet("City-wise Breakdown")
    city_rows: list[list] = [[
        "Metropolitan Area", "Target Allocation", "Qualified Collected",
        "Shortfall / Variance", "Priority A", "Priority B", "Priority C",
        "Multi-Location Groups (2+)", "With Public Email",
        "With Named Decision Maker", "Avg Lead Score", "Avg Contactability",
    ]]
    for m in METROS:
        sub = [p for p in prospects if p["metro_id"] == m.id]
        n = len(sub)
        n_a = sum(1 for p in sub if p["priority"] == "Priority A")
        n_b = sum(1 for p in sub if p["priority"] == "Priority B")
        n_c = sum(1 for p in sub if p["priority"] == "Priority C")
        n_ml = sum(1 for p in sub if p["num_locations"] >= 2)
        n_em = sum(1 for p in sub if p["public_email"] != "Unavailable")
        n_dm = sum(
            1
            for p in sub
            if p["decision_maker_name"] != "Unavailable"
            and "Inferred" not in p["decision_maker_role"]
        )
        avg_ls = round(sum(p["lead_score"] for p in sub) / n, 1) if n else 0
        avg_cs = round(sum(p["contactability_score"] for p in sub) / n, 1) if n else 0
        city_rows.append([
            m.name, m.target, n, n - m.target, n_a, n_b, n_c,
            n_ml, n_em, n_dm, avg_ls, avg_cs,
        ])
    _style_sheet(ws_city, city_rows)

    # 6. Multi-location Dental Groups
    ws_multi = wb.create_sheet("Multi-location Dental Groups")
    multi_rows = [[
        "Parent Business Name", "Metropolitan Area", "Total Locations",
        "Linked Branch #", "Branch Name", "Street Address", "City",
        "State", "ZIP Code", "Phone", "Official Website",
        "Lead Score", "Priority Tier", "Source URL",
    ]]
    for p in prospects:
        if p["num_locations"] < 2:
            continue
        for loc in p.get("locations", []):
            multi_rows.append([
                p["business_name"], p["metro_area"], p["num_locations"],
                loc.get("location_index", 1), loc.get("location_name", p["business_name"]),
                loc.get("street_address", ""), loc.get("city", ""),
                loc.get("state", ""), loc.get("zip_code", ""),
                loc.get("phone", ""), p["official_website"],
                p["lead_score"], p["priority"], loc.get("source_url", p["source_url"]),
            ])
    _style_sheet(ws_multi, multi_rows)

    # 7. Decision Makers
    ws_dm = wb.create_sheet("Decision Makers")
    dm_rows = [[
        "Business Name", "Metropolitan Area", "Official Website",
        "Full Name", "Professional Role", "Public Business Email",
        "LinkedIn URL", "Source URL", "Priority Tier", "Lead Score",
    ]]
    for p in prospects:
        dms = p.get("all_decision_makers") or []
        if not dms:
            dm_rows.append([
                p["business_name"], p["metro_area"], p["official_website"],
                "Unavailable", "Unavailable", p["public_email"],
                "Unavailable", p["source_url"], p["priority"], p["lead_score"],
            ])
        else:
            for dm in dms:
                dm_rows.append([
                    p["business_name"], p["metro_area"], p["official_website"],
                    dm.get("full_name", "Unavailable"),
                    dm.get("role", "Unavailable"),
                    dm.get("business_email", p["public_email"]),
                    dm.get("linkedin_url", "Unavailable"),
                    dm.get("source_url", p["source_url"]),
                    p["priority"], p["lead_score"],
                ])
    _style_sheet(ws_dm, dm_rows)

    # 8. Data Quality Report
    ws_dq = wb.create_sheet("Data Quality Report")
    dq_rows = [[
        "Business Name", "Metropolitan Area", "Confidence Score",
        "Data Quality Status", "Missing Fields", "Website Available",
        "Website Quality", "Load Time (ms)", "Email Classification",
        "Email Verification Status", "NPI Verified",
    ]]
    for p in prospects:
        dq_rows.append([
            p["business_name"], p["metro_area"], p["confidence_score"],
            p["data_quality_status"], p["missing_fields"],
            p["website_available"], p["website_quality"], p["load_time_ms"],
            p["email_classification"], p["email_verification_status"],
            "Yes" if p["npi_number"] != "Unavailable" else "No",
        ])
    _style_sheet(ws_dq, dq_rows)

    # 9. Sources and Verification
    ws_src = wb.create_sheet("Sources and Verification")
    src_rows = [[
        "Business Name", "Metropolitan Area", "Official Website",
        "Primary Source URL", "NPPES Registry URL", "Public Business Email",
        "Email Source URL", "Email Classification", "Email Verification Status",
        "MX Host", "Date Collected", "Last Verification Date",
    ]]
    for p in prospects:
        src_rows.append([
            p["business_name"], p["metro_area"], p["official_website"],
            p["source_url"], p["npi_url"], p["public_email"],
            p["email_source_url"], p["email_classification"],
            p["email_verification_status"], p["email_mx_host"],
            p["date_collected"], p["last_verification_date"],
        ])
    _style_sheet(ws_src, src_rows)

    out_path = OUT_DIR / "US_Dental_Leads_Master.xlsx"
    wb.save(out_path)
    return out_path


def export_master_csv(prospects: list[dict]) -> Path:
    """Export flat US_Dental_Leads_Master.csv."""
    out_path = OUT_DIR / "US_Dental_Leads_Master.csv"
    with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(MASTER_HEADERS)
        for p in prospects:
            writer.writerow(_prospect_to_master_row(p))
    return out_path


def export_outreach_xlsx(prospects: list[dict]) -> Path:
    """Export Outreach_Priority_List.xlsx sorted by Priority & Contactability."""
    wb = openpyxl.Workbook()
    ws = wb.active
    assert ws is not None
    ws.title = "Outreach Priority List"
    headers = [
        "Priority", "Business Name", "City", "Website", "Decision-Maker",
        "Public Business Email", "Phone Number", "Main Identified Opportunity",
        "Suggested Service to Pitch", "Personalisation Angle",
        "Source URL", "Contact Status",
    ]
    sorted_p = sorted(
        prospects,
        key=lambda r: (r["lead_score"], r["contactability_score"]),
        reverse=True,
    )
    rows = [headers]
    for p in sorted_p:
        dm_display = (
            f"{p['decision_maker_name']} ({p['decision_maker_role']})"
            if p["decision_maker_name"] != "Unavailable"
            else "Unavailable"
        )
        rows.append([
            f"{p['priority']} ({p['lead_score']})",
            p["business_name"],
            f"{p['city']}, {p['state']}",
            p["official_website"],
            dm_display,
            p["public_email"],
            p["main_phone"],
            p["main_identified_opportunity"],
            p["suggested_service"],
            p["personalisation_angle"],
            p["source_url"],
            p["contact_status"],
        ])
    _style_sheet(ws, rows)
    out_path = OUT_DIR / "Outreach_Priority_List.xlsx"
    wb.save(out_path)
    return out_path


def export_market_report(prospects: list[dict], summaries: list[dict]) -> Path:
    """Generate Dental_Market_Research_Report.md from verified dataset."""
    total = len(prospects)
    n_email = sum(1 for p in prospects if p["public_email"] != "Unavailable")
    n_mx = sum(1 for p in prospects if p["email_verification_status"] == "MX Valid")
    n_phone = sum(1 for p in prospects if p["main_phone"])
    n_dm_all = sum(1 for p in prospects if p["decision_maker_name"] != "Unavailable")
    n_dm_named = sum(
        1
        for p in prospects
        if p["decision_maker_name"] != "Unavailable"
        and "Inferred" not in p["decision_maker_role"]
    )
    n_multi = sum(1 for p in prospects if p["num_locations"] >= 2)
    n_2_10 = sum(1 for p in prospects if 2 <= p["num_locations"] <= 10)
    n_a = sum(1 for p in prospects if p["priority"] == "Priority A")
    n_b = sum(1 for p in prospects if p["priority"] == "Priority B")
    n_c = sum(1 for p in prospects if p["priority"] == "Priority C")
    n_outdated = sum(1 for p in prospects if p["website_quality"] == "Outdated")
    n_no_mob = sum(1 for p in prospects if p["mobile_responsive"] == "No")
    n_no_appt = sum(1 for p in prospects if p["has_online_appointment_request"] == "No")
    n_no_book = sum(1 for p in prospects if p["has_online_booking"] == "No")
    n_form = sum(1 for p in prospects if p["has_contact_form"] == "Yes")

    spec_counts = Counter(p["dental_specialty"] for p in prospects)
    loc_dist = Counter(
        "1 Location (Multi-Dentist / Specialty / High-Growth)"
        if p["num_locations"] == 1
        else ("2–3 Locations" if p["num_locations"] <= 3 else "4–10+ Locations")
        for p in prospects
    )

    lines = [
        "# US Dental Practice Lead Generation & Business Intelligence Report",
        "",
        "## 1. Market Overview",
        f"- **Total Verified Distinct Parent Dental Businesses:** {total}",
        f"- **Priority Breakdown:** Priority A (75–100): **{n_a}** | Priority B (50–74): **{n_b}** | Priority C (<50): **{n_c}**",
        f"- **Multi-Location Dental Groups (2+ locations):** **{n_multi}** ({n_2_10} in the core 2–10 location sweet spot)",
        "- **Methodology:** Multi-source Scrapling pipeline combining DentistsRanked clinic & suburb directories, CMS NPPES federal NPI-1/NPI-2 registry cross-referencing, first-party practice website crawling, and non-intrusive DNS/MX validation.",
        "",
        "## 2. City-Wise Prospect Counts",
        "| Metropolitan Area | Target | Collected | Variance | Priority A | Priority B | Priority C | Multi-Location (2+) | Public Email |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for m in METROS:
        sub = [p for p in prospects if p["metro_id"] == m.id]
        n = len(sub)
        lines.append(
            f"| {m.name} | {m.target} | {n} | {n - m.target:+d} | "
            f"{sum(1 for p in sub if p['priority']=='Priority A')} | "
            f"{sum(1 for p in sub if p['priority']=='Priority B')} | "
            f"{sum(1 for p in sub if p['priority']=='Priority C')} | "
            f"{sum(1 for p in sub if p['num_locations']>=2)} | "
            f"{sum(1 for p in sub if p['public_email']!='Unavailable')} |"
        )

    lines.extend([
        "",
        "## 3. Practice-Size Distribution",
        *[f"- **{k}:** {v} ({round(v*100/total,1) if total else 0}%)" for k, v in loc_dist.most_common()],
        "",
        "## 4. Most Common Dental Specialties",
        *[f"- **{k}:** {v} ({round(v*100/total,1) if total else 0}%)" for k, v in spec_counts.most_common()],
        "",
        "## 5. Multi-Location Dental Groups",
        f"- Total independent/regional multi-location groups identified: **{n_multi}**",
        "- Top multi-location Priority A prospects are detailed in `Multi-location Dental Groups` inside `US_Dental_Leads_Master.xlsx`.",
        "",
        "## 6. Website Quality & Digital Presence Observations",
        f"- **Outdated Websites:** {n_outdated} ({round(n_outdated*100/total,1) if total else 0}%)",
        f"- **Non-Mobile-Responsive (Missing Viewport Meta):** {n_no_mob} ({round(n_no_mob*100/total,1) if total else 0}%)",
        f"- **Missing Online Appointment Request:** {n_no_appt} ({round(n_no_appt*100/total,1) if total else 0}%)",
        f"- **No Real-Time Self-Booking Widget:** {n_no_book} ({round(n_no_book*100/total,1) if total else 0}%)",
        f"- **Working Contact Form Detected:** {n_form} ({round(n_form*100/total,1) if total else 0}%)",
        "",
        "## 7. Common Automation & AI Transformation Opportunities",
        f"- **AI Receptionist & Automated Appointment Intake:** {n_no_appt} practices lack online appointment requests, creating immediate missed-lead capture upside.",
        "- **Centralized Multi-Location Scheduling & CRM Workflows:** Multi-location practices without integrated booking widgets frequently rely on per-office phone trees.",
        "- **High-Value Service Lead Nurture:** Practices promoting dental implants, cosmetic veneers, and Invisalign represent high ticket values where speed-to-lead automation pays back quickly.",
        "- *Note on CRM Assumptions:* Absence of visible third-party booking/chat widgets is recorded as a discovery hypothesis rather than claiming lack of internal practice management software.",
        "",
        "## 8. Contact Availability Statistics",
        f"- **Main Business Phone Verified:** {n_phone} ({round(n_phone*100/total,1) if total else 0}%)",
        f"- **Publicly Listed Business Email:** {n_email} ({round(n_email*100/total,1) if total else 0}%) — **{n_mx}** confirmed `MX Valid` via DNS.",
        f"- **Decision-Maker Identified (Owner / Leadership / Lead Dentist):** {n_dm_all} ({round(n_dm_all*100/total,1) if total else 0}%), including **{n_dm_named}** explicitly named Owners/Authorized Officials/Managers.",
        "",
        "## 9. Data Limitations",
        "- Public websites frequently route patient inquiries through web contact forms rather than publishing raw `mailto:` addresses, explaining why email availability is lower than phone/form availability.",
        "- Inferred email addresses were strictly excluded per policy; missing emails are explicitly marked `Unavailable`.",
        "- LinkedIn personal profile URLs for practice owners are marked `Unavailable` unless publicly linked on the practice's own website.",
        "",
        "## 10. Recommendations for Initial Outreach",
        "1. **Wave 1 (Priority A with MX-Valid Public Email):** Focus first on 2–10 location groups and multi-dentist specialty clinics scoring 75–100 with verified public email addresses.",
        "2. **Wave 2 (Priority A/B Phone + Contact Form):** Use personalized audit hooks referencing exact missing online booking, mobile usability gaps, and high-value implant/cosmetic services.",
        "3. **Compliance:** Execute outreach manually or via approved B2B CAN-SPAM compliant sequences with full sender identity, postal address, and functional opt-out handling.",
        "",
        "### Top 15 Immediate Priority Outreach Targets",
        "| Priority | Score | Business Name | Metro | Locations | Public Email | Phone | Main Opportunity |",
        "|---|---:|---|---|---:|---|---|---|",
    ])
    top15 = sorted(
        prospects,
        key=lambda r: (r["lead_score"], r["contactability_score"]),
        reverse=True,
    )[:15]
    for p in top15:
        lines.append(
            f"| {p['priority']} | {p['lead_score']} | {p['business_name']} | "
            f"{p['metro_area']} | {p['num_locations']} | {p['public_email']} | "
            f"{p['main_phone']} | {p['main_identified_opportunity']} |"
        )

    out_path = OUT_DIR / "Dental_Market_Research_Report.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def main():
    prospects, summaries = load_all_batches()
    print(f"Loaded {len(prospects)} deduplicated parent prospects across {len(summaries)} batches.")
    p1 = export_master_xlsx(prospects, summaries)
    p2 = export_master_csv(prospects)
    p3 = export_market_report(prospects, summaries)
    p4 = export_outreach_xlsx(prospects)
    print("Exported:", p1, p2, p3, p4, sep="\n  ")


if __name__ == "__main__":
    main()
