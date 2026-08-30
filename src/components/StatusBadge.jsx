import './StatusBadge.css';

const statusConfig = {
  ok: { label: 'OK', className: 'status-badge--ok' },
  degraded: { label: 'Degraded', className: 'status-badge--degraded' },
  blocked: { label: 'Blocked', className: 'status-badge--blocked' },
};

export default function StatusBadge({ status }) {
  const config = statusConfig[status] || statusConfig.ok;
  return (
    <span className={`status-badge ${config.className}`}>
      <span className="status-badge__dot" />
      {config.label}
    </span>
  );
}
