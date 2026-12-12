import { useCallback, useRef, type CSSProperties } from 'react';
import type { ClientLogo } from '../../types/site';
import { EditorialReveal, HairlineRule, useInViewReveal } from '../motion';
import '../../styles/clients.css';

export interface ClientsSectionProps {
  id?: string;
  items: ClientLogo[];
}

function renderCustomVectorCrest(client: ClientLogo) {
  switch (client.id) {
    case 'medistudygo':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <circle cx="20" cy="20" r="12" fill="none" stroke="currentColor" strokeWidth="1.6" />
          <path d="M20 13v14M13 20h14" stroke="#D97958" strokeWidth="2" strokeLinecap="round" />
          <path
            d="M37 26V14l6 8 6-8v12"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.8"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    case 'masterplayer-prints':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <polygon
            points="32,5 50,14 50,28 32,37 14,28 14,14"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
          />
          <path
            d="M14 14l18 9 18-9M32 23v14"
            fill="none"
            stroke="#D97958"
            strokeWidth="1.6"
            strokeLinejoin="round"
          />
        </svg>
      );

    case 'phoney':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <rect x="23" y="6" width="18" height="28" rx="4" fill="none" stroke="currentColor" strokeWidth="1.6" />
          <circle cx="32" cy="28" r="1.7" fill="#D97958" />
          <path
            d="M16 14c-2.5 3.5-2.5 8.5 0 12M48 14c2.5 3.5 2.5 8.5 0 12"
            fill="none"
            stroke="currentColor"
            strokeOpacity="0.68"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
        </svg>
      );

    default:
      return null;
  }
}

/**
 * Monochrome sector glyphs for the ten sector-coverage cells. Same 64 x 40 frame,
 * stroke width and porcelain tone as the partner crests so the row reads at one weight.
 */
function renderSectorGlyph(client: ClientLogo) {
  switch (client.id) {
    /* FinTech & Treasury — ascending bars under a growth arrow */
    case 'sector-fintech-treasury':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <path d="M10 32h44" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
          <rect x="14" y="22" width="7" height="10" rx="1.5" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <rect x="26" y="17" width="7" height="15" rx="1.5" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <rect x="38" y="12" width="7" height="20" rx="1.5" fill="none" stroke="currentColor" strokeWidth="1.5" />
          <path
            d="M13 17l10-5 8 3 12-8"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeOpacity="0.72"
          />
        </svg>
      );

    /* Healthcare & Diagnostics — monitor frame with a vitals trace */
    case 'sector-healthcare-diagnostics':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <rect x="9" y="9" width="46" height="22" rx="4" fill="none" stroke="currentColor" strokeWidth="1.6" />
          <path
            d="M14 20h6l3.2-6.5 4.2 13 3.4-8.5 2.6 4h4.6"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="45.5" cy="20" r="1.6" fill="currentColor" fillOpacity="0.8" />
        </svg>
      );

    /* D2C Beauty & Wellness — droplet with a soft highlight */
    case 'sector-d2c-beauty-wellness':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <path
            d="M32 6.5c5.6 7.2 9.2 11.6 9.2 16.1a9.2 9.2 0 1 1-18.4 0c0-4.5 3.6-8.9 9.2-16.1Z"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinejoin="round"
          />
          <path
            d="M27.6 22.4a4.4 4.4 0 0 0 4.4 4.4"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.4"
            strokeLinecap="round"
            strokeOpacity="0.68"
          />
          <path d="M48 12v6M45 15h6" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeOpacity="0.6" />
        </svg>
      );

    /* PropTech & Commercial — skyline of stepped volumes */
    case 'sector-proptech-commercial':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <path d="M9 32h46" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
          <path
            d="M13 32V18h9v14M22 32V10h11v22M33 32V21h9v11M42 32V14h9v18"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
          <path
            d="M26 15h3M26 20h3M26 25h3"
            stroke="currentColor"
            strokeWidth="1.3"
            strokeLinecap="round"
            strokeOpacity="0.6"
          />
        </svg>
      );

    /* Logistics & Fulfillment — parcel volume with routing arrows */
    case 'sector-logistics-fulfillment':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <path
            d="M32 5.5 48 13.5v13L32 34.5 16 26.5v-13z"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinejoin="round"
          />
          <path
            d="M16 13.5 32 21.5l16-8M32 21.5v13"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.4"
            strokeLinejoin="round"
            strokeOpacity="0.7"
          />
          <path
            d="M53 9h4M53 15h4"
            stroke="currentColor"
            strokeWidth="1.4"
            strokeLinecap="round"
            strokeOpacity="0.6"
          />
        </svg>
      );

    /* EdTech & Cohorts — open book with a centre gutter */
    case 'sector-edtech-cohorts':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <path
            d="M32 12.5c-4.2-2.6-9.3-3.6-14.5-3.1v20c5.2-.5 10.3.5 14.5 3.1 4.2-2.6 9.3-3.6 14.5-3.1v-20c-5.2-.5-10.3.5-14.5 3.1Z"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinejoin="round"
          />
          <path d="M32 12.5v20" stroke="currentColor" strokeWidth="1.4" strokeOpacity="0.62" />
        </svg>
      );

    /* Luxury & Apparel — garment hanger */
    case 'sector-luxury-apparel':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <path
            d="M32 8.5a3.6 3.6 0 1 1 3.6 3.6c-2 0-3.6 1.3-3.6 3.4v2"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
          />
          <path
            d="M32 17.5 13.4 26.4c-2.1 1-1.6 4.1.8 4.1h35.6c2.4 0 2.9-3.1.8-4.1L32 17.5Z"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinejoin="round"
          />
        </svg>
      );

    /* B2B Industrial Mfg — toothed gear */
    case 'sector-b2b-industrial-mfg':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <circle cx="32" cy="20" r="7.6" fill="none" stroke="currentColor" strokeWidth="1.6" />
          <circle cx="32" cy="20" r="3.1" fill="none" stroke="currentColor" strokeWidth="1.4" strokeOpacity="0.7" />
          <path
            d="M42.5 20h3M39.4 27.4l2.1 2.1M32 30.5v3M24.6 27.4l-2.1 2.1M21.5 20h-3M24.6 12.6l-2.1-2.1M32 9.5v-3M39.4 12.6l2.1-2.1"
            stroke="currentColor"
            strokeWidth="1.6"
            strokeLinecap="round"
          />
        </svg>
      );

    /* Developer Tooling — terminal frame with code brackets */
    case 'sector-developer-tooling':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <rect x="8" y="7" width="48" height="26" rx="4" fill="none" stroke="currentColor" strokeWidth="1.6" />
          <path
            d="M24 15l-6.5 5 6.5 5M40 15l6.5 5-6.5 5M34.5 12.5l-5 15"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      );

    /* Wealth & Advisory — rising trend into a diamond marker */
    case 'sector-wealth-advisory':
      return (
        <svg viewBox="0 0 64 40" className="client-dozfx-svg" aria-hidden="true">
          <path d="M9 32h46" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" />
          <path
            d="M15 28l9-8 7 4.5L43 13"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <path
            d="M47 8.5 51 12l-4 3.5L43 12z"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinejoin="round"
          />
        </svg>
      );

    default:
      return null;
  }
}

/**
 * DozFX-Inspired Monochrome Partner Catalog (6 x 4 Spotlight Matrix):
 * Crisp hairline obsidian cells with a staggered scroll entrance and pointer-fine luminosity.
 * Every one of the 24 cells carries mark + name + sector caption: 14 confirmed partners and
 * 10 sector-coverage cells that name the engagement lanes Credoark staffs.
 */
export function ClientsSection({
  id = 'clients',
  items,
}: ClientsSectionProps) {
  const sectionRef = useRef<HTMLElement | null>(null);
  const gridRef = useRef<HTMLDivElement | null>(null);
  const gridRevealed = useInViewReveal({
    ref: gridRef,
    once: true,
    threshold: 0.08,
    rootMargin: '0px 0px -2% 0px',
  });

  const handlePointerMove = useCallback((e: React.PointerEvent<HTMLDivElement>) => {
    const grid = gridRef.current;
    if (!grid) return;
    const rect = grid.getBoundingClientRect();
    const x = Math.round(e.clientX - rect.left);
    const y = Math.round(e.clientY - rect.top);
    grid.style.setProperty('--spot-x', `${x}px`);
    grid.style.setProperty('--spot-y', `${y}px`);
  }, []);

  const handlePointerLeave = useCallback(() => {
    const grid = gridRef.current;
    if (!grid) return;
    grid.style.setProperty('--spot-x', '50%');
    grid.style.setProperty('--spot-y', '45%');
  }, []);

  return (
    <section
      ref={sectionRef}
      id={id}
      data-section-id="clients"
      className="clients-dozfx-section clients-averlo-showcase"
      aria-labelledby="clients-heading"
    >
      <div className="container-shell clients-dozfx-header-wrap">
        <HairlineRule
          surface="dark"
          tone="subtle"
          className="clients-section-top-rule"
        />

        <div className="clients-dozfx-head">
          <div className="clients-headline-block">
            <h2 id="clients-heading" className="section-title clients-monumental-title">
              <EditorialReveal as="span" inline delayMs={40}>
                Teams scaling with Credoark
              </EditorialReveal>
            </h2>
          </div>
        </div>

        <HairlineRule
          surface="dark"
          tone="subtle"
          delayMs={100}
          className="clients-head-rule"
        />

        <div
          ref={gridRef}
          className={`clients-spotlight-grid clients-spotlight-grid--24 is-lit ${
            gridRevealed ? 'is-revealed' : ''
          }`}
          onPointerMove={handlePointerMove}
          onPointerLeave={handlePointerLeave}
        >
          {items.map((client, index) => {
            const waveDesktop = Math.floor(index / 6) + (index % 6);
            const waveTablet = Math.min(Math.floor(index / 4), 5) + (index % 4);
            const waveMobile = Math.min(Math.floor(index / 3), 7) + (index % 3);
            const cellStyle = {
              '--cell-wave-desktop': waveDesktop,
              '--cell-wave-tablet': waveTablet,
              '--cell-wave-mobile': waveMobile,
            } as CSSProperties;

            return (
              <div key={client.id} style={cellStyle} className="client-dozfx-cell">
                <div className="client-dozfx-logo-stage">
                  {client.logoSrc ? (
                    <img
                      src={client.logoSrc}
                      alt={client.alt}
                      loading="eager"
                      decoding="async"
                      draggable={false}
                      className="client-dozfx-logo-img"
                    />
                  ) : (
                    renderCustomVectorCrest(client) ?? renderSectorGlyph(client)
                  )}
                </div>

                <div className="client-dozfx-meta">
                  <span className="client-dozfx-name">{client.name}</span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
