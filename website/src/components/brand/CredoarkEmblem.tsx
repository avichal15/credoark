import type { CSSProperties, Ref } from 'react';

export interface CredoarkEmblemProps {
  /** Primary stroke/fill color for the compass and C. Defaults to Deep Mineral (#142C2B). */
  inkColor?: string;
  /** Accent fill for the 4-point North Star. Defaults to Ember (#D97958). */
  starColor?: string;
  /** Optional class name on the outer emblem wrapper. */
  className?: string;
  /** Optional inline styles on the outer emblem wrapper. */
  style?: CSSProperties;
  /** Ref attached strictly to the outer compass ring + needles SVG for exact concentric rotation. */
  compassRef?: Ref<SVGSVGElement>;
  /** Ref attached to the stationary inner C + Ember star SVG. */
  coreRef?: Ref<SVGSVGElement>;
  /** Ref attached to the 4-point Ember star for glint/pulse choreography. */
  starRef?: Ref<SVGPathElement>;
  /** Accessible label; pass undefined when decorative. */
  ariaLabel?: string;
}

const DEG_TO_RAD = Math.PI / 180;

/** Converts compass bearing (0 deg = North/top, clockwise) to SVG Cartesian coordinates. */
function polar(angleDeg: number, radius: number): [number, number] {
  const rad = (angleDeg - 90) * DEG_TO_RAD;
  return [
    Number((radius * Math.cos(rad)).toFixed(2)),
    Number((radius * Math.sin(rad)).toFixed(2)),
  ];
}

function pt(angleDeg: number, radius: number): string {
  const [x, y] = polar(angleDeg, radius);
  return `${x} ${y}`;
}

/** Builds a clean annular arc band between innerRadius and outerRadius from startDeg to endDeg (clockwise). */
function ringArc(
  startDeg: number,
  endDeg: number,
  innerRadius: number,
  outerRadius: number,
): string {
  const largeArc = endDeg - startDeg > 180 ? 1 : 0;
  return [
    `M ${pt(startDeg, outerRadius)}`,
    `A ${outerRadius} ${outerRadius} 0 ${largeArc} 1 ${pt(endDeg, outerRadius)}`,
    `L ${pt(endDeg, innerRadius)}`,
    `A ${innerRadius} ${innerRadius} 0 ${largeArc} 0 ${pt(startDeg, innerRadius)}`,
    'Z',
  ].join(' ');
}

/**
 * Builds a faceted hollow cardinal compass point with a transparent spine cutout
 * opening cleanly to the inner ring radius (matching the official Credoark emblem).
 */
function cardinalChevronNeedle(
  centerDeg: number,
  tipRadius: number,
  innerApexRadius: number,
  outerSpreadDeg: number,
  innerCutSpreadDeg: number,
): string {
  const rIn = 162;
  const rOut = 180;
  return [
    `M ${pt(centerDeg - outerSpreadDeg, rIn)}`,
    `L ${pt(centerDeg - outerSpreadDeg * 0.94, rOut)}`,
    `L ${pt(centerDeg, tipRadius)}`,
    `L ${pt(centerDeg + outerSpreadDeg * 0.94, rOut)}`,
    `L ${pt(centerDeg + outerSpreadDeg, rIn)}`,
    `A ${rIn} ${rIn} 0 0 0 ${pt(centerDeg + innerCutSpreadDeg, rIn)}`,
    `L ${pt(centerDeg, innerApexRadius)}`,
    `L ${pt(centerDeg - innerCutSpreadDeg, rIn)}`,
    `A ${rIn} ${rIn} 0 0 0 ${pt(centerDeg - outerSpreadDeg, rIn)}`,
    'Z',
  ].join(' ');
}

/** Solid diagonal compass dagger (used for SW and NW needles). */
function solidDiagonalNeedle(centerDeg: number, tipRadius: number, halfSpreadDeg: number): string {
  const rBase = 177;
  return [
    `M ${pt(centerDeg - halfSpreadDeg, rBase)}`,
    `L ${pt(centerDeg, tipRadius)}`,
    `L ${pt(centerDeg + halfSpreadDeg, rBase)}`,
    `A ${rBase} ${rBase} 0 0 0 ${pt(centerDeg - halfSpreadDeg, rBase)}`,
    'Z',
  ].join(' ');
}

/**
 * Slotted diagonal compass needle (NE features the signature split channel through the ring;
 * SE features a slender hollow inner facet matching the source artwork).
 */
function facetedDiagonalNeedle(
  centerDeg: number,
  tipRadius: number,
  openRingChannel: boolean,
): string {
  const rIn = openRingChannel ? 162 : 173;
  const rOut = 179;
  const innerApex = openRingChannel ? 230 : 226;
  const outerSpread = 5.4;
  const cutSpread = openRingChannel ? 1.85 : 2.1;

  return [
    `M ${pt(centerDeg - outerSpread, rIn)}`,
    `L ${pt(centerDeg - outerSpread * 0.88, rOut)}`,
    `L ${pt(centerDeg, tipRadius)}`,
    `L ${pt(centerDeg + outerSpread * 0.88, rOut)}`,
    `L ${pt(centerDeg + outerSpread, rIn)}`,
    `L ${pt(centerDeg + cutSpread, rIn)}`,
    `L ${pt(centerDeg, innerApex)}`,
    `L ${pt(centerDeg - cutSpread, rIn)}`,
    'Z',
  ].join(' ');
}

const RING_SEGMENTS = [
  ringArc(4.4, 43.3, 162, 182),
  ringArc(46.7, 85.8, 162, 182),
  ringArc(94.2, 175.6, 162, 182),
  ringArc(184.4, 265.8, 162, 182),
  ringArc(274.2, 355.6, 162, 182),
].join(' ');

const CARDINAL_NEEDLES = [
  cardinalChevronNeedle(0, 300, 276, 11.4, 4.5),
  cardinalChevronNeedle(90, 273, 251, 10.2, 4.1),
  cardinalChevronNeedle(180, 297, 274, 11.4, 4.5),
  cardinalChevronNeedle(270, 273, 251, 10.2, 4.1),
].join(' ');

const DIAGONAL_NEEDLES = [
  facetedDiagonalNeedle(45, 245, true),
  facetedDiagonalNeedle(135, 247, false),
  solidDiagonalNeedle(225, 245, 5.2),
  solidDiagonalNeedle(315, 244, 5.2),
].join(' ');

// Bold centered 'C': outer radius 140, inner radius 102, opening from 37 deg to 120 deg CW
const C_OUT_TOP = pt(37, 140);
const C_OUT_BOT = pt(120, 140);
const C_IN_BOT = pt(120, 102);
const C_IN_TOP = pt(37, 102);

const STATIONARY_C_PATH = [
  `M ${C_OUT_TOP}`,
  `A 140 140 0 1 0 ${C_OUT_BOT}`,
  `L ${C_IN_BOT}`,
  `A 102 102 0 1 1 ${C_IN_TOP}`,
  'Z',
].join(' ');

// Concave 4-point North Star nestled in the upper mouth of the C at (96, -60)
const STAR_CX = 96;
const STAR_CY = -60;
const STAR_RX = 32;
const STAR_RY = 34;
const STAR_CURVE_X = 4.8;
const STAR_CURVE_Y = 5.2;

const NORTH_STAR_PATH = [
  `M ${STAR_CX} ${STAR_CY - STAR_RY}`,
  `Q ${STAR_CX + STAR_CURVE_X} ${STAR_CY - STAR_CURVE_Y} ${STAR_CX + STAR_RX} ${STAR_CY}`,
  `Q ${STAR_CX + STAR_CURVE_X} ${STAR_CY + STAR_CURVE_Y} ${STAR_CX} ${STAR_CY + STAR_RY}`,
  `Q ${STAR_CX - STAR_CURVE_X} ${STAR_CY + STAR_CURVE_Y} ${STAR_CX - STAR_RX} ${STAR_CY}`,
  `Q ${STAR_CX - STAR_CURVE_X} ${STAR_CY - STAR_CURVE_Y} ${STAR_CX} ${STAR_CY - STAR_RY}`,
  'Z',
].join(' ');

const LAYER_STYLE: CSSProperties = {
  position: 'absolute',
  inset: 0,
  width: '100%',
  height: '100%',
  transformOrigin: '50% 50%',
  overflow: 'visible',
};

/**
 * Dual-layer concentric SVG emblem: the compass rose and stationary C share an identical
 * symmetric [-320, 320] viewBox so rotating `compassRef` around 50% 50% keeps its center
 * locked strictly to (0, 0) with zero translational drift.
 */
export function CredoarkEmblem({
  inkColor = 'var(--color-mineral)',
  starColor = 'var(--color-ember)',
  className,
  style,
  compassRef,
  coreRef,
  starRef,
  ariaLabel,
}: CredoarkEmblemProps) {
  return (
    <div
      className={className}
      role={ariaLabel ? 'img' : undefined}
      aria-label={ariaLabel}
      aria-hidden={ariaLabel ? undefined : true}
      style={{
        position: 'relative',
        aspectRatio: '1 / 1',
        ...style,
      }}
    >
      {/* Layer 1: Independently rotating compass ring + 8 needles */}
      <svg
        ref={compassRef}
        data-part="compass-rose"
        viewBox="-320 -320 640 640"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        style={{
          ...LAYER_STYLE,
          willChange: 'transform',
        }}
      >
        <path d={RING_SEGMENTS} fill={inkColor} />
        <path d={CARDINAL_NEEDLES} fill={inkColor} />
        <path d={DIAGONAL_NEEDLES} fill={inkColor} />
      </svg>

      {/* Layer 2: Stationary C letterform + Ember North Star */}
      <svg
        ref={coreRef}
        data-part="stationary-core"
        viewBox="-320 -320 640 640"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        aria-hidden="true"
        style={LAYER_STYLE}
      >
        <path d={STATIONARY_C_PATH} fill={inkColor} />
        <path
          ref={starRef}
          d={NORTH_STAR_PATH}
          fill={starColor}
          style={{ transformOrigin: `${STAR_CX}px ${STAR_CY}px` }}
        />
      </svg>
    </div>
  );
}
