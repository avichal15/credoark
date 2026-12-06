import { useEffect, useRef } from 'react';

export interface WarpProgressRef {
  /** Normalized 0..1 intensity of radial warp streaks. */
  intensity: number;
  /** Normalized 0..1 overall warp timeline progress. */
  progress: number;
  /** Normalized 0..1 transition from light porcelain field to deep mineral field. */
  darkMix: number;
}

interface WarpStreak {
  angle: number;
  baseRadius: number;
  speed: number;
  lengthFactor: number;
  width: number;
  tone: 'primary' | 'pistachio' | 'ember';
  phase: number;
}

function createStreaks(count: number): WarpStreak[] {
  const streaks: WarpStreak[] = [];
  for (let i = 0; i < count; i += 1) {
    const angle = (i / count) * Math.PI * 2 + (i % 3) * 0.045;
    const tone: WarpStreak['tone'] =
      i % 9 === 0 ? 'ember' : i % 3 === 0 ? 'pistachio' : 'primary';
    streaks.push({
      angle,
      baseRadius: 0.06 + ((i * 37) % 100) / 170,
      speed: 0.8 + ((i * 19) % 10) * 0.14,
      lengthFactor: 0.14 + ((i * 23) % 11) * 0.032,
      width: tone === 'ember' ? 1.85 : i % 4 === 0 ? 1.5 : 0.9,
      tone,
      phase: ((i * 13) % 100) / 100,
    });
  }
  return streaks;
}

const STREAKS = createStreaks(84);

export interface WarpFieldCanvasProps {
  active: boolean;
  warpStateRef: React.MutableRefObject<WarpProgressRef>;
}

/**
 * High-DPI 2D canvas overlay rendering radial speed vectors and expanding orbital shockwaves
 * synchronized with the GSAP logo zoom-and-warp transition. Runs only while `active` is true.
 */
export function WarpFieldCanvas({ active, warpStateRef }: WarpFieldCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas || !active) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let rafId = 0;
    let width = 0;
    let height = 0;
    let maxRadius = 0;

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth;
      height = window.innerHeight;
      maxRadius = Math.hypot(width, height) * 0.62;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    resize();
    window.addEventListener('resize', resize);

    const draw = () => {
      const { intensity, progress, darkMix } = warpStateRef.current;
      ctx.clearRect(0, 0, width, height);

      if (intensity > 0.005) {
        const cx = width * 0.5;
        const cy = height * 0.5;

        // Concentric depth rings accelerating outward from center
        for (let rIdx = 0; rIdx < 3; rIdx += 1) {
          const ringProgress = (progress * 1.45 + rIdx * 0.24) % 1;
          const radius = 36 + ringProgress * ringProgress * maxRadius * 1.15;
          const ringAlpha = Math.sin(ringProgress * Math.PI) * intensity * 0.28;
          if (ringAlpha > 0.005) {
            ctx.beginPath();
            ctx.arc(cx, cy, radius, 0, Math.PI * 2);
            ctx.lineWidth = 1.25;
            ctx.strokeStyle =
              darkMix > 0.45
                ? `rgba(197, 213, 181, ${ringAlpha})`
                : `rgba(20, 44, 43, ${ringAlpha})`;
            ctx.stroke();
          }
        }

        // Radial warp streaks
        for (let i = 0; i < STREAKS.length; i += 1) {
          const s = STREAKS[i];
          const travel = (s.phase + progress * s.speed * 1.75) % 1;
          // Exponential radial acceleration from center
          const eased = travel * travel;
          const innerR = (s.baseRadius * 0.28 + eased * 0.95) * maxRadius;
          const streakLen = (s.lengthFactor * (0.35 + intensity * 1.65)) * maxRadius * (0.3 + travel);
          const outerR = innerR + streakLen;

          const cosA = Math.cos(s.angle);
          const sinA = Math.sin(s.angle);

          const x1 = cx + cosA * innerR;
          const y1 = cy + sinA * innerR;
          const x2 = cx + cosA * outerR;
          const y2 = cy + sinA * outerR;

          const alpha = Math.sin(Math.min(travel, 0.98) * Math.PI) * intensity;
          if (alpha <= 0.01) continue;

          ctx.beginPath();
          ctx.moveTo(x1, y1);
          ctx.lineTo(x2, y2);
          ctx.lineWidth = s.width * (0.7 + intensity * 0.7);
          ctx.lineCap = 'round';

          if (s.tone === 'ember') {
            ctx.strokeStyle = `rgba(217, 121, 88, ${(alpha * 0.72).toFixed(3)})`;
          } else if (s.tone === 'pistachio') {
            ctx.strokeStyle =
              darkMix > 0.4
                ? `rgba(197, 213, 181, ${(alpha * 0.55).toFixed(3)})`
                : `rgba(20, 44, 43, ${(alpha * 0.25).toFixed(3)})`;
          } else {
            ctx.strokeStyle =
              darkMix > 0.4
                ? `rgba(241, 237, 228, ${(alpha * 0.48).toFixed(3)})`
                : `rgba(20, 44, 43, ${(alpha * 0.36).toFixed(3)})`;
          }
          ctx.stroke();
        }
      }

      rafId = window.requestAnimationFrame(draw);
    };

    rafId = window.requestAnimationFrame(draw);

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener('resize', resize);
    };
  }, [active, warpStateRef]);

  if (!active) return null;

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 103,
        pointerEvents: 'none',
      }}
    />
  );
}
