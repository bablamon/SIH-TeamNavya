import './Toggle.css';

export default function Toggle({ label, options, value, onChange }) {
  return (
    <div className="toggle-group">
      {label && <span className="toggle-group__label">{label}</span>}
      <div className="toggle-group__buttons" role="radiogroup" aria-label={label}>
        {options.map(opt => (
          <button
            key={opt.value}
            className={`toggle-btn ${value === opt.value ? 'toggle-btn--active' : ''}`}
            onClick={() => onChange(opt.value)}
            role="radio"
            aria-checked={value === opt.value}
            type="button"
          >
            {opt.label}
          </button>
        ))}
      </div>
    </div>
  );
}
