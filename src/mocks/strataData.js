// Mock data for GET /v1/index/strata
// Per-route elementary indices for heatmap and elasticity curve

import { routesData } from './routesData';

const advanceWindows = [1, 7, 15, 30, 45];
const months = ['2026-04', '2026-05', '2026-06', '2026-07', '2026-08', '2026-09'];

// Generate heatmap data: route × month → index change
function generateHeatmapData() {
  const data = {};

  routesData.routes.forEach(route => {
    data[route.code] = {};
    let prevValue = 100;

    months.forEach((month, mi) => {
      // Some thin routes have missing data
      if (route.tier === 'thin' && Math.random() < 0.2) {
        data[route.code][month] = { missing: true };
        return;
      }

      const change = (Math.random() - 0.48) * 6; // -3 to +3 range mostly
      const value = prevValue + change;
      prevValue = value;

      data[route.code][month] = {
        missing: false,
        index_value: +value.toFixed(2),
        change_pct: +change.toFixed(2),
        n_quotes: route.tier === 'metro_trunk'
          ? 800 + Math.floor(Math.random() * 400)
          : route.tier === 'metro_secondary'
            ? 200 + Math.floor(Math.random() * 200)
            : 40 + Math.floor(Math.random() * 60),
      };
    });
  });

  return data;
}

// Generate elasticity data: route → 5 advance windows → fare in INR
function generateElasticityData() {
  const data = {};

  routesData.routes.forEach(route => {
    const baseFare = route.tier === 'metro_trunk'
      ? 7000 + Math.random() * 3000
      : route.tier === 'metro_secondary'
        ? 5500 + Math.random() * 2500
        : 4000 + Math.random() * 2000;

    data[route.code] = advanceWindows.map(window => {
      // Fares decrease as booking window increases, steeply between T+1 and T+7
      let discount;
      switch (window) {
        case 1: discount = 0; break;
        case 7: discount = 0.18 + Math.random() * 0.08; break;
        case 15: discount = 0.25 + Math.random() * 0.08; break;
        case 30: discount = 0.30 + Math.random() * 0.08; break;
        case 45: discount = 0.33 + Math.random() * 0.08; break;
        default: discount = 0;
      }

      const fare = baseFare * (1 - discount);
      const nQuotes = route.tier === 'metro_trunk'
        ? 150 + Math.floor(Math.random() * 100)
        : route.tier === 'metro_secondary'
          ? 60 + Math.floor(Math.random() * 50)
          : 15 + Math.floor(Math.random() * 20);

      return {
        advance_window: window,
        advance_label: `T+${window}`,
        fare_inr: +fare.toFixed(0),
        n_quotes: nQuotes,
        imputed: Math.random() < 0.05,
      };
    });
  });

  return data;
}

export const heatmapData = generateHeatmapData();
export const elasticityData = generateElasticityData();
export const heatmapMonths = months;

export default { heatmapData, elasticityData, heatmapMonths };
