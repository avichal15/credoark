import { useEffect, useRef, useState } from 'react';
import gsap from 'gsap';
import { ArrowRight } from 'lucide-react';
import { CredoarkEmblem } from '../brand/CredoarkEmblem';
import { WarpFieldCanvas, type WarpProgressRef } from './WarpFieldCanvas';

export interface MotionEntranceProps {
  /** Monotonic run counter; incrementing replays the full motion entrance cleanly. */
  runId: number;
  /** Fires once the Deep Mineral portal has filled the viewport and the Hero is ready to emerge. */
  onHeroRevealStart: () => void;
  /** Fires once the entrance overlay has fully exited and unmounted. */
  onComplete: () => void;
}

export function MotionEntrance({
  runId,
  onHeroRevealStart,
  onComplete,
}: MotionEntranceProps) {
  const [visible, setVisible] = useState(true);
  const [canvasActive, setCanvasActive] = useState(true);

  const overlayRef = useRef<HTMLDivElement | null>(null);
  const reticleRef = useRef<HTMLDivElement | null>(null);
  const emblemStageRef = useRef<HTMLDivElement | null>(null);
  const compassRef = useRef<SVGSVGElement | null>(null);
  const coreRef = useRef<SVGSVGElement | null>(null);
  const starRef = useRef<SVGPathElement | null>(null);
  const irisRef = useRef<HTMLDivElement | null>(null);
  const skipBtnRef = useRef<HTMLButtonElement | null>(null);

  const timelineRef = useRef<gsap.core.Timeline | null>(null);
  const warpStateRef = useRef<WarpProgressRef>({
    intensity: 0,
    progress: 0,
    darkMix: 0,
  });

  const revealTriggeredRef = useRef(false);
  const onRevealRef = useRef(onHeroRevealStart);
  const onCompleteRef = useRef(onComplete);
  onRevealRef.current = onHeroRevealStart;
  onCompleteRef.current = onComplete;

  const triggerHeroRevealOnce = () => {
    if (!revealTriggeredRef.current) {
      revealTriggeredRef.current = true;
      onRevealRef.current();
    }
  };

  useEffect(() => {
    setVisible(true);
    setCanvasActive(true);
    revealTriggeredRef.current = false;
    warpStateRef.current = { intensity: 0, progress: 0, darkMix: 0 };

    const prefersReducedMotion =
      runId === 0 &&
      typeof window !== 'undefined' &&
      window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    const ctx = gsap.context(() => {
      const overlay = overlayRef.current;
      const reticle = reticleRef.current;
      const stage = emblemStageRef.current;
      const compass = compassRef.current;
      const core = coreRef.current;
      const star = starRef.current;
      const iris = irisRef.current;
      const skipBtn = skipBtnRef.current;

      if (!overlay || !stage || !compass || !core || !star || !iris) return;

      gsap.set(overlay, { opacity: 1, visibility: 'visible' });
      // Base 3x vector box sits at 1/3 scale so rest size is 1x and zoom-warp remains razor-sharp
      gsap.set(stage, { scale: 0.305, opacity: 0, rotation: 0 });
      gsap.set(compass, { rotation: 0, transformOrigin: '50% 50%' });
      gsap.set(core, { rotation: 0, transformOrigin: '50% 50%' });
      gsap.set(star, { scale: 0.84, opacity: 0.88 });
      gsap.set(iris, { scale: 0, opacity: 0 });
      if (skipBtn) gsap.set(skipBtn, { opacity: 1 });
      if (reticle) {
        gsap.set(reticle, { rotation: 0, scale: 0.94, opacity: 0 });
      }

      if (prefersReducedMotion) {
        setCanvasActive(false);
        const reducedTl = gsap.timeline({
          onComplete: () => {
            setVisible(false);
            onCompleteRef.current();
          },
        });
        reducedTl
          .to(stage, { scale: 0.333, opacity: 1, duration: 0.25, ease: 'power2.out' })
          .add(() => triggerHeroRevealOnce(), 0.35)
          .to(overlay, { opacity: 0, duration: 0.32, ease: 'power2.inOut' }, 0.35);
        timelineRef.current = reducedTl;
        return;
      }

      const baseIrisDiameter = Math.min(
        Math.max(190, Math.min(window.innerWidth, window.innerHeight) * 0.34),
        310,
      );
      const viewportDiagonal = Math.hypot(window.innerWidth, window.innerHeight);
      const irisTargetScale = (viewportDiagonal / baseIrisDiameter) * 1.45;

      const tl = gsap.timeline({
        defaults: { overwrite: 'auto' },
        onComplete: () => {
          setCanvasActive(false);
          setVisible(false);
          onCompleteRef.current();
        },
      });

      // Stage 1: Centered logo entrance settle (0.00s -> 0.42s)
      tl.to(
        stage,
        {
          scale: 0.3333,
          opacity: 1,
          duration: 0.42,
          ease: 'power3.out',
        },
        0,
      );

      if (reticle) {
        tl.to(
          reticle,
          {
            scale: 1,
            opacity: 1,
            duration: 0.52,
            ease: 'power2.out',
          },
          0.05,
        );
      }

      tl.to(
        star,
        {
          scale: 1.12,
          opacity: 1,
          duration: 0.26,
          ease: 'power2.out',
        },
        0.18,
      ).to(
        star,
        {
          scale: 1,
          duration: 0.24,
          ease: 'power2.inOut',
        },
        0.44,
      );

      // Stage 2: Compass rose spins 360° smoothly while the inner C + star stay stationary (0.38s -> 1.96s)
      tl.to(
        compass,
        {
          rotation: 360,
          duration: 1.56,
          ease: 'power3.inOut',
        },
        0.38,
      );

      if (reticle) {
        tl.to(
          reticle,
          {
            rotation: -54,
            duration: 1.56,
            ease: 'power3.inOut',
          },
          0.38,
        );
      }

      // Stage 3: Pre-warp pull-back & exponential zoom-through warp into Deep Mineral Hero (1.96s -> 3.05s)
      if (skipBtn) {
        tl.to(
          skipBtn,
          {
            opacity: 0,
            duration: 0.18,
            ease: 'power2.out',
            onComplete: () => {
              if (skipBtn) skipBtn.style.pointerEvents = 'none';
            },
          },
          1.96,
        );
      }

      tl.to(
        stage,
        {
          scale: 0.312,
          duration: 0.14,
          ease: 'power2.out',
        },
        1.96,
      )
        .to(
          star,
          {
            scale: 1.16,
            duration: 0.14,
            ease: 'power2.out',
          },
          1.96,
        )
        // Logo zooms smoothly toward viewer and dissolves right before entering the portal core
        .to(
          stage,
          {
            scale: 3.7,
            duration: 0.56,
            ease: 'power4.in',
          },
          2.1,
        )
        .to(
          stage,
          {
            opacity: 0,
            duration: 0.2,
            ease: 'power2.in',
          },
          2.44,
        )
        // Drive radial canvas warp lines & depth rings
        .to(
          warpStateRef.current,
          {
            intensity: 1,
            duration: 0.34,
            ease: 'power2.in',
          },
          2.08,
        )
        .to(
          warpStateRef.current,
          {
            progress: 1,
            duration: 0.88,
            ease: 'power2.inOut',
          },
          2.08,
        )
        .to(
          warpStateRef.current,
          {
            darkMix: 1,
            duration: 0.24,
            ease: 'power2.inOut',
          },
          2.32,
        )
        .to(
          warpStateRef.current,
          {
            intensity: 0,
            duration: 0.32,
            ease: 'power2.out',
          },
          2.68,
        )
        // Solid Deep Mineral iris expands across the entire screen before Hero begins revealing
        .to(
          iris,
          {
            opacity: 1,
            duration: 0.12,
            ease: 'power1.out',
          },
          2.22,
        )
        .to(
          iris,
          {
            scale: irisTargetScale,
            duration: 0.44,
            ease: 'power3.inOut',
          },
          2.24,
        );

      if (reticle) {
        tl.to(
          reticle,
          {
            scale: 3.2,
            opacity: 0,
            duration: 0.44,
            ease: 'power3.in',
          },
          2.1,
        );
      }

      // Only reveal Hero once logo zoom has cleanly dissolved and Deep Mineral portal fills viewport
      tl.add(() => triggerHeroRevealOnce(), 2.62);

      // Dissolve entrance overlay smoothly to reveal Hero emerging out of the warp
      tl.to(
        overlay,
        {
          opacity: 0,
          duration: 0.38,
          ease: 'power2.out',
        },
        2.66,
      );

      timelineRef.current = tl;
    }, overlayRef);

    return () => {
      ctx.revert();
    };
  }, [runId]);

  const handleSkip = () => {
    const tl = timelineRef.current;
    if (tl) {
      tl.kill();
    }
    triggerHeroRevealOnce();
    const overlay = overlayRef.current;
    if (overlay) {
      gsap.to(overlay, {
        opacity: 0,
        duration: 0.24,
        ease: 'power2.out',
        onComplete: () => {
          setCanvasActive(false);
          setVisible(false);
          onCompleteRef.current();
        },
      });
    } else {
      setCanvasActive(false);
      setVisible(false);
      onCompleteRef.current();
    }
  };

  if (!visible) return null;

  return (
    <>
      <div
        ref={overlayRef}
        className="entrance-overlay"
        role="region"
        aria-label="Credoark brand entrance animation"
      >
        <div className="entrance-grid-backdrop" aria-hidden="true" />
        <div ref={reticleRef} className="entrance-reticle" aria-hidden="true" />
        <div ref={irisRef} className="entrance-warp-iris" aria-hidden="true" />

        <div ref={emblemStageRef} className="entrance-emblem-stage">
          <CredoarkEmblem
            compassRef={compassRef}
            coreRef={coreRef}
            starRef={starRef}
            inkColor="var(--color-mineral)"
            starColor="var(--color-ember)"
            ariaLabel="Credoark compass logo"
            style={{ width: '100%', height: '100%' }}
          />
        </div>

        <button
          ref={skipBtnRef}
          type="button"
          className="entrance-skip-btn"
          onClick={handleSkip}
          aria-label="Skip entrance animation"
        >
          <span>Skip intro</span>
          <ArrowRight size={14} strokeWidth={2.2} aria-hidden="true" />
        </button>
      </div>

      <WarpFieldCanvas active={canvasActive} warpStateRef={warpStateRef} />
    </>
  );
}
