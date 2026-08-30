// Mock data for GET /v1/methodology

export const methodologyData = {
  version: '1.2.0',
  config_hash: 'a3f9c1e8',
  last_updated: '2026-08-15',
  index_formula: 'Modified Jevons (geometric mean of price relatives)',
  aggregation: 'Two-stage: elementary indices at stratum level, weighted Laspeyres to headline',
  weight_source: 'DGCA sector-wise passenger data FY 2025-26',
  weight_update_frequency: 'Annual (April)',
  base_period: '2026-09 (initial base, will be rebased annually)',
  collection: {
    frequency: 'Twice daily — 00:30 IST and 12:30 IST',
    advance_windows: [1, 7, 15, 30, 45],
    advance_windows_description: 'Days before departure at which fares are collected',
    cabin_classes: ['economy'],
    fare_families: ['saver', 'flexi'],
  },
  outlier_detection: {
    method: 'Tukey fences (IQR-based)',
    lower_fence: 'Q1 - 2.5 × IQR',
    upper_fence: 'Q3 + 2.5 × IQR',
    treatment: 'Winsorised to fence boundary, flagged in output',
  },
  imputation: {
    method: 'Carry-forward with decay (max 3 days), then stratum-mean ratio',
    decay_factor: 0.95,
    max_carry_days: 3,
    fallback: 'Stratum geometric mean if carry-forward exhausted',
  },
  substitution: {
    nearby_airports: {
      enabled: true,
      description: 'OTA quotes for nearby airports (e.g. NMI for BOM) are tagged but excluded from default index. Toggle to include.',
      observed_rate: '10–14% of OTA quotes',
    },
  },
  seasonal_adjustment: {
    method: 'X-13ARIMA-SEATS (Bureau of Census)',
    status: 'Provisional — requires ≥3 years of history for reliable decomposition',
  },
  sdmx: {
    endpoint: '/v1/sdmx/data/APIX/...',
    format: 'SDMX-JSON 2.0',
    description: 'Machine-readable dissemination format for national statistical offices',
  },
  variants: {
    headline: 'Total fare paid: base fare + airline taxes + UDF + security fee + GST',
    base_fare: 'Airline base fare only — isolates carrier pricing from statutory charges',
    ota_inclusive: 'Headline + OTA convenience fee',
  },
};

export default methodologyData;
