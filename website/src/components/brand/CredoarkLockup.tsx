import { CredoarkEmblem } from './CredoarkEmblem';

export interface CredoarkLockupProps {
  tone?: 'on-dark' | 'on-light';
  compact?: boolean;
}

export function CredoarkLockup({ tone = 'on-dark', compact = false }: CredoarkLockupProps) {
  const ink = tone === 'on-dark' ? 'var(--color-porcelain)' : 'var(--color-mineral)';
  const dividerColor =
    tone === 'on-dark' ? 'rgba(241, 237, 228, 0.28)' : 'rgba(20, 44, 43, 0.28)';

  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: compact ? '0.85rem' : '1.15rem',
        color: ink,
      }}
    >
      <CredoarkEmblem
        inkColor={ink}
        starColor="var(--color-ember)"
        style={{
          width: compact ? '44px' : '54px',
          height: compact ? '44px' : '54px',
          flexShrink: 0,
        }}
        ariaLabel="Credoark compass mark"
      />

      <span
        aria-hidden="true"
        style={{
          width: '1px',
          height: compact ? '30px' : '38px',
          backgroundColor: dividerColor,
          flexShrink: 0,
        }}
      />

      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.2rem' }}>
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'flex-start',
            gap: '0.2rem',
            lineHeight: 0.95,
          }}
        >
          <span
            style={{
              fontFamily: 'var(--font-ui)',
              fontWeight: 800,
              fontSize: compact ? '1.15rem' : '1.42rem',
              letterSpacing: '0.07em',
              color: ink,
            }}
          >
            CREDOARK
          </span>
          <span
            style={{
              fontFamily: 'var(--font-ui)',
              fontSize: '0.62rem',
              fontWeight: 700,
              lineHeight: 1,
              marginTop: '0.06rem',
              color: ink,
              opacity: 0.85,
            }}
          >
            ®
          </span>
        </div>

        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: '0.45rem',
            fontFamily: 'var(--font-ui)',
            fontSize: compact ? '0.54rem' : '0.6rem',
            fontWeight: 600,
            letterSpacing: '0.18em',
            color: ink,
            opacity: 0.9,
            whiteSpace: 'nowrap',
          }}
        >
          <span>GROWTH</span>
          <span style={{ color: 'var(--color-ember)', fontWeight: 800 }}>×</span>
          <span>TECHNOLOGY</span>
          <span style={{ color: 'var(--color-ember)', fontWeight: 800 }}>×</span>
          <span>AUTOMATION</span>
        </div>
      </div>
    </div>
  );
}
