import { useState, useMemo } from 'react';
import {
  ComposedChart, Line, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, ReferenceLine, ReferenceDot,
} from 'recharts';
import Toggle from '../components/Toggle';
import { getIndexData } from '../mocks/indexData';
import './IndexTrend.css';

const frequencyOptions = [
  { value: 'daily', label: 'Daily' },
  { value: 'weekly', label: 'Weekly' },
  { value: 'monthly', label: 'Monthly' },
];

const variantOptions = [
  { value: 'headline', label: 'Headline' },
  { value: 'base_fare', label: 'Base Fare' },
  { value: 'ota_inclusive', label: 'OTA Inclusive' },
];

const variantDescriptions = {
  headline: 'Total fare paid including taxes, UDF, security fee, GST',
  base_fare: 'Airline base fare only — isolates carrier pricing from policy charges',
  ota_inclusive: 'Adds OTA convenience fee to headline',
};

function CustomTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  const d = payload[0]?.payload;
  if (!d) return null;

  return (
    <div className="chart-tooltip">
      <div className="chart-tooltip__title">{d.ref_period}</div>
      <div className="chart-tooltip__row">
        <span>Index value</span>
        <span>{d.index_value?.toFixed(2)}</span>
      </div>
      {d.index_value_sa != null && (
        <div className="chart-tooltip__row">
          <span>SA value</span>
          <span>{d.index_value_sa?.toFixed(2)}</span>
        </div>
      )}
      <div className="chart-tooltip__row">
        <span>Imputation</span>
        <span>{(d.imputation_share * 100).toFixed(1)}%</span>
      </div>
      <div className="chart-tooltip__row">
        <span>Coverage</span>
        <span>{(d.coverage * 100).toFixed(0)}%</span>
      </div>
      {d.revision_no > 0 && (
        <div className="chart-tooltip__revision">
          <span>⟳ Revised from {d.revised_from?.toFixed(2)}</span>
          {d.revision_reason && <span className="chart-tooltip__reason">{d.revision_reason}</span>}
        </div>
      )}
    </div>
  );
}

function ImputationTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const d = payload[0]?.payload;
  if (!d) return null;
  return (
    <div className="chart-tooltip">
      <div className="chart-tooltip__title">{d.ref_period}</div>
      <div className="chart-tooltip__row">
        <span>Imputation share</span>
        <span>{(d.imputation_share * 100).toFixed(1)}%</span>
      </div>
    </div>
  );
}

export default function IndexTrend() {
  const [frequency, setFrequency] = useState('daily');
  const [variant, setVariant] = useState('headline');
  const [showSA, setShowSA] = useState(false);

  const data = useMemo(() => getIndexData(variant, frequency), [variant, frequency]);
  const series = data.series;

  const latestValue = series[series.length - 1];
  const prevValue = series.length > 1 ? series[series.length - 2] : null;
  const change = prevValue ? latestValue.index_value - prevValue.index_value : 0;
  const changeStr = change >= 0 ? `+${change.toFixed(2)}` : change.toFixed(2);

  // Find revision points
  const revisionPoints = series.filter(d => d.revision_no > 0);

  // Y-axis domain with padding
  const values = series.map(d => d.index_value);
  const minVal = Math.min(...values);
  const maxVal = Math.max(...values);
  const yPad = (maxVal - minVal) * 0.15;

  return (
    <div className="page">
      <div className="page__header">
        <div>
          <h1 className="page__title">APIx Index — {variantOptions.find(v => v.value === variant)?.label}</h1>
          <p className="page__subtitle">{variantDescriptions[variant]}</p>
        </div>
        <div className="index-headline">
          <span className="index-headline__value">{latestValue.index_value.toFixed(2)}</span>
          <span className={`index-headline__change ${change >= 0 ? 'index-headline__change--up' : 'index-headline__change--down'}`}>
            {changeStr}
          </span>
          <span className="index-headline__date">{latestValue.ref_period}</span>
        </div>
      </div>

      <div className="controls-row">
        <Toggle label="Frequency" options={frequencyOptions} value={frequency} onChange={setFrequency} />
        <Toggle label="Variant" options={variantOptions} value={variant} onChange={setVariant} />
        <label className="sa-toggle">
          <input type="checkbox" checked={showSA} onChange={e => setShowSA(e.target.checked)} />
          <span>Seasonally adjusted</span>
        </label>
      </div>

      <div className="index-meta-bar">
        <span>Base period: <strong>{data.base_period}</strong> = 100</span>
        <span>Config: <code>{data.config_hash}</code></span>
        <span>Methodology v{data.methodology_version}</span>
        {latestValue.imputation_share > 0.1 && (
          <span className="index-meta-bar__warn">
            ⚠ High imputation ({(latestValue.imputation_share * 100).toFixed(0)}%) on latest date
          </span>
        )}
      </div>

      {/* Main Index Chart */}
      <div className="card chart-card">
        <ResponsiveContainer width="100%" height={340}>
          <ComposedChart data={series} margin={{ top: 10, right: 20, left: 10, bottom: 5 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2a2d38" />
            <XAxis
              dataKey="ref_period"
              tick={{ fontSize: 11, fill: '#9aa0b0' }}
              tickLine={false}
              axisLine={{ stroke: '#3a3d4a' }}
            />
            <YAxis
              domain={[Math.floor(minVal - yPad), Math.ceil(maxVal + yPad)]}
              tick={{ fontSize: 11, fill: '#9aa0b0' }}
              tickLine={false}
              axisLine={{ stroke: '#3a3d4a' }}
              width={45}
            />
            <Tooltip content={<CustomTooltip />} />
            <ReferenceLine y={100} stroke="#5f6578" strokeDasharray="6 3" label={{ value: 'Base = 100', position: 'left', fontSize: 10, fill: '#5f6578' }} />

            <Line
              type="monotone"
              dataKey="index_value"
              stroke="var(--color-series-1)"
              strokeWidth={2}
              dot={(props) => {
                const { cx, cy, payload } = props;
                if (payload.revision_no > 0) {
                  return (
                    <g key={`rev-${cx}`}>
                      <circle cx={cx} cy={cy} r={5} fill="var(--color-revision)" stroke="#181a20" strokeWidth={2} />
                    </g>
                  );
                }
                if (payload.imputation_share > 0.1) {
                  return (
                    <circle key={`imp-${cx}`} cx={cx} cy={cy} r={3} fill="#181a20" stroke="var(--color-imputation)" strokeWidth={2} />
                  );
                }
                return <circle key={`dot-${cx}`} cx={cx} cy={cy} r={2} fill="var(--color-series-1)" />;
              }}
              name="Index Value"
            />

            {showSA && (
              <Line
                type="monotone"
                dataKey="index_value_sa"
                stroke="var(--color-series-sa)"
                strokeWidth={1.5}
                strokeDasharray="6 3"
                dot={false}
                name="Seasonally Adjusted"
              />
            )}
          </ComposedChart>
        </ResponsiveContainer>

        {/* Legend for special markers */}
        <div className="chart-legend-custom">
          <span className="chart-legend-item">
            <span className="chart-legend-dot chart-legend-dot--normal" />
            Index value
          </span>
          {showSA && (
            <span className="chart-legend-item">
              <span className="chart-legend-line chart-legend-line--dashed" />
              Seasonally adjusted
            </span>
          )}
          <span className="chart-legend-item">
            <span className="chart-legend-dot chart-legend-dot--revision" />
            Revised value
          </span>
          <span className="chart-legend-item">
            <span className="chart-legend-dot chart-legend-dot--imputed" />
            High imputation (&gt;10%)
          </span>
        </div>
      </div>

      {/* Imputation share strip — directly beneath, same x-axis */}
      <div className="card imputation-strip">
        <div className="imputation-strip__label">Imputation share by period</div>
        <ResponsiveContainer width="100%" height={80}>
          <ComposedChart data={series} margin={{ top: 5, right: 20, left: 10, bottom: 5 }}>
            <XAxis dataKey="ref_period" hide />
            <YAxis
              domain={[0, 0.25]}
              tick={{ fontSize: 10, fill: '#5f6578' }}
              tickFormatter={v => `${(v * 100).toFixed(0)}%`}
              tickLine={false}
              axisLine={false}
              width={45}
            />
            <Tooltip content={<ImputationTooltip />} />
            <Bar
              dataKey="imputation_share"
              fill="var(--color-imputation)"
              opacity={0.7}
              radius={[1, 1, 0, 0]}
            />
            <ReferenceLine y={0.1} stroke="var(--color-degraded)" strokeDasharray="4 2" />
          </ComposedChart>
        </ResponsiveContainer>
      </div>

      {/* Confidence interval placeholder */}
      <div className="confidence-placeholder">
        <em>Confidence interval: pending methodology definition — space reserved</em>
      </div>
    </div>
  );
}
