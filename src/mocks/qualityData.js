// Mock data for GET /v1/quality
// 8 sources with realistic statuses

export const qualityData = {
  date: '2026-09-14',
  runs: [
    { run_id: 'run-2026-09-14-0030', snapshot_ist: '00:30', status: 'complete' },
    { run_id: 'run-2026-09-14-1230', snapshot_ist: '12:30', status: 'complete' },
  ],
  sources: [
    {
      source_id: 'easemytrip',
      source_name: 'EaseMyTrip',
      source_type: 'ota',
      status: 'ok',
      quotes: 10480,
      success_rate: 1.0,
      last_success_utc: '2026-09-14T19:02:11Z',
      note: null,
    },
    {
      source_id: 'cleartrip',
      source_name: 'Cleartrip',
      source_type: 'ota',
      status: 'ok',
      quotes: 8234,
      success_rate: 0.98,
      last_success_utc: '2026-09-14T18:55:03Z',
      note: null,
    },
    {
      source_id: 'ixigo',
      source_name: 'ixigo',
      source_type: 'ota',
      status: 'ok',
      quotes: 3120,
      success_rate: 0.95,
      last_success_utc: '2026-09-14T18:48:22Z',
      note: null,
    },
    {
      source_id: 'yatra',
      source_name: 'Yatra',
      source_type: 'ota',
      status: 'degraded',
      quotes: 412,
      success_rate: 0.42,
      last_success_utc: '2026-09-14T06:12:44Z',
      note: 'Partial responses — rate limiting detected, reduced query volume',
    },
    {
      source_id: 'akasa',
      source_name: 'Akasa Air',
      source_type: 'airline',
      status: 'ok',
      quotes: 892,
      success_rate: 1.0,
      last_success_utc: '2026-09-14T19:01:05Z',
      note: null,
    },
    {
      source_id: 'spicejet',
      source_name: 'SpiceJet',
      source_type: 'airline',
      status: 'degraded',
      quotes: 0,
      success_rate: 0.0,
      last_success_utc: '2026-09-13T19:04:52Z',
      note: 'WAF block, retrying next snapshot',
    },
    {
      source_id: 'airindia',
      source_name: 'Air India',
      source_type: 'airline',
      status: 'ok',
      quotes: 645,
      success_rate: 0.92,
      last_success_utc: '2026-09-14T18:50:33Z',
      note: 'Lowest fare per date only — no per-flight granularity',
    },
    {
      source_id: 'airindiaexpress',
      source_name: 'Air India Express',
      source_type: 'airline',
      status: 'ok',
      quotes: 410,
      success_rate: 0.88,
      last_success_utc: '2026-09-14T18:42:17Z',
      note: 'Lowest fare per date only — no per-flight granularity',
    },
  ],
  blocked_sources: [
    { source_id: 'makemytrip', source_name: 'MakeMyTrip', reason: 'Bot protection (Akamai)' },
    { source_id: 'goibibo', source_name: 'Goibibo', reason: 'Bot protection (Akamai)' },
    { source_id: 'indigo', source_name: 'IndiGo', reason: 'Bot protection — fares captured via OTAs' },
  ],
  totals: {
    quotes: 24193,
    imputation_share: 0.06,
    outlier_share: 0.014,
    substitution_share: 0.11,
  },
};

// 14-day trend for sparklines
export const qualityTrend = Array.from({ length: 14 }, (_, i) => {
  const date = new Date('2026-09-01');
  date.setDate(date.getDate() + i);
  return {
    date: date.toISOString().split('T')[0],
    quotes: 20000 + Math.floor(Math.random() * 8000),
    imputation_share: +(0.03 + Math.random() * 0.08).toFixed(3),
    outlier_share: +(0.008 + Math.random() * 0.012).toFixed(3),
    substitution_share: +(0.08 + Math.random() * 0.06).toFixed(3),
  };
});

export default qualityData;
