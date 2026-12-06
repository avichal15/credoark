import { useEffect, useState, type FormEvent } from 'react';
import { CheckCircle2, X } from 'lucide-react';

const SERVICE_PILLARS = ['WEB', 'MARKETING', 'SYSTEMS', 'CREATIVE', 'EMAIL'] as const;

export interface ProjectBriefDrawerProps {
  open: boolean;
  onClose: () => void;
}

export function ProjectBriefDrawer({ open, onClose }: ProjectBriefDrawerProps) {
  const [selectedPillars, setSelectedPillars] = useState<string[]>(['WEB']);
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [summary, setSummary] = useState('');
  const [error, setError] = useState('');
  const [submitted, setSubmitted] = useState(false);

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const togglePillar = (pillar: string) => {
    setSelectedPillars((prev) =>
      prev.includes(pillar)
        ? prev.length > 1
          ? prev.filter((item) => item !== pillar)
          : prev
        : [...prev, pillar],
    );
  };

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (!name.trim() || !email.trim() || !email.includes('@')) {
      setError('Please enter your name and a valid work email.');
      return;
    }
    setError('');
    setSubmitted(true);
  };

  const handleReset = () => {
    setSubmitted(false);
    setName('');
    setEmail('');
    setSummary('');
    setSelectedPillars(['WEB']);
  };

  return (
    <div
      className="drawer-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="brief-drawer-title"
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="drawer-panel">
        <div>
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              paddingBottom: '1rem',
              borderBottom: '1px solid var(--mineral-border-subtle)',
            }}
          >
            <span
              style={{
                fontFamily: 'var(--font-ui)',
                fontSize: '0.72rem',
                fontWeight: 700,
                letterSpacing: '0.14em',
                textTransform: 'uppercase',
              }}
            >
              Project Inquiry
            </span>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close project inquiry drawer"
              style={{
                display: 'inline-flex',
                alignItems: 'center',
                justifyContent: 'center',
                width: '36px',
                height: '36px',
                borderRadius: '9999px',
                border: '1px solid var(--mineral-border-strong)',
                background: 'transparent',
                cursor: 'pointer',
              }}
            >
              <X size={16} aria-hidden="true" />
            </button>
          </div>

          {submitted ? (
            <div style={{ paddingTop: '2.5rem' }}>
              <CheckCircle2
                size={32}
                style={{ color: 'var(--color-ember)', marginBottom: '1rem' }}
                aria-hidden="true"
              />
              <h2 id="brief-drawer-title" className="drawer-title">
                Brief captured for {name.trim()}.
              </h2>
              <p
                style={{
                  fontFamily: 'var(--font-body)',
                  fontSize: '0.96rem',
                  lineHeight: 1.65,
                  color: 'var(--mineral-muted)',
                  marginBottom: '1.5rem',
                }}
              >
                Scope focus: <strong>{selectedPillars.join(' · ')}</strong>. Backend submission
                wiring will connect in the contact phase; in the meantime you can email this brief
                directly or revise it below.
              </p>
              <div style={{ display: 'flex', gap: '0.75rem', flexWrap: 'wrap' }}>
                <a
                  className="btn btn--ember"
                  href={`mailto:hello@credoark.com?subject=${encodeURIComponent(
                    `Credoark Project Brief — ${selectedPillars.join(', ')}`,
                  )}&body=${encodeURIComponent(
                    `Name: ${name}\nEmail: ${email}\nPillars: ${selectedPillars.join(', ')}\n\n${summary}`,
                  )}`}
                >
                  Open in mail client
                </a>
                <button
                  type="button"
                  onClick={handleReset}
                  className="btn"
                  style={{
                    borderColor: 'var(--mineral-border-strong)',
                    color: 'var(--color-mineral)',
                  }}
                >
                  Send another note
                </button>
              </div>
            </div>
          ) : (
            <form onSubmit={handleSubmit} noValidate style={{ paddingTop: '1.5rem' }}>
              <h2 id="brief-drawer-title" className="drawer-title">
                Tell us what you are building.
              </h2>
              <p
                style={{
                  fontFamily: 'var(--font-body)',
                  fontSize: '0.92rem',
                  lineHeight: 1.6,
                  color: 'var(--mineral-muted)',
                  marginBottom: '1.5rem',
                }}
              >
                Select the disciplines involved and share your timeline or core goal.
              </p>

              <div className="field-group">
                <span className="field-label">Disciplines</span>
                <div className="pillar-chips" role="group" aria-label="Select service pillars">
                  {SERVICE_PILLARS.map((pillar) => {
                    const active = selectedPillars.includes(pillar);
                    return (
                      <button
                        key={pillar}
                        type="button"
                        className="pillar-chip"
                        aria-pressed={active}
                        onClick={() => togglePillar(pillar)}
                      >
                        {pillar}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div className="field-group">
                <label htmlFor="brief-name" className="field-label">
                  Your Name
                </label>
                <input
                  id="brief-name"
                  type="text"
                  className="field-input"
                  placeholder="Alex Mercer"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  required
                />
              </div>

              <div className="field-group">
                <label htmlFor="brief-email" className="field-label">
                  Work Email
                </label>
                <input
                  id="brief-email"
                  type="email"
                  className="field-input"
                  placeholder="alex@company.com"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>

              <div className="field-group">
                <label htmlFor="brief-summary" className="field-label">
                  Project Context
                </label>
                <textarea
                  id="brief-summary"
                  rows={4}
                  className="field-input"
                  placeholder="Website rebuild, CRM/RevOps setup, or performance marketing scope..."
                  value={summary}
                  onChange={(e) => setSummary(e.target.value)}
                />
              </div>

              {error && (
                <p
                  role="alert"
                  style={{
                    fontFamily: 'var(--font-ui)',
                    fontSize: '0.84rem',
                    fontWeight: 600,
                    color: '#a84426',
                    marginBottom: '1rem',
                  }}
                >
                  {error}
                </p>
              )}

              <button type="submit" className="btn btn--ember" style={{ width: '100%' }}>
                Review &amp; Prepare Brief
              </button>
            </form>
          )}
        </div>

        <div
          style={{
            paddingTop: '1rem',
            borderTop: '1px solid var(--mineral-border-subtle)',
            fontFamily: 'var(--font-ui)',
            fontSize: '0.75rem',
            color: 'var(--mineral-muted)',
          }}
        >
          CREDOARK · GROWTH × TECHNOLOGY × AUTOMATION
        </div>
      </div>
    </div>
  );
}
