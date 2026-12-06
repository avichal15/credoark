import { useCallback, useState } from 'react';
import { MotionEntrance } from './components/entrance/MotionEntrance';
import { HeroSection } from './components/hero/HeroSection';

export function App() {
  const [entranceRunId, setEntranceRunId] = useState(0);
  const [heroRevealed, setHeroRevealed] = useState(false);

  const handleHeroRevealStart = useCallback(() => {
    setHeroRevealed(true);
  }, []);

  const handleEntranceComplete = useCallback(() => {
    setHeroRevealed(true);
  }, []);

  const handleReplayEntrance = useCallback(() => {
    setHeroRevealed(false);
    setEntranceRunId((prev) => prev + 1);
  }, []);

  return (
    <div className="site-shell">
      <a href="#main-content" className="skip-link">
        Skip to content
      </a>

      <MotionEntrance
        key={entranceRunId}
        runId={entranceRunId}
        onHeroRevealStart={handleHeroRevealStart}
        onComplete={handleEntranceComplete}
      />

      <HeroSection revealed={heroRevealed} onReplayEntrance={handleReplayEntrance} />
    </div>
  );
}

export default App;
