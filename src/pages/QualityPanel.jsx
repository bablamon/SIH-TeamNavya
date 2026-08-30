import { useState } from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine,
} from 'recharts';
import StatusBadge from '../components/StatusBadge';
import MethodologyModal from '../components/MethodologyModal';
import { qualityData, qualityTrend } from '../mocks/qualityData';
import { methodologyData } from '../mocks/methodologyData';
import './QualityPanel.css';

function formatTime(utcStr) {
  if (!utcStr) return '—';
  const d = new Date(utcStr);
  const now = new Date('2026-09-14T20:00:00Z'); // mock "now"
  const diffMs = now - d;
  const diffHrs = Math.floor(diffMs / 3600000);
  const diffMins = Math.floor((diffMs % 3600000) / 60000);
  if (diffHrs > 24) {
    const days = Math.floor(diffHrs / 24);
    return `${days}d ago`;
  }
  if (diffHrs > 0) return `${diffHrs}h ${diffMins}m ago`;
  return `${diffMins}m ago`;
}

function TrendTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const d = payload[0]?.payload;
  return (
    <div className="chart-tooltip">
      <div className="chart-tooltip__title">{d?.date}</div>
      {payload.map((p, i) => (
        <div key={i} className="chart-tooltip__row">
          <span>{p.name}</span>
          <span>{(p.value * 100).toFixed(1)}%</span>
        </div>
      ))}
    </div>
  );
}

export default function QualityPanel() {
  const [showMethodology, setShowMethodology] = useState(false);

  const q = qualityData;
  const t = q.totals;

  return (
    <div className="page">
      <div className="page__header">
        <div>
          <h1 className="page__title">Coverage &amp; Quality Panel</h1>
          <p className="page__subtitle">
            Per-source, per-day pipeline health. Date: {q.date}
          </p>
        </div>
        <div className="quality-meta">
          <span className="quality-meta__item">
            Methodology <strong>v{methodologyData.version}</strong>
          </span>
          <span className="quality-meta__item">
            Config <code>{methodologyData.config_hash}</code>
          </span>
          <button
            className="quality-meta__link"
            onClick={() => setShowMethodology(true)}
          >
            View methodology →
          </button>
        </div>
      </div>

      {/* Summary stat cards */}
      <div className="quality-stats">
        <div className="stat-card">
          <span className="stat-card__label">Total quotes</span>
          <span className="stat-card__value">{t.quotes.toLocaleString()}</span>
          <span className="stat-card__sub">Across {q.sources.length} active sources</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__label">Imputation share</span>
          <span className="stat-card__value">{(t.imputation_share * 100).toFixed(1)}%</span>
          <span className="stat-card__sub">of published values imputed</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__label">Outlier share</span>
          <span className="stat-card__value">{(t.outlier_share * 100).toFixed(1)}%</span>
          <span className="stat-card__sub">winsorised to fence boundaries</span>
        </div>
        <div className="stat-card">
          <span className="stat-card__label">Airport substitution</span>
          <span className="stat-card__value">{(t.substitution_share * 100).toFixed(0)}%</span>
          <span className="stat-card__sub">of OTA quotes for nearby airports</span>
        </div>
      </div>

      {/* Snapshot runs */}
      <div className="quality-runs">
        <span className="quality-runs__label">Snapshots today:</span>
        {q.runs.map(run => (
          <span key={run.run_id} className="quality-runs__item">
            {run.snapshot_ist} IST — <strong>{run.status}</strong>
          </span>
        ))}
      </div>

      {/* Source health table */}
      <div className="card quality-table-card">
        <table className="data-table">
          <thead>
            <tr>
              <th>Source</th>
              <th>Type</th>
              <th>Status</th>
              <th style={{ textAlign: 'right' }}>Quotes</th>
              <th style={{ textAlign: 'right' }}>Success rate</th>
              <th>Last success</th>
              <th>Notes</th>
            </tr>
          </thead>
          <tbody>
            {q.sources.map(src => (
              <tr key={src.source_id} className={src.status === 'degraded' ? 'quality-row--degraded' : ''}>
                <td>
                  <span className="source-name">{src.source_name}</span>
                </td>
                <td>
                  <span className={`source-type-badge source-type-badge--${src.source_type}`}>
                    {src.source_type}
                  </span>
                </td>
                <td><StatusBadge status={src.status} /></td>
                <td style={{ textAlign: 'right', fontFamily: "'SF Mono', monospace" }}>
                  {src.quotes.toLocaleString()}
                </td>
                <td style={{ textAlign: 'right' }}>
                  <div className="success-rate">
                    <div
                      className="success-rate__bar"
                      style={{
                        width: `${src.success_rate * 100}%`,
                        background: src.success_rate >= 0.9 ? 'var(--color-ok)'
                          : src.success_rate >= 0.5 ? 'var(--color-degraded)'
                          : 'var(--color-blocked)',
                      }}
                    />
                    <span className="success-rate__text">
                      {(src.success_rate * 100).toFixed(0)}%
                    </span>
                  </div>
                </td>
                <td>
                  <span title={src.last_success_utc}>
                    {formatTime(src.last_success_utc)}
                  </span>
                </td>
                <td className="quality-note-cell">
                  {src.note || '—'}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Blocked sources (informational) */}
      <div className="blocked-sources">
        <span className="blocked-sources__label">Blocked (not scraped):</span>
        {q.blocked_sources.map(src => (
          <span key={src.source_id} className="blocked-sources__item" title={src.reason}>
            {src.source_name}
            <span className="blocked-sources__reason">{src.reason}</span>
          </span>
        ))}
      </div>

      {/* Substitution callout */}
      <div className="card substitution-callout">
        <div className="substitution-callout__header">
          <span className="substitution-callout__icon">⇄</span>
          <strong>Nearby-airport substitution</strong>
        </div>
        <p className="substitution-callout__body">
          {(t.substitution_share * 100).toFixed(0)}% of OTA quotes returned fares for a different
          airport pair than requested (e.g. DEL→NMI for a DEL→BOM search). These are <strong>excluded
          from the default index</strong> to preserve sector integrity. Each quote records both the
          requested and returned airport pair.
        </p>
      </div>

      {/* 14-day quality trend */}
      <div className="card quality-trend-card">
        <h3 className="quality-trend-card__title">14-Day Quality Trend</h3>
        <div className="quality-trend-charts">
          <div className="quality-trend-chart">
            <span className="quality-trend-chart__label">Imputation share</span>
            <ResponsiveContainer width="100%" height={100}>
              <BarChart data={qualityTrend} margin={{ top: 5, right: 5, left: 5, bottom: 5 }}>
                <XAxis dataKey="date" hide />
                <YAxis
                  domain={[0, 0.2]}
                  tick={{ fontSize: 9, fill: '#9e9e9e' }}
                  tickFormatter={v => `${(v * 100).toFixed(0)}%`}
                  tickLine={false}
                  axisLine={false}
                  width={35}
                />
                <Tooltip content={<TrendTooltip />} />
                <ReferenceLine y={0.1} stroke="var(--color-degraded)" strokeDasharray="3 2" />
                <Bar dataKey="imputation_share" fill="var(--color-imputation)" radius={[1, 1, 0, 0]} name="Imputation" />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="quality-trend-chart">
            <span className="quality-trend-chart__label">Outlier share</span>
            <ResponsiveContainer width="100%" height={100}>
              <BarChart data={qualityTrend} margin={{ top: 5, right: 5, left: 5, bottom: 5 }}>
                <XAxis dataKey="date" hide />
                <YAxis
                  domain={[0, 0.03]}
                  tick={{ fontSize: 9, fill: '#9e9e9e' }}
                  tickFormatter={v => `${(v * 100).toFixed(1)}%`}
                  tickLine={false}
                  axisLine={false}
                  width={35}
                />
                <Tooltip content={<TrendTooltip />} />
                <Bar dataKey="outlier_share" fill="#7986cb" radius={[1, 1, 0, 0]} name="Outlier" />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="quality-trend-chart">
            <span className="quality-trend-chart__label">Substitution share</span>
            <ResponsiveContainer width="100%" height={100}>
              <BarChart data={qualityTrend} margin={{ top: 5, right: 5, left: 5, bottom: 5 }}>
                <XAxis dataKey="date" hide />
                <YAxis
                  domain={[0, 0.2]}
                  tick={{ fontSize: 9, fill: '#9e9e9e' }}
                  tickFormatter={v => `${(v * 100).toFixed(0)}%`}
                  tickLine={false}
                  axisLine={false}
                  width={35}
                />
                <Tooltip content={<TrendTooltip />} />
                <Bar dataKey="substitution_share" fill="#a1887f" radius={[1, 1, 0, 0]} name="Substitution" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <MethodologyModal isOpen={showMethodology} onClose={() => setShowMethodology(false)} />
    </div>
  );
}
