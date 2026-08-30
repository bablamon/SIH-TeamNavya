import { BrowserRouter, Routes, Route } from 'react-router-dom';
import Navigation from './components/Navigation';
import IndexTrend from './pages/IndexTrend';
import SectorHeatmap from './pages/SectorHeatmap';
import ElasticityCurve from './pages/ElasticityCurve';
import QualityPanel from './pages/QualityPanel';
import { methodologyData } from './mocks/methodologyData';
import { useState } from 'react';
import MethodologyModal from './components/MethodologyModal';
import './App.css';

function App() {
  const [showMethodology, setShowMethodology] = useState(false);

  return (
    <BrowserRouter>
      <div className="app">
        <Navigation />
        <main className="app-main">
          <Routes>
            <Route path="/" element={<IndexTrend />} />
            <Route path="/heatmap" element={<SectorHeatmap />} />
            <Route path="/elasticity" element={<ElasticityCurve />} />
            <Route path="/quality" element={<QualityPanel />} />
          </Routes>
        </main>
        <footer className="app-footer">
          <div className="app-footer__inner">
            <span>APIx — Airfare Price Index for India</span>
            <span>Methodology v{methodologyData.version}</span>
            <span>Config: <code>{methodologyData.config_hash}</code></span>
            <span>SDMX: <code>/v1/sdmx/data/APIX/...</code></span>
            <button className="app-footer__link" onClick={() => setShowMethodology(true)}>
              Methodology details →
            </button>
            <span>Collection: 00:30 &amp; 12:30 IST daily</span>
          </div>
        </footer>
        <MethodologyModal isOpen={showMethodology} onClose={() => setShowMethodology(false)} />
      </div>
    </BrowserRouter>
  );
}

export default App;
