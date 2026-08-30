import { useState, useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import { routesData } from '../mocks/routesData';
import { heatmapData, heatmapMonths } from '../mocks/strataData';
import './SectorHeatmap.css';

const CELL_W = 90;
const CELL_H = 24;
const LABEL_W = 140;
const HEADER_H = 32;

// Diverging color scale: blue (negative) ↔ neutral ↔ orange (positive)
function getChangeColor(value) {
  if (value == null) return null; // missing
  const clamped = Math.max(-5, Math.min(5, value));
  const t = (clamped + 5) / 10; // 0 to 1

  // Teal (#22a3c2) → dark neutral (#252730) → Amber (#e6860d) for dark theme
  if (t < 0.5) {
    const s = t / 0.5;
    const r = Math.round(14 + (37 - 14) * s);
    const g = Math.round(116 + (39 - 116) * s);
    const b = Math.round(144 + (48 - 144) * s);
    return `rgb(${r}, ${g}, ${b})`;
  } else {
    const s = (t - 0.5) / 0.5;
    const r = Math.round(37 + (230 - 37) * s);
    const g = Math.round(39 + (134 - 39) * s);
    const b = Math.round(48 + (13 - 48) * s);
    return `rgb(${r}, ${g}, ${b})`;
  }
}

function HeatmapTooltipContent({ data, route, month }) {
  if (!data) return null;
  if (data.missing) {
    return (
      <div className="chart-tooltip">
        <div className="chart-tooltip__title">{route} — {month}</div>
        <div className="chart-tooltip__row"><span>Not collected for this sector/period</span></div>
      </div>
    );
  }
  return (
    <div className="chart-tooltip">
      <div className="chart-tooltip__title">{route} — {month}</div>
      <div className="chart-tooltip__row">
        <span>MoM change</span>
        <span>{data.change_pct >= 0 ? '+' : ''}{data.change_pct.toFixed(2)}%</span>
      </div>
      <div className="chart-tooltip__row">
        <span>Index level</span>
        <span>{data.index_value.toFixed(2)}</span>
      </div>
      <div className="chart-tooltip__row">
        <span>Quotes</span>
        <span>{data.n_quotes.toLocaleString()}</span>
      </div>
    </div>
  );
}

export default function SectorHeatmap() {
  const navigate = useNavigate();
  const [tooltip, setTooltip] = useState(null);
  const [tooltipPos, setTooltipPos] = useState({ x: 0, y: 0 });
  const [tierFilter, setTierFilter] = useState('all');

  const routes = useMemo(() => {
    let filtered = routesData.routes;
    if (tierFilter !== 'all') {
      filtered = filtered.filter(r => r.tier === tierFilter);
    }
    return filtered;
  }, [tierFilter]);

  const svgWidth = LABEL_W + heatmapMonths.length * CELL_W + 20;
  const svgHeight = HEADER_H + routes.length * CELL_H + 20;

  const handleCellClick = (routeCode) => {
    navigate(`/elasticity?route=${routeCode}`);
  };

  const handleMouseEnter = (e, routeCode, month) => {
    const cellData = heatmapData[routeCode]?.[month];
    setTooltip({ data: cellData, route: routeCode, month });
    const rect = e.currentTarget.closest('svg').getBoundingClientRect();
    setTooltipPos({
      x: e.clientX - rect.left + 10,
      y: e.clientY - rect.top - 10,
    });
  };

  const handleMouseMove = (e) => {
    if (tooltip) {
      const rect = e.currentTarget.closest('svg')?.getBoundingClientRect();
      if (rect) {
        setTooltipPos({
          x: e.clientX - rect.left + 10,
          y: e.clientY - rect.top - 10,
        });
      }
    }
  };

  return (
    <div className="page">
      <div className="page__header">
        <div>
          <h1 className="page__title">Sector Heatmap — Month-on-Month Change</h1>
          <p className="page__subtitle">
            Route × month grid. Cell colour shows index change (%). Click a cell to view lead-time curve.
          </p>
        </div>
      </div>

      <div className="controls-row">
        <div className="control-group">
          <span className="control-group__label">Tier</span>
          <select
            value={tierFilter}
            onChange={e => setTierFilter(e.target.value)}
            className="heatmap-select"
          >
            <option value="all">All routes</option>
            <option value="metro_trunk">Metro trunk</option>
            <option value="metro_secondary">Metro secondary</option>
            <option value="thin">Thin routes</option>
          </select>
        </div>
      </div>

      {/* Color legend */}
      <div className="heatmap-legend">
        <span className="heatmap-legend__label">Decrease</span>
        <div className="heatmap-legend__scale">
          {Array.from({ length: 21 }, (_, i) => {
            const val = -5 + i * 0.5;
            return (
              <div
                key={i}
                className="heatmap-legend__swatch"
                style={{ background: getChangeColor(val) }}
              />
            );
          })}
        </div>
        <span className="heatmap-legend__label">Increase</span>
        <span className="heatmap-legend__sep" />
        <span className="heatmap-legend__item">
          <svg width="16" height="12">
            <rect width="16" height="12" fill="var(--color-div-missing)" />
            <line x1="0" y1="12" x2="16" y2="0" stroke="#5f6578" strokeWidth="1" />
            <line x1="0" y1="6" x2="10" y2="0" stroke="#5f6578" strokeWidth="1" />
            <line x1="6" y1="12" x2="16" y2="6" stroke="#5f6578" strokeWidth="1" />
          </svg>
          <span>Not collected</span>
        </span>
      </div>

      {/* SVG Heatmap */}
      <div className="card heatmap-container">
        <div className="heatmap-scroll">
          <div style={{ position: 'relative', display: 'inline-block' }}>
            <svg width={svgWidth} height={svgHeight}>
              <defs>
                <pattern id="hatch-missing" patternUnits="userSpaceOnUse" width="6" height="6" patternTransform="rotate(45)">
                  <line x1="0" y1="0" x2="0" y2="6" stroke="#5f6578" strokeWidth="1" />
                </pattern>
              </defs>

              {/* Column headers (months) */}
              {heatmapMonths.map((month, ci) => (
                <text
                  key={month}
                  x={LABEL_W + ci * CELL_W + CELL_W / 2}
                  y={HEADER_H - 8}
                  textAnchor="middle"
                  fontSize="11"
                  fill="#9aa0b0"
                  fontWeight="600"
                >
                  {month}
                </text>
              ))}

              {/* Rows */}
              {routes.map((route, ri) => {
                const y = HEADER_H + ri * CELL_H;
                return (
                  <g key={route.code}>
                    {/* Route label */}
                    <text
                      x={LABEL_W - 8}
                      y={y + CELL_H / 2 + 4}
                      textAnchor="end"
                      fontSize="11"
                      fill="#9aa0b0"
                      fontFamily="'SF Mono', 'Fira Code', monospace"
                    >
                      {route.origin}→{route.destination}
                    </text>

                    {/* Cells */}
                    {heatmapMonths.map((month, ci) => {
                      const cellData = heatmapData[route.code]?.[month];
                      const x = LABEL_W + ci * CELL_W;
                      const isMissing = !cellData || cellData.missing;

                      return (
                        <g
                          key={`${route.code}-${month}`}
                          onClick={() => handleCellClick(route.code)}
                          onMouseEnter={(e) => handleMouseEnter(e, route.code, month)}
                          onMouseMove={handleMouseMove}
                          onMouseLeave={() => setTooltip(null)}
                          style={{ cursor: 'pointer' }}
                        >
                          <rect
                            x={x}
                            y={y}
                            width={CELL_W - 1}
                            height={CELL_H - 1}
                            fill={isMissing ? 'var(--color-div-missing)' : getChangeColor(cellData.change_pct)}
                            stroke="#0f1117"
                            strokeWidth="1"
                          />
                          {isMissing && (
                            <rect
                              x={x}
                              y={y}
                              width={CELL_W - 1}
                              height={CELL_H - 1}
                              fill="url(#hatch-missing)"
                            />
                          )}
                          {!isMissing && (
                            <text
                              x={x + (CELL_W - 1) / 2}
                              y={y + CELL_H / 2 + 3}
                              textAnchor="middle"
                              fontSize="10"
                              fill={Math.abs(cellData.change_pct) > 3 ? '#e8eaed' : '#c0c4d0'}
                              fontFamily="'SF Mono', 'Fira Code', monospace"
                            >
                              {cellData.change_pct >= 0 ? '+' : ''}{cellData.change_pct.toFixed(1)}
                            </text>
                          )}
                        </g>
                      );
                    })}
                  </g>
                );
              })}
            </svg>

            {/* Floating tooltip */}
            {tooltip && (
              <div
                className="heatmap-tooltip-float"
                style={{ left: tooltipPos.x, top: tooltipPos.y }}
              >
                <HeatmapTooltipContent {...tooltip} />
              </div>
            )}
          </div>
        </div>
      </div>

      <p className="heatmap-note">
        {routes.length} directional routes shown. Hatched cells = data not collected for that sector/period — distinct from zero change.
      </p>
    </div>
  );
}
