# Credoark

**Growth × Technology × Automation** — Credoark agency web experience paired with a multi-source US Dental Practice Lead Generation & Business Intelligence pipeline.

## Repository Structure

```text
credoark/
├── website/                         # Credoark agency frontend (React 19, TypeScript, Vite, GSAP)
├── pipeline/                        # Multi-source dental lead discovery, crawling, scoring & export
├── scripts/                         # Source inspection, search verification, batch cleaning & audit scripts
├── data/batches/                    # Per-metro prospect & reserve JSON batches (7 US metros)
├── Scrapling/                       # Upstream D4Vinci/Scrapling submodule reference
├── US_Dental_Leads_Master.xlsx      # 1,000 verified US dental prospects workbook
├── US_Dental_Leads_Master.csv       # Master CSV export of all 1,000 prospects
├── Outreach_Priority_List.xlsx      # Ranked Priority A/B outreach workbook
├── Dental_Market_Research_Report.md # Market research & opportunity analysis report
└── requirements.txt                 # Python dependencies for pipeline and scripts
```

## 1. Credoark Website (`website/`)

Built with React 19, TypeScript, Vite 8, GSAP, Lucide icons, and bundled Fontsource typography (`Barlow Condensed`, `Cormorant Garamond`, `Inter`, `Manrope`).

### Setup & Commands

```bash
cd website
npm install
npm run dev        # Start local Vite dev server (http://127.0.0.1:5173)
npm run typecheck  # Run tsc --noEmit
npm run build      # Typecheck + production bundle into website/dist/
```

## 2. US Dental Lead Generation & BI Pipeline (`pipeline/`)

Combines DentistsRanked clinic/suburb directories, CMS NPPES federal NPI-1/NPI-2 registry lookups, DuckDuckGo website discovery, concurrent first-party practice website crawling, DNS/MX email validation, and multi-factor lead scoring across 7 US metro areas (1,000 verified distinct businesses).

### Setup & Commands

```bash
pip install -r requirements.txt

# Run all 7 metro batches (or comma-separated batch numbers, e.g. --batches 1,2)
python -m pipeline.run_batch --batches all

# Export US_Dental_Leads_Master.xlsx, US_Dental_Leads_Master.csv,
# Outreach_Priority_List.xlsx, and Dental_Market_Research_Report.md
python -m pipeline.export_deliverables
```

### Batch Cleaning & Audits (`scripts/`)

```bash
python -m scripts.clean_batches
python -m scripts.audit_batches
python -m scripts.audit_priority_a
```
