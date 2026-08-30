import { useState } from 'react';
import { methodologyData } from '../mocks/methodologyData';
import './MethodologyModal.css';

export default function MethodologyModal({ isOpen, onClose }) {
  if (!isOpen) return null;

  const m = methodologyData;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={e => e.stopPropagation()}>
        <div className="modal-header">
          <h2 className="modal-title">Methodology &amp; Configuration</h2>
          <button className="modal-close" onClick={onClose} aria-label="Close">&times;</button>
        </div>

        <div className="modal-body">
          <div className="method-meta">
            <span className="method-meta__item">
              Version <strong>{m.version}</strong>
            </span>
            <span className="method-meta__item">
              Config hash <code>{m.config_hash}</code>
            </span>
            <span className="method-meta__item">
              Updated {m.last_updated}
            </span>
          </div>

          <section className="method-section">
            <h3>Index Formula</h3>
            <p>{m.index_formula}</p>
            <p className="method-detail">{m.aggregation}</p>
          </section>

          <section className="method-section">
            <h3>Weights</h3>
            <p>Source: {m.weight_source}</p>
            <p className="method-detail">Update frequency: {m.weight_update_frequency}</p>
          </section>

          <section className="method-section">
            <h3>Base Period</h3>
            <p>{m.base_period}</p>
          </section>

          <section className="method-section">
            <h3>Collection</h3>
            <table className="method-table">
              <tbody>
                <tr><td>Frequency</td><td>{m.collection.frequency}</td></tr>
                <tr><td>Advance windows</td><td>{m.collection.advance_windows.map(w => `T+${w}`).join(', ')}</td></tr>
                <tr><td>Cabin classes</td><td>{m.collection.cabin_classes.join(', ')}</td></tr>
                <tr><td>Fare families</td><td>{m.collection.fare_families.join(', ')}</td></tr>
              </tbody>
            </table>
          </section>

          <section className="method-section">
            <h3>Outlier Detection</h3>
            <table className="method-table">
              <tbody>
                <tr><td>Method</td><td>{m.outlier_detection.method}</td></tr>
                <tr><td>Lower fence</td><td><code>{m.outlier_detection.lower_fence}</code></td></tr>
                <tr><td>Upper fence</td><td><code>{m.outlier_detection.upper_fence}</code></td></tr>
                <tr><td>Treatment</td><td>{m.outlier_detection.treatment}</td></tr>
              </tbody>
            </table>
          </section>

          <section className="method-section">
            <h3>Imputation</h3>
            <table className="method-table">
              <tbody>
                <tr><td>Method</td><td>{m.imputation.method}</td></tr>
                <tr><td>Decay factor</td><td>{m.imputation.decay_factor}</td></tr>
                <tr><td>Max carry days</td><td>{m.imputation.max_carry_days}</td></tr>
                <tr><td>Fallback</td><td>{m.imputation.fallback}</td></tr>
              </tbody>
            </table>
          </section>

          <section className="method-section">
            <h3>Nearby-Airport Substitution</h3>
            <p>{m.substitution.nearby_airports.description}</p>
            <p className="method-detail">Observed rate: {m.substitution.nearby_airports.observed_rate}</p>
          </section>

          <section className="method-section">
            <h3>Seasonal Adjustment</h3>
            <p>{m.seasonal_adjustment.method}</p>
            <p className="method-detail method-detail--warn">{m.seasonal_adjustment.status}</p>
          </section>

          <section className="method-section">
            <h3>Index Variants</h3>
            <table className="method-table">
              <tbody>
                {Object.entries(m.variants).map(([key, desc]) => (
                  <tr key={key}><td><code>{key}</code></td><td>{desc}</td></tr>
                ))}
              </tbody>
            </table>
          </section>

          <section className="method-section">
            <h3>SDMX Dissemination</h3>
            <p>Endpoint: <code>{m.sdmx.endpoint}</code></p>
            <p className="method-detail">{m.sdmx.format} — {m.sdmx.description}</p>
          </section>
        </div>
      </div>
    </div>
  );
}
