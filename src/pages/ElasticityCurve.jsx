import { useState, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer,
} from 'recharts';
import { routesData } from '../mocks/routesData';
import { elasticityData } from '../mocks/strataData';
import './ElasticityCurve.css';

const SERIES_COLORS = ['#4c8bf5', '#f59e0b', '#34d399'];

function CustomTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;

  return (
    <div className="chart-tooltip">
      <div className="chart-tooltip__title">{payload[0]?.payload?.advance_label}</div>
      {payload.map((p, i) => (
        <div key={i} className="chart-tooltip__row">
          <span style={{ color: p.color }}>{p.name}</span>
          <span>₹{p.value?.toLocaleString('en-IN')}</span>
        </div>
      ))}
      {payload[0]?.payload?.n_quotes != null && (
        <div className="chart-tooltip__row">
          <span>Quotes</span>
          <span>{payload[0].payload.n_quotes}</span>
        </div>
      )}
      {payload[0]?.payload?.imputed && (
        <div className="chart-tooltip__row" style={{ color: 'var(--color-degraded)' }}>
          <span>⚠ Imputed value</span>
        </div>
      )}
    </div>
  );
}

export default function ElasticityCurve() {
  const [searchParams] = useSearchParams();
  const initialRoute = searchParams.get('route') || routesData.routes[0].code;

  const [selectedRoutes, setSelectedRoutes] = useState([initialRoute]);

  const chartData = useMemo(() => {
    // Build data array with 5 points, one column per selected route
    const windows = [1, 7, 15, 30, 45];
    return windows.map(w => {
      const point = { advance_window: w, advance_label: `T+${w}` };
      selectedRoutes.forEach(routeCode => {
        const routeData = elasticityData[routeCode];
        if (routeData) {
          const windowData = routeData.find(d => d.advance_window === w);
          if (windowData) {
            point[routeCode] = windowData.fare_inr;
            // Store extra data for the first route (for tooltip)
            if (routeCode === selectedRoutes[0]) {
              point.n_quotes = windowData.n_quotes;
              point.imputed = windowData.imputed;
            }
          }
        }
      });
      return point;
    });
  }, [selectedRoutes]);

  const handleRouteChange = (index, newCode) => {
    const updated = [...selectedRoutes];
    updated[index] = newCode;
    setSelectedRoutes(updated);
  };

  const addRoute = () => {
    if (selectedRoutes.length < 3) {
      // Pick first route not already selected
      const available = routesData.routes.find(r => !selectedRoutes.includes(r.code));
      if (available) {
        setSelectedRoutes([...selectedRoutes, available.code]);
      }
    }
  };

  const removeRoute = (index) => {
    if (selectedRoutes.length > 1) {
      setSelectedRoutes(selectedRoutes.filter((_, i) => i !== index));
    }
  };

  // Y-axis domain
  const allFares = selectedRoutes.flatMap(rc => {
    const rd = elasticityData[rc];
    return rd ? rd.map(d => d.fare_inr) : [];
  });
  const minFare = Math.min(...allFares) * 0.9;
  const maxFare = Math.max(...allFares) * 1.05;

  return (
    <div className="page">
      <div className="page__header">
        <div>
          <h1 className="page__title">Lead-Time Elasticity Curve</h1>
          <p className="page__subtitle">
            Fare (₹ INR) by advance-purchase window. Five collection points: T+1, T+7, T+15, T+30, T+45.
          </p>
        </div>
      </div>

      {/* Route selectors */}
      <div className="controls-row elasticity-controls">
        {selectedRoutes.map((routeCode, i) => (
          <div key={i} className="route-selector">
            <span className="route-selector__dot" style={{ background: SERIES_COLORS[i] }} />
            <select
              value={routeCode}
              onChange={e => handleRouteChange(i, e.target.value)}
              className="route-selector__select"
            >
              {routesData.routes.map(r => (
                <option key={r.code} value={r.code}>
                  {r.origin}→{r.destination} ({r.origin_city}→{r.destination_city})
                </option>
              ))}
            </select>
            {selectedRoutes.length > 1 && (
              <button className="route-selector__remove" onClick={() => removeRoute(i)} title="Remove">×</button>
            )}
          </div>
        ))}
        {selectedRoutes.length < 3 && (
          <button className="add-route-btn" onClick={addRoute}>+ Compare route</button>
        )}
      </div>

      <div className="card elasticity-chart-card">
        <ResponsiveContainer width="100%" height={400}>
          <LineChart data={chartData} margin={{ top: 15, right: 30, left: 20, bottom: 15 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2a2d38" />
            <XAxis
              dataKey="advance_label"
              tick={{ fontSize: 12, fill: '#e8eaed', fontWeight: 500 }}
              tickLine={false}
              axisLine={{ stroke: '#3a3d4a' }}
              type="category"
              label={{ value: 'Advance Purchase Window (days before departure)', position: 'bottom', offset: 0, fontSize: 11, fill: '#5f6578' }}
            />
            <YAxis
              domain={[Math.floor(minFare / 500) * 500, Math.ceil(maxFare / 500) * 500]}
              tick={{ fontSize: 11, fill: '#9aa0b0' }}
              tickLine={false}
              axisLine={{ stroke: '#3a3d4a' }}
              width={65}
              tickFormatter={v => `₹${(v / 1000).toFixed(1)}k`}
              label={{ value: 'Fare (₹ INR)', angle: -90, position: 'insideLeft', offset: -5, fontSize: 11, fill: '#5f6578' }}
            />
            <Tooltip content={<CustomTooltip />} />

            {selectedRoutes.map((routeCode, i) => (
              <Line
                key={routeCode}
                type="linear"
                dataKey={routeCode}
                stroke={SERIES_COLORS[i]}
                strokeWidth={2}
                dot={{ r: 5, fill: SERIES_COLORS[i], stroke: '#181a20', strokeWidth: 2 }}
                activeDot={{ r: 7 }}
                name={routeCode}
                connectNulls={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="elasticity-notes">
        <p>
          <strong>Reading:</strong> Fares decrease as the booking window widens — steeply between T+1 (day before)
          and T+7, then flattening. Each point represents the median fare observed at that advance-purchase window.
        </p>
        <p className="elasticity-notes__caveat">
          These are five discrete collection points, not a continuous curve. Line segments are straight (no interpolation)
          to avoid misrepresenting the sampling.
        </p>
      </div>
    </div>
  );
}
