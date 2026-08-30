import { NavLink } from 'react-router-dom';
import './Navigation.css';

export default function Navigation() {
  return (
    <header className="nav-header">
      <div className="nav-inner">
        <div className="nav-brand">
          <span className="nav-brand__name">APIx</span>
          <span className="nav-brand__desc">Airfare Price Index</span>
        </div>
        <nav className="nav-tabs" role="navigation" aria-label="Main navigation">
          <NavLink to="/" end className={({ isActive }) => `nav-tab ${isActive ? 'nav-tab--active' : ''}`}>
            Index Trend
          </NavLink>
          <NavLink to="/heatmap" className={({ isActive }) => `nav-tab ${isActive ? 'nav-tab--active' : ''}`}>
            Sector Heatmap
          </NavLink>
          <NavLink to="/elasticity" className={({ isActive }) => `nav-tab ${isActive ? 'nav-tab--active' : ''}`}>
            Lead-Time Curve
          </NavLink>
          <NavLink to="/quality" className={({ isActive }) => `nav-tab ${isActive ? 'nav-tab--active' : ''}`}>
            Quality
          </NavLink>
        </nav>
        <div className="nav-meta">
          <span className="nav-meta__item">Last snapshot: 12:30 IST</span>
        </div>
      </div>
    </header>
  );
}
