import { useEffect, useRef, useState } from 'react';
import gsap from 'gsap';
import { ArrowUpRight, RotateCcw } from 'lucide-react';
import { CredoarkEmblem } from '../brand/CredoarkEmblem';
import { CredoarkLockup } from '../brand/CredoarkLockup';
import { ProjectBriefDrawer } from './ProjectBriefDrawer';

const PILLARS = [
  {
    code: 'WEB',
    desc: 'Website development, redesigns and e-commerce experiences.',
  },
  {
    code: 'MARKETING',
    desc: 'Growth strategy, paid acquisition and performance marketing.',
  },
  {
    code: 'SYSTEMS',
    desc: 'CRM, automation, integrations and revenue operations.',
  },
  {
    code: 'CREATIVE',
    desc: 'Brand-led digital experiences and creative production.',
  },
  {
    code: 'EMAIL',
    desc: 'Email infrastructure, lifecycle flows and deliverability.',
  },
] as const;

export interface HeroSectionProps {
  /** True once the entrance warp initiates its handoff into the Hero. */
  revealed: boolean;
  /** Replays the full centered compass-spin & warp entrance. */
  onReplayEntrance: () => void;
}

export function HeroSection({ revealed, onReplayEntrance }: HeroSectionProps) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [bearingDeg, setBearingDeg] = useState(0);

  const stageRef = useRef<HTMLElement | null>(null);
  const contentStaggerRef = useRef<HTMLDivElement | null>(null);
  const instrumentRef = useRef<HTMLDivElement | null>(null);
  const dialCompassRef = useRef<SVGSVGElement | null>(null);
  const dialStarRef = useRef<SVGPathElement | null>(null);
  const quickRotateRef = useRef<((value: number) => gsap.core.Tween) | null>(null);

  // Smooth emergence right out of the warp aperture
  useEffect(() => {
    const stage = stageRef.current;
    const content = contentStaggerRef.current;
    const instrument = instrumentRef.current;
    if (!stage || !content || !instrument) return;

    const prefersReducedMotion =
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const ctx = gsap.context(() => {
      const items = content.querySelectorAll('[data-hero-reveal]');

      if (!revealed) {
        gsap.set(stage, { scale: 0.91, opacity: 0.12 });
        gsap.set(items, { y: 20, opacity: 0 });
        gsap.set(instrument, { scale: 0.86, opacity: 0 });
        return;
      }

      if (prefersReducedMotion) {
        gsap.set(stage, { scale: 1, opacity: 1 });
        gsap.set(items, { y: 0, opacity: 1 });
        gsap.set(instrument, { scale: 1, opacity: 1 });
        return;
      }

      const tl = gsap.timeline({ defaults: { overwrite: 'auto' } });
      tl.to(
        stage,
        {
          scale: 1,
          opacity: 1,
          duration: 0.72,
          ease: 'power3.out',
        },
        0,
      )
        .to(
          items,
          {
            y: 0,
            opacity: 1,
            duration: 0.62,
            stagger: 0.08,
            ease: 'power3.out',
          },
          0.08,
        )
        .to(
          instrument,
          {
            scale: 1,
            opacity: 1,
            duration: 0.78,
            ease: 'power3.out',
          },
          0.12,
        );
    }, stageRef);

    return () => ctx.revert();
  }, [revealed]);

  // Subtle bearing tracking on pointer move across the hero while C stays fixed
  useEffect(() => {
    const compass = dialCompassRef.current;
    const stage = stageRef.current;
    if (!compass || !stage) return;

    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    if (prefersReducedMotion || !finePointer) return;

    quickRotateRef.current = gsap.quickTo(compass, 'rotation', {
      duration: 0.55,
      ease: 'power3.out',
    });

    const handlePointerMove = (event: PointerEvent) => {
      const box = instrumentRef.current?.getBoundingClientRect();
      if (!box) return;
      const cx = box.left + box.width * 0.5;
      const cy = box.top + box.height * 0.5;
      const angle = (Math.atan2(event.clientY - cy, event.clientX - cx) * 180) / Math.PI + 90;
      const normalized = ((Math.round(angle) % 360) + 360) % 360;
      setBearingDeg(normalized);
      quickRotateRef.current?.(angle);
    };

    stage.addEventListener('pointermove', handlePointerMove);
    return () => {
      stage.removeEventListener('pointermove', handlePointerMove);
    };
  }, []);

  const handleInstrumentSpin = () => {
    const compass = dialCompassRef.current;
    const star = dialStarRef.current;
    if (!compass) return;

    const currentRot = Number(gsap.getProperty(compass, 'rotation')) || 0;
    const targetRot = currentRot + 360;
    gsap.to(compass, {
      rotation: targetRot,
      duration: 1.05,
      ease: 'power3.inOut',
      overwrite: 'auto',
    });
    if (star) {
      gsap.fromTo(
        star,
        { scale: 1 },
        { scale: 1.18, duration: 0.25, yoyo: true, repeat: 1, ease: 'power2.out' },
      );
    }
  };

  return (
    <>
      <section ref={stageRef} id="hero" className="hero-stage" aria-label="Credoark Hero">
        <header className="hero-inner site-header">
          <a href="#hero" aria-label="Credoark home">
            <CredoarkLockup tone="on-dark" />
          </a>

          <div className="header-actions">
            <button
              type="button"
              className="btn btn--subtle-light"
              onClick={onReplayEntrance}
              aria-label="Replay entrance animation"
            >
              <RotateCcw size={14} strokeWidth={2.2} aria-hidden="true" />
              <span>Replay intro</span>
            </button>

            <button
              type="button"
              className="btn btn--ember"
              onClick={() => setDrawerOpen(true)}
            >
              <span>Start a project</span>
              <ArrowUpRight size={16} strokeWidth={2.3} aria-hidden="true" />
            </button>
          </div>
        </header>

        <main id="main-content" className="hero-inner hero-grid">
          <div ref={contentStaggerRef}>
            <div data-hero-reveal className="hero-eyebrow">
              <span
                aria-hidden="true"
                style={{
                  width: '6px',
                  height: '6px',
                  borderRadius: '50%',
                  backgroundColor: 'var(--color-ember)',
                }}
              />
              <span>Technology-Led Digital Agency</span>
            </div>

            <h1 data-hero-reveal className="hero-headline">
              Digital foundations{' '}
              <span className="hero-headline-editorial">built to move forward.</span>
            </h1>

            <p data-hero-reveal className="hero-subcopy">
              Credoark unites web development, growth marketing, revenue systems and creative
              execution into one measured digital partner — designed for businesses built to last.
            </p>

            <div data-hero-reveal className="hero-cta-row">
              <button
                type="button"
                className="btn btn--ember"
                onClick={() => setDrawerOpen(true)}
              >
                <span>Start a project</span>
                <ArrowUpRight size={16} strokeWidth={2.3} aria-hidden="true" />
              </button>

              <button
                type="button"
                className="btn btn--ghost-light"
                onClick={onReplayEntrance}
              >
                <RotateCcw size={15} strokeWidth={2.1} aria-hidden="true" />
                <span>Replay entrance</span>
              </button>
            </div>
          </div>

          <div
            ref={instrumentRef}
            className="hero-instrument"
            role="button"
            tabIndex={0}
            aria-label="Interactive Credoark compass — activate to calibrate spin"
            onClick={handleInstrumentSpin}
            onKeyDown={(event) => {
              if (event.key === 'Enter' || event.key === ' ') {
                event.preventDefault();
                handleInstrumentSpin();
              }
            }}
            style={{ cursor: 'pointer' }}
          >
            <div className="hero-instrument-ring" aria-hidden="true" />
            <CredoarkEmblem
              compassRef={dialCompassRef}
              starRef={dialStarRef}
              inkColor="var(--color-porcelain)"
              starColor="var(--color-ember)"
              style={{ width: '76%', height: '76%' }}
            />
            <div className="hero-instrument-badge" aria-hidden="true">
              <span style={{ color: 'var(--color-ember)' }}>✦</span>
              <span>Bearing {String(bearingDeg).padStart(3, '0')}°</span>
            </div>
          </div>
        </main>

        <footer className="hero-inner pillars-strip" aria-label="Core service pillars">
          {PILLARS.map((pillar) => (
            <div key={pillar.code} className="pillar-item">
              <div className="pillar-code">
                <span
                  aria-hidden="true"
                  style={{
                    width: '5px',
                    height: '5px',
                    borderRadius: '50%',
                    backgroundColor: 'var(--color-ember)',
                  }}
                />
                <span>{pillar.code}</span>
              </div>
              <p className="pillar-desc" style={{ margin: 0 }}>
                {pillar.desc}
              </p>
            </div>
          ))}
        </footer>
      </section>

      <ProjectBriefDrawer open={drawerOpen} onClose={() => setDrawerOpen(false)} />
    </>
  );
}
