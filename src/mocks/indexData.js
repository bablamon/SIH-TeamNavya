// Mock data for GET /v1/index
// 30 days of daily data, all 3 variants

function generateDailySeries(variant, days = 30) {
  const series = [];
  const baseDate = new Date('2026-09-01');
  let value = 100;
  const drift = variant === 'headline' ? 0.15 : variant === 'base_fare' ? 0.1 : 0.18;

  for (let i = 0; i < days; i++) {
    const date = new Date(baseDate);
    date.setDate(date.getDate() + i);
    const dateStr = date.toISOString().split('T')[0];

    // Random walk with slight upward drift
    value += (Math.random() - 0.47) * 1.2 + drift;
    value = Math.max(95, Math.min(112, value));

    const imputationShare = Math.random() < 0.15
      ? 0.08 + Math.random() * 0.12 // high imputation days
      : 0.01 + Math.random() * 0.05; // normal days

    const saOffset = (Math.sin(i * 0.2) * 0.8) + (Math.random() - 0.5) * 0.3;

    const isRevised = i === 8 || i === 19;
    const revisedFrom = isRevised ? +(value - 0.5 - Math.random() * 0.8).toFixed(2) : null;

    series.push({
      ref_period: dateStr,
      index_value: +value.toFixed(2),
      index_value_sa: +(value + saOffset).toFixed(2),
      imputation_share: +imputationShare.toFixed(3),
      coverage: +(1 - imputationShare * 0.8).toFixed(2),
      revision_no: isRevised ? 1 : 0,
      revised_from: revisedFrom,
      revision_reason: isRevised ? 'Late quotes incorporated from SpiceJet' : null,
    });
  }
  return series;
}

function aggregateToWeekly(dailySeries) {
  const weeks = [];
  for (let i = 0; i < dailySeries.length; i += 7) {
    const chunk = dailySeries.slice(i, i + 7);
    if (chunk.length === 0) continue;
    const avg = (arr, key) => +(arr.reduce((s, d) => s + d[key], 0) / arr.length).toFixed(2);
    weeks.push({
      ref_period: chunk[0].ref_period + '/' + chunk[chunk.length - 1].ref_period,
      index_value: avg(chunk, 'index_value'),
      index_value_sa: avg(chunk, 'index_value_sa'),
      imputation_share: avg(chunk, 'imputation_share'),
      coverage: avg(chunk, 'coverage'),
      revision_no: chunk.some(d => d.revision_no > 0) ? 1 : 0,
      revised_from: null,
    });
  }
  return weeks;
}

function aggregateToMonthly(dailySeries) {
  // Group by month
  const months = {};
  dailySeries.forEach(d => {
    const m = d.ref_period.substring(0, 7);
    if (!months[m]) months[m] = [];
    months[m].push(d);
  });
  return Object.entries(months).map(([month, chunk]) => {
    const avg = (arr, key) => +(arr.reduce((s, d) => s + d[key], 0) / arr.length).toFixed(2);
    return {
      ref_period: month,
      index_value: avg(chunk, 'index_value'),
      index_value_sa: avg(chunk, 'index_value_sa'),
      imputation_share: avg(chunk, 'imputation_share'),
      coverage: avg(chunk, 'coverage'),
      revision_no: chunk.some(d => d.revision_no > 0) ? 1 : 0,
      revised_from: null,
    };
  });
}

// Pre-generate all variants
const dailyHeadline = generateDailySeries('headline', 30);
const dailyBaseFare = generateDailySeries('base_fare', 30);
const dailyOtaInclusive = generateDailySeries('ota_inclusive', 30);

const indexData = {
  headline: {
    daily: {
      frequency: 'daily',
      variant: 'headline',
      base_period: '2026-09',
      config_hash: 'a3f9c1e8',
      methodology_version: '1.2.0',
      series: dailyHeadline,
    },
    weekly: {
      frequency: 'weekly',
      variant: 'headline',
      base_period: '2026-09',
      config_hash: 'a3f9c1e8',
      methodology_version: '1.2.0',
      series: aggregateToWeekly(dailyHeadline),
    },
    monthly: {
      frequency: 'monthly',
      variant: 'headline',
      base_period: '2026-09',
      config_hash: 'a3f9c1e8',
      methodology_version: '1.2.0',
      series: aggregateToMonthly(dailyHeadline),
    },
  },
  base_fare: {
    daily: {
      frequency: 'daily',
      variant: 'base_fare',
      base_period: '2026-09',
      config_hash: 'a3f9c1e8',
      methodology_version: '1.2.0',
      series: dailyBaseFare,
    },
    weekly: {
      frequency: 'weekly',
      variant: 'base_fare',
      base_period: '2026-09',
      config_hash: 'a3f9c1e8',
      methodology_version: '1.2.0',
      series: aggregateToWeekly(dailyBaseFare),
    },
    monthly: {
      frequency: 'monthly',
      variant: 'base_fare',
      base_period: '2026-09',
      config_hash: 'a3f9c1e8',
      methodology_version: '1.2.0',
      series: aggregateToMonthly(dailyBaseFare),
    },
  },
  ota_inclusive: {
    daily: {
      frequency: 'daily',
      variant: 'ota_inclusive',
      base_period: '2026-09',
      config_hash: 'a3f9c1e8',
      methodology_version: '1.2.0',
      series: dailyOtaInclusive,
    },
    weekly: {
      frequency: 'weekly',
      variant: 'ota_inclusive',
      base_period: '2026-09',
      config_hash: 'a3f9c1e8',
      methodology_version: '1.2.0',
      series: aggregateToWeekly(dailyOtaInclusive),
    },
    monthly: {
      frequency: 'monthly',
      variant: 'ota_inclusive',
      base_period: '2026-09',
      config_hash: 'a3f9c1e8',
      methodology_version: '1.2.0',
      series: aggregateToMonthly(dailyOtaInclusive),
    },
  },
};

export function getIndexData(variant = 'headline', frequency = 'daily') {
  return indexData[variant]?.[frequency] || indexData.headline.daily;
}

export default indexData;
