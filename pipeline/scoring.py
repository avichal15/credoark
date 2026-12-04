"""Deduplication, qualification, lead scoring, and opportunity analysis."""

from collections import defaultdict
from datetime import date

from pipeline.utils import (
    is_directory_or_social,
    is_national_dso,
    normalize_address,
    normalize_name,
)


def _infer_specialty(clinic: dict, site: dict) -> str:
    """Determine primary dental specialty from NPPES, services, and website."""
    npi_spec = (clinic.get("npi_specialty") or "").lower()
    services_str = " ".join(
        (clinic.get("services") or []) + (site.get("high_value_services") or [])
    ).lower()
    name_low = (clinic.get("business_name") or "").lower()

    if "orthodont" in npi_spec or "orthodont" in name_low:
        return "Orthodontics"
    if "endodont" in npi_spec or "endodont" in name_low:
        return "Endodontics"
    if "periodont" in npi_spec or "periodont" in name_low:
        return "Periodontics"
    if "pediatric" in npi_spec or "pediatric" in name_low or "kids" in name_low:
        return "Pediatric Dentistry"
    if "oral" in npi_spec or "oral surgery" in name_low:
        return "Oral & Maxillofacial Surgery"
    if "prosthodont" in npi_spec:
        return "Prosthodontics"
    if "implant" in name_low or (
        "dental implants" in services_str and "all-on-4" in services_str
    ):
        return "Dental Implants & Restorative"
    if "cosmetic" in name_low or (
        "cosmetic dentistry" in services_str and "veneers" in services_str
    ):
        return "General & Cosmetic Dentistry"
    if "invisalign" in services_str or "orthodontics" in services_str:
        return "General, Cosmetic & Invisalign"
    return "General & Family Dentistry"


def _merge_decision_makers(clinic: dict, site: dict) -> list[dict]:
    """Merge NPPES Authorized Official + website leadership into clean DM list."""
    dms: list[dict] = []
    seen: set[str] = set()

    # 1. Website decision-makers first (may include Practice Manager, Marketing Dir, etc.)
    for dm in site.get("website_decision_makers", []):
        nm = (dm.get("name") or "").strip()
        role = (dm.get("role") or "").strip()
        if not nm:
            continue
        key = nm.lower().replace("dr.", "").strip()
        if key not in seen:
            seen.add(key)
            dms.append(
                {
                    "full_name": nm,
                    "role": role or "Practice Leadership",
                    "business_email": site.get("public_email") or "Unavailable",
                    "linkedin_url": dm.get("linkedin_url") or "Unavailable",
                    "source_url": dm.get("source_url")
                    or clinic.get("official_website", ""),
                }
            )

    # 2. NPPES Authorized Official (Owner / President / Managing Dentist)
    ao_name = (clinic.get("npi_official_name") or "").strip()
    if ao_name:
        key = ao_name.lower().split(",")[0].strip()
        if not any(key in s or s in key for s in seen):
            seen.add(key)
            ao_title = (clinic.get("npi_official_title") or "Owner / Official").strip()
            dms.append(
                {
                    "full_name": ao_name,
                    "role": ao_title,
                    "business_email": site.get("public_email") or "Unavailable",
                    "linkedin_url": "Unavailable",
                    "source_url": clinic.get("npi_url") or clinic.get("source_url", ""),
                }
            )

    # 3. If still empty but NPPES or website has a named Dr. (and single/small group)
    if not dms:
        all_docs = site.get("website_dentists") or [
            d["name"] for d in clinic.get("npi_dentists", [])
        ]
        if all_docs:
            dms.append(
                {
                    "full_name": all_docs[0],
                    "role": "Lead Dentist (Inferred from Clinical Roster)",
                    "business_email": site.get("public_email") or "Unavailable",
                    "linkedin_url": "Unavailable",
                    "source_url": (
                        clinic.get("official_website") or clinic.get("npi_url") or ""
                    ),
                }
            )
    return dms


def deduplicate_and_score(
    clinics: list[dict], domain_audits: dict[str, dict]
) -> tuple[list[dict], list[dict]]:
    """Group multi-location branches into parent businesses, score, and qualify."""
    today = date.today().isoformat()

    # Step 1: Group candidate locations into parent business clusters
    clusters: dict[str, list[dict]] = defaultdict(list)
    for c in clinics:
        dom = c.get("domain", "")
        pnorm = c.get("phone_norm", "")
        nname = normalize_name(c.get("business_name"))
        if dom:
            key = f"dom:{dom}"
        elif pnorm:
            key = f"ph:{pnorm}"
        else:
            key = f"nm:{c.get('metro_id', '')}:{nname}"
        clusters[key].append(c)

    # Merge clusters sharing exact same normalized business name within same metro
    merged_clusters: dict[str, list[dict]] = {}
    name_to_key: dict[str, str] = {}
    for key, locs in clusters.items():
        rep = locs[0]
        nname = normalize_name(rep.get("business_name"))
        mkey = f"{rep.get('metro_id', '')}:{nname}" if len(nname) >= 6 else ""
        if mkey and mkey in name_to_key:
            merged_clusters[name_to_key[mkey]].extend(locs)
        else:
            merged_clusters[key] = list(locs)
            if mkey:
                name_to_key[mkey] = key

    prospects: list[dict] = []
    skipped_log: list[dict] = []

    for cluster_key, raw_locs in merged_clusters.items():
        # Deduplicate physical addresses inside cluster
        unique_locs: list[dict] = []
        seen_addrs: set[str] = set()
        for loc in raw_locs:
            na = normalize_address(loc.get("street_address"), loc.get("zip_code"))
            if na and na in seen_addrs:
                continue
            if na:
                seen_addrs.add(na)
            unique_locs.append(loc)

        # Pick primary location (prefer one with website, NPPES match, highest reviews)
        unique_locs.sort(
            key=lambda x: (
                1 if x.get("official_website") else 0,
                1 if x.get("npi_number") else 0,
                x.get("google_review_count") or 0,
            ),
            reverse=True,
        )
        primary = unique_locs[0]
        dom = primary.get("domain", "")
        site = domain_audits.get(dom, {})

        if is_national_dso(
            primary.get("business_name"), primary.get("official_website")
        ) or is_directory_or_social(primary.get("official_website")):
            skipped_log.append(
                {
                    "business_name": primary.get("business_name"),
                    "reason": "National DSO or non-practice directory URL",
                }
            )
            continue

        bname_low = (primary.get("business_name") or "").lower()
        if any(
            w in bname_low
            for w in (
                "high school",
                "elementary school",
                "health department",
                "college of dentistry",
                "training academy",
            )
        ):
            skipped_log.append(
                {
                    "business_name": primary.get("business_name"),
                    "reason": "Public school / government / university clinic",
                }
            )
            continue

        if not site.get("website_available"):
            skipped_log.append(
                {
                    "business_name": primary.get("business_name"),
                    "reason": "Website unreachable or unavailable",
                }
            )
            continue

        if primary.get("source_type") == "NPPES" and not site.get("is_dental_site"):
            skipped_log.append(
                {
                    "business_name": primary.get("business_name"),
                    "reason": "Resolved URL did not verify as dental practice website",
                }
            )
            continue

        # Aggregate dentist count across locations (NPPES + website team roster)
        npi_doc_names = set()
        for loc in unique_locs:
            for d in loc.get("npi_dentists", []):
                npi_doc_names.add(d.get("npi") or d.get("name"))
        web_doc_cnt = site.get("website_dentist_count", 0)
        est_dentists = max(len(npi_doc_names), web_doc_cnt)

        # Multi-location count
        loc_count = max(
            len(unique_locs),
            1 + (primary.get("npi_extra_locations") or 0),
        )
        if loc_count == 1 and 2 <= site.get("website_location_hints", 0) <= 10:
            loc_count = site["website_location_hints"]

        # Exclude very large chains (>20 locations)
        if loc_count > 20:
            skipped_log.append(
                {
                    "business_name": primary.get("business_name"),
                    "reason": f"Large group ({loc_count} locations)",
                }
            )
            continue

        specialty = _infer_specialty(primary, site)
        hv_services = site.get("high_value_services", [])
        mkt_signals = site.get("marketing_signals", [])
        exp_signals = site.get("expansion_signals", [])
        reviews = primary.get("google_review_count") or 0
        rating = primary.get("google_rating")

        # Qualification filter (Section 5)
        is_specialty = (
            specialty != "General & Family Dentistry" or len(hv_services) >= 2
        )
        strong_mkt = len(mkt_signals) >= 2 or reviews >= 50 or len(exp_signals) >= 1
        qualifies = (
            (loc_count >= 2) or (est_dentists >= 2) or is_specialty or strong_mkt
        )
        if not qualifies:
            skipped_log.append(
                {
                    "business_name": primary.get("business_name"),
                    "reason": "Solo practice without multi-dentist/specialty/marketing signal",
                }
            )
            continue

        # Merge decision-makers
        dms = _merge_decision_makers(primary, site)
        top_dm = dms[0] if dms else None

        # Lead Scoring (Section 9 — exact 100-pt rubric)
        pts_locations = 20 if 2 <= loc_count <= 10 else (10 if loc_count > 10 else 0)
        pts_dentists = 15 if est_dentists >= 2 else 0
        is_outdated_or_poor_mobile = site.get(
            "website_quality"
        ) == "Outdated" or not site.get("mobile_responsive")
        pts_website = 15 if is_outdated_or_poor_mobile else 0
        missing_appt_req = not site.get("has_online_appointment_request")
        pts_booking = 15 if missing_appt_req else 0
        has_pub_email = bool(site.get("public_email"))
        has_phone = bool(primary.get("phone"))
        pts_contact = 10 if (has_pub_email and has_phone) else 0
        has_active_mkt = len(mkt_signals) >= 1 or reviews >= 50
        pts_marketing = 10 if has_active_mkt else 0
        pts_independent = 10  # Already filtered out national DSOs
        has_expansion = (
            len(exp_signals) >= 1 or (primary.get("npi_extra_locations") or 0) >= 1
        )
        pts_expansion = 5 if has_expansion else 0

        lead_score = (
            pts_locations
            + pts_dentists
            + pts_website
            + pts_booking
            + pts_contact
            + pts_marketing
            + pts_independent
            + pts_expansion
        )
        if lead_score >= 75:
            priority = "Priority A"
        elif lead_score >= 50:
            priority = "Priority B"
        else:
            priority = "Priority C"

        # Contactability score (0-100)
        mx_stat = site.get("email_verification_status", "Unavailable")
        c_score = 0
        if has_pub_email:
            c_score += 40 if mx_stat == "MX Valid" else 30
        if has_phone:
            c_score += 25
        if site.get("has_contact_form"):
            c_score += 15
        if top_dm and "Inferred" not in top_dm["role"]:
            c_score += 10
        if (
            site.get("facebook_url")
            or site.get("instagram_url")
            or site.get("linkedin_company_url")
        ):
            c_score += 10

        # Digital & Business Opportunity Evaluation (Section 6D)
        opp_outdated = "Yes" if site.get("website_quality") == "Outdated" else "No"
        opp_no_appt = "Yes" if missing_appt_req else "No"
        opp_poor_mobile = "Yes" if not site.get("mobile_responsive") else "No"
        if loc_count >= 2:
            opp_multi_central = (
                "Yes - Multi-location without centralized online booking"
                if not site.get("has_online_booking")
                else "No - Has online booking across locations"
            )
        else:
            opp_multi_central = "N/A (Single Location)"
        opp_active_mkt = (
            f"Yes ({', '.join(mkt_signals[:3])})"
            if mkt_signals
            else ("Yes (High Google review volume)" if reviews >= 50 else "Limited")
        )
        opp_auto_enquiry = (
            "Yes - High (Missing online appt request & live chat)"
            if missing_appt_req and "Patient Chat/Reviews Widget" not in mkt_signals
            else (
                "Yes - Moderate (Form/booking present, AI receptionist can capture missed calls)"
            )
        )
        opp_crm_hyp = (
            "Hypothesis: Multi-location / active marketing without visible CRM/automation "
            "portal; verify current PMS/CRM stack during discovery."
            if (loc_count >= 2 or len(mkt_signals) >= 2)
            else "Hypothesis: Potential manual intake workflow; confirm PMS integration needs."
        )
        opp_high_val = (
            f"Yes ({', '.join(hv_services[:4])})"
            if hv_services
            else "No / General only"
        )

        # Main identified opportunity & pitch recommendation
        if is_outdated_or_poor_mobile and missing_appt_req:
            main_opp = "Outdated/poor-mobile website & no online appointment request"
            pitch_service = "Website Redesign + AI Receptionist & Online Booking"
        elif missing_appt_req:
            main_opp = "Missing online appointment request & automated intake"
            pitch_service = "AI Receptionist Agent + Appointment Automation"
        elif is_outdated_or_poor_mobile:
            main_opp = f"Website modernization ({'; '.join(site.get('outdated_reasons', ['UX refresh']))})"
            pitch_service = "Conversion-Focused Dental Website Redesign"
        elif loc_count >= 2 and not site.get("has_online_booking"):
            main_opp = f"{loc_count}-location group lacking centralized self-scheduling"
            pitch_service = "Multi-Location AI Intake & CRM Automation"
        elif hv_services:
            main_opp = (
                f"High-value {', '.join(hv_services[:2])} lead capture & follow-up"
            )
            pitch_service = "AI Lead Qualification + Marketing & CRM Automation"
        else:
            main_opp = "24/7 AI call/chat enquiry handling & reactivation"
            pitch_service = "AI Receptionist & Patient Workflow Automation"

        # Grounded Personalisation Angle
        angle_parts = [f"{primary.get('city', '')}-based"]
        if loc_count >= 2:
            angle_parts.append(f"{loc_count}-location group")
        elif est_dentists >= 2:
            angle_parts.append(f"{est_dentists}-dentist team")
        if rating and reviews:
            angle_parts.append(
                f"strong reputation ({rating}★ / {reviews} Google reviews)"
            )
        if hv_services:
            angle_parts.append(f"focus on {', '.join(hv_services[:2])}")
        if missing_appt_req:
            angle_parts.append(
                "currently lacks frictionless online appointment request"
            )
        elif is_outdated_or_poor_mobile:
            angle_parts.append("website mobile/speed upgrade opportunity")
        personalisation_angle = "; ".join(angle_parts)

        # Data quality & missing fields
        missing_fields = []
        if not has_pub_email:
            missing_fields.append("public_email")
        if not top_dm or "Inferred" in top_dm["role"]:
            missing_fields.append("named_decision_maker")
        if not site.get("linkedin_company_url"):
            missing_fields.append("linkedin_company")
        if not rating:
            missing_fields.append("google_rating")
        if est_dentists == 0:
            missing_fields.append("dentist_count")

        conf = 55
        if site.get("website_available"):
            conf += 15
        if primary.get("npi_number"):
            conf += 10
        if has_pub_email and mx_stat == "MX Valid":
            conf += 10
        if top_dm and "Inferred" not in top_dm["role"]:
            conf += 5
        if rating:
            conf += 5
        conf = min(conf, 100)

        dq_status = (
            "Verified Complete"
            if len(missing_fields) <= 1
            else ("Verified Partial" if len(missing_fields) <= 3 else "Basic Verified")
        )

        # Aggregate all locations for Multi-location sheet
        all_loc_records = []
        for idx, loc in enumerate(unique_locs, 1):
            all_loc_records.append(
                {
                    "parent_business": primary["business_name"],
                    "metro": primary["metro"],
                    "location_index": idx,
                    "location_name": loc.get("business_name"),
                    "street_address": loc.get("street_address", ""),
                    "city": loc.get("city", ""),
                    "state": loc.get("state", ""),
                    "zip_code": loc.get("zip_code", ""),
                    "phone": loc.get("phone", ""),
                    "website": loc.get("official_website", ""),
                    "source_url": loc.get("source_url", ""),
                }
            )

        record = {
            "business_name": primary["business_name"],
            "official_website": primary["official_website"],
            "domain": dom,
            "main_phone": primary["phone"],
            "public_email": site.get("public_email") or "Unavailable",
            "email_source_url": site.get("email_source_url") or "Unavailable",
            "email_classification": site.get("email_classification", "Unavailable"),
            "email_verification_status": mx_stat,
            "email_mx_host": site.get("email_mx_host", ""),
            "street_address": primary.get("street_address", ""),
            "city": primary.get("city", ""),
            "state": primary.get("state", ""),
            "zip_code": primary.get("zip_code", ""),
            "metro_area": primary["metro"],
            "metro_id": primary["metro_id"],
            "num_locations": loc_count,
            "estimated_dentists": est_dentists if est_dentists > 0 else "Unavailable",
            "dental_specialty": specialty,
            "services_offered": ", ".join((primary.get("services") or hv_services)[:8]),
            "business_description": site.get("business_description") or "",
            # Decision maker summary
            "decision_maker_name": top_dm["full_name"] if top_dm else "Unavailable",
            "decision_maker_role": top_dm["role"] if top_dm else "Unavailable",
            "decision_maker_email": (
                top_dm["business_email"] if top_dm else "Unavailable"
            ),
            "decision_maker_linkedin": (
                top_dm["linkedin_url"] if top_dm else "Unavailable"
            ),
            "decision_maker_source": top_dm["source_url"] if top_dm else "Unavailable",
            "all_decision_makers": dms,
            # Digital presence
            "website_available": "Yes",
            "http_status": site.get("http_status", 200),
            "load_time_ms": site.get("load_time_ms", 0),
            "website_quality": site.get("website_quality", "Adequate"),
            "mobile_responsive": "Yes" if site.get("mobile_responsive") else "No",
            "has_online_appointment_request": (
                "Yes" if site.get("has_online_appointment_request") else "No"
            ),
            "has_contact_form": "Yes" if site.get("has_contact_form") else "No",
            "has_online_booking": "Yes" if site.get("has_online_booking") else "No",
            "booking_provider": site.get("booking_provider") or "None detected",
            "facebook_url": site.get("facebook_url") or "Unavailable",
            "instagram_url": site.get("instagram_url") or "Unavailable",
            "linkedin_company_url": site.get("linkedin_company_url") or "Unavailable",
            "google_maps_url": primary.get("google_maps_url") or "Unavailable",
            "google_rating": rating if rating is not None else "Unavailable",
            "google_review_count": reviews if reviews > 0 else "Unavailable",
            # Opportunity analysis
            "opp_outdated_website": opp_outdated,
            "opp_lacks_appt_request": opp_no_appt,
            "opp_poor_mobile": opp_poor_mobile,
            "opp_multi_loc_uncentralised": opp_multi_central,
            "opp_active_marketing": opp_active_mkt,
            "opp_automated_enquiry": opp_auto_enquiry,
            "opp_crm_workflow_hypothesis": opp_crm_hyp,
            "opp_high_value_services": opp_high_val,
            "expansion_signals": ", ".join(exp_signals)
            if exp_signals
            else "None observed",
            # Scoring
            "lead_score": lead_score,
            "priority": priority,
            "contactability_score": c_score,
            "score_breakdown": (
                f"Loc:{pts_locations} Dent:{pts_dentists} Web:{pts_website} "
                f"Book:{pts_booking} Contact:{pts_contact} Mkt:{pts_marketing} "
                f"Indep:{pts_independent} Exp:{pts_expansion}"
            ),
            # Outreach
            "main_identified_opportunity": main_opp,
            "suggested_service": pitch_service,
            "personalisation_angle": personalisation_angle,
            "contact_status": "Ready for Review (Not Contacted)",
            # Audit & provenance
            "npi_number": primary.get("npi_number") or "Unavailable",
            "source_url": primary.get("source_url", ""),
            "npi_url": primary.get("npi_url") or "Unavailable",
            "date_collected": today,
            "last_verification_date": today,
            "confidence_score": conf,
            "missing_fields": ", ".join(missing_fields) if missing_fields else "None",
            "data_quality_status": dq_status,
            "locations": all_loc_records,
        }
        prospects.append(record)

    # Sort highest quality & score first
    prospects.sort(
        key=lambda r: (
            r["lead_score"],
            r["contactability_score"],
            r["confidence_score"],
        ),
        reverse=True,
    )
    return prospects, skipped_log
