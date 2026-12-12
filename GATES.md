# Gates: Credoark — Full Catalog, Glass Work Cards, Scroll-Driven Mobile Motion, Centred Enquiry, No Orange Eyebrows

OWNS: website/src/data/clients.ts, website/src/components/sections/ClientsSection.tsx, website/src/components/sections/ProjectsSection.tsx, website/src/components/sections/ServicesSection.tsx, website/src/components/sections/EnquirySection.tsx, website/src/styles/clients.css, website/src/styles/sections.css, website/src/styles/enquiry.css, website/src/styles/footer.css, website/scripts/verify-credoark-v12.mjs, GATES.md

Scope: Encode the five things the user asked for in the latest request, each one measured, not asserted:
(1) the catalog is COMPLETELY filled — 24 cells, every one carrying a name plus a sector caption, zero "Reserved" placeholders, and no orange text anywhere in it;
(2) Selected Work cards are dark translucent glass with small tag chips, no sector line inside the card, and every card fits fully in the viewport;
(3) on mobile the work slider advances 01 -> 04 purely from PAGE scroll, with no tap or swipe;
(4) on mobile the Core Capabilities pillar switches purely from PAGE scroll, starting at pillar 1, with the whole theatre fitting one screen and nothing clipped;
(5) the enquiry section is one centred wizard with no left column, and no small orange eyebrow text survives anywhere on the site.

- [x] G1: TypeScript and the Vite production build pass with zero errors after every edit
  CHECK: node scripts/verify-build.mjs
  EXPECT: BUILD_VERIFIED_OK
  CWD: website
  EVIDENCE: exit 0, BUILD_VERIFIED_OK. `npx tsc --noEmit` exit 0 on the final tree.

- [x] G2: Catalog is a filled 6x4 matrix of LOGO + NAME ONLY — 24 cells on desktop and 24 visible on mobile, every cell renders exactly one text node (the company name) and no sector/category caption beneath it, the word "Reserved" appears nowhere, and no text node in the catalog is ember-coloured
  CHECK: node scripts/verify-credoark-v12.mjs clients-nameonly
  EXPECT: CLIENTS_NAMEONLY_OK
  CWD: website
  EVIDENCE: exit 0, CLIENTS_NAMEONLY_OK. Desktop 1366x660: cellCount 24, `.client-dozfx-work` nodes 0, cells whose text-node count != 1: none, cells missing a logo mark: 0, uniform cell height 126px, overflow false. Mobile 390x844: cellCount 24, work nodes 0, badTextCount none, noLogo 0, uniform height 128px, overflow false. Sample cells read exactly ["Aarti Sun Energy"], ["RS Builder Group"], ["Peacock Law Office"].

- [x] G3: Selected Work desktop cards are dark translucent glass with backdrop-filter, carry at least two tag chips each, show no sector/eyebrow line inside the card body, and every card's bounding box sits fully inside the pinned stage at 1366x660 and 1120x580
  CHECK: node scripts/verify-credoark-v12.mjs work-desktop-glass
  EXPECT: WORK_DESKTOP_GLASS_OK
  CWD: website
  EVIDENCE: exit 0, WORK_DESKTOP_GLASS_OK. Both viewports, all 4 cards: bg rgba(10, 18, 17, 0.72) (alpha 0.72, not opaque), backdrop-filter blur(18px) saturate(1.2), chips 3, sector false, clipped false, textClipped 0. 1366x660 bottomOverflow -121 to -127px; 1120x580 bottomOverflow -87 to -93px.

- [x] G4: Selected Work on mobile 390x844 advances from card 1 to card 4 driven only by page scroll — the rail transform changes monotonically and the 01/04 counter reaches 04 with zero clicks, zero taps and zero horizontal swipes
  CHECK: node scripts/verify-credoark-v12.mjs work-mobile-scrub
  EXPECT: WORK_MOBILE_SCRUB_OK
  CWD: website
  EVIDENCE: exit 0, WORK_MOBILE_SCRUB_OK. Pre-scroll x -0.2, counter "01 / 04", dot 0, focused MediStudyGo. Sweep of 10 page-scroll steps: x -160.78, -321.97, -482.79, -643.63, -804.93, -965.53, -1106, -1106, -1106, -1106 (monotonic). Counters 01/04 -> 02/04 -> 03/04 -> 04/04. Dots 0, 1, 2, 3. No input events dispatched other than window.scrollTo.

- [x] G5: Core Capabilities on mobile 390x844 has real scroll travel (section taller than two screens), starts on pillar 1, advances through pillars 2, 3 and 4 from page scroll alone, and clips zero text inside the pinned stage
  CHECK: node scripts/verify-credoark-v12.mjs services-mobile-scrub
  EXPECT: SERVICES_MOBILE_SCRUB_OK
  CWD: website
  EVIDENCE: exit 0, SERVICES_MOBILE_SCRUB_OK. Section offsetHeight 3038 (> 2 x 844). Pre-scroll active 0 "Digital Experiences & Web Flagships". Index sequence across the sweep: 0, 0, 1, 1, 2, 2, 3, 3, 3, 3, 3 — all of 0, 1, 2, 3 observed. Stage top 0 / bottom 844 at vh 844, clipped 0, overflow false, ember 0.

- [x] G6: Enquiry is a single centred wizard — no left manifesto column, wizard horizontally centred at 1366x660 and 390x844, and no ember text inside the section
  CHECK: node scripts/verify-credoark-v12.mjs enquiry-centred
  EXPECT: ENQUIRY_CENTRED_OK
  CWD: website
  EVIDENCE: exit 0, ENQUIRY_CENTRED_OK. 1366x660: cols 1, card x 297 w 760 h 352, card centre 677 vs viewport centre 683 (-6px), manifestoVisible false, leftText 0, overflow false, ember 0. 390x844: cols 1, card x 24 w 342 h 659, centre 195 vs 195 (0px), manifestoVisible false, leftText 0, overflow false, ember 0.

- [x] G7: No small ember eyebrow text survives anywhere on the site — a full-document text-node scan finds zero ember-coloured nodes at or below 15px font size, with the footer reveal scrolled into view so its labels are painted
  CHECK: node scripts/verify-credoark-v12.mjs no-ember-eyebrows
  EXPECT: NO_EMBER_EYEBROWS_OK
  CWD: website
  EVIDENCE: exit 0, NO_EMBER_EYEBROWS_OK. smallCount 0. Only remaining ember text node in the whole document is "What's Next" at 70.4px in the hero, which is display type and was never in scope. The two footer column labels "Navigate" and "Studio Desk" were rgb(217, 121, 88) at 15px and are now rgba(241, 237, 228, 0.62).

- [x] G8: Cross-viewport geometry integrity for the catalog, work, services and enquiry sections at 1366x660, 1120x580 and 390x844 — zero document horizontal overflow, zero clipped text nodes, zero nodes escaping the document edge
  CHECK: node scripts/verify-credoark-v12.mjs cross-viewport-geometry
  EXPECT: CROSS_VIEWPORT_GEOMETRY_OK
  CWD: website
  EVIDENCE: exit 0, CROSS_VIEWPORT_GEOMETRY_OK. All 12 viewport x section pairs: docOverflow false, clipped 0. Desktop offDoc -11px (content narrower than viewport), mobile offDoc 0.

NOTE: G5 was previously written to assert a mobile tab-only interface, and G4 previously asserted a vertical single-column deck. Both encoded my own misreading of the user's word "scrollability": they meant that page scroll must drive the same motion the desktop has, not that the deck becomes a vertical list. Those expectations are corrected here, not relaxed — G4 and G5 now require page-scroll-driven progression and a measurement that shows the active index actually changing across a scroll sweep, with the starting value recorded first so a value that was already correct before scrolling cannot be mistaken for advancement.

NOTE: A "PASS" was reported once by sampling the active pillar index before and after a scroll sweep without recording the pre-scroll value; the index was already 3 before any scrolling, so the sample proved nothing. Every motion gate here must record the pre-scroll value and show a change.

NOTE: The first independent services-mobile measurement found the section exactly one viewport tall (offsetHeight 844 on an 844px screen), which collapsed the ScrollTrigger range to zero and pinned the pillar at index 3 with no advancement. Root cause was `.services-scroll-track.services-theater-track { min-height: auto }` inside the 767px media query. Fixed to a 360svh track.

NOTE: Two gate failures during this run were bugs in the harness, not the site: `__tx` parsed only `matrix()` and returned 0 for inline `translate3d()`, and the left-text scan did not exclude the visually-hidden `sr-only` heading. Both were fixed in the harness before the gates were recorded as met, and the site was not changed to satisfy them.

NOTE: G2 was twice written to REQUIRE a sector caption under each company name. That was my misreading: the user wants the roster to read as logo + name only, exactly like a client wall. The requirement is now the inverse — every cell must render one text node and no caption. The 24-cell filled matrix stays; only the caption line is gone.

NOTE: No vision model is reachable in this environment (orchestrate media --mode vision returns 401 INVALID_TOKEN on kilocode and 503 content-safety on openrouter/nvidia_nim; no GEMINI_API_KEY present). No visual art-direction audit is claimed. Captured frames in c:\credoark\.verify-v12\ are left for the user to review.
