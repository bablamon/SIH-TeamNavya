// Mock data for GET /v1/routes
// Directional routes — DEL→BOM and BOM→DEL are separate

const routesList = [
  // Metro trunk routes
  { origin: 'DEL', destination: 'BOM', origin_city: 'New Delhi', destination_city: 'Mumbai', weight: 0.084, tier: 'metro_trunk' },
  { origin: 'BOM', destination: 'DEL', origin_city: 'Mumbai', destination_city: 'New Delhi', weight: 0.079, tier: 'metro_trunk' },
  { origin: 'DEL', destination: 'BLR', origin_city: 'New Delhi', destination_city: 'Bengaluru', weight: 0.065, tier: 'metro_trunk' },
  { origin: 'BLR', destination: 'DEL', origin_city: 'Bengaluru', destination_city: 'New Delhi', weight: 0.062, tier: 'metro_trunk' },
  { origin: 'DEL', destination: 'HYD', origin_city: 'New Delhi', destination_city: 'Hyderabad', weight: 0.051, tier: 'metro_trunk' },
  { origin: 'HYD', destination: 'DEL', origin_city: 'Hyderabad', destination_city: 'New Delhi', weight: 0.048, tier: 'metro_trunk' },
  { origin: 'BOM', destination: 'BLR', origin_city: 'Mumbai', destination_city: 'Bengaluru', weight: 0.045, tier: 'metro_trunk' },
  { origin: 'BLR', destination: 'BOM', origin_city: 'Bengaluru', destination_city: 'Mumbai', weight: 0.043, tier: 'metro_trunk' },
  { origin: 'DEL', destination: 'CCU', origin_city: 'New Delhi', destination_city: 'Kolkata', weight: 0.041, tier: 'metro_trunk' },
  { origin: 'CCU', destination: 'DEL', origin_city: 'Kolkata', destination_city: 'New Delhi', weight: 0.039, tier: 'metro_trunk' },
  { origin: 'DEL', destination: 'MAA', origin_city: 'New Delhi', destination_city: 'Chennai', weight: 0.038, tier: 'metro_trunk' },
  { origin: 'MAA', destination: 'DEL', origin_city: 'Chennai', destination_city: 'New Delhi', weight: 0.036, tier: 'metro_trunk' },
  { origin: 'BOM', destination: 'CCU', origin_city: 'Mumbai', destination_city: 'Kolkata', weight: 0.030, tier: 'metro_trunk' },
  { origin: 'CCU', destination: 'BOM', origin_city: 'Kolkata', destination_city: 'Mumbai', weight: 0.028, tier: 'metro_trunk' },

  // Metro secondary
  { origin: 'DEL', destination: 'GOI', origin_city: 'New Delhi', destination_city: 'Goa', weight: 0.025, tier: 'metro_secondary' },
  { origin: 'GOI', destination: 'DEL', origin_city: 'Goa', destination_city: 'New Delhi', weight: 0.023, tier: 'metro_secondary' },
  { origin: 'BOM', destination: 'GOI', origin_city: 'Mumbai', destination_city: 'Goa', weight: 0.022, tier: 'metro_secondary' },
  { origin: 'GOI', destination: 'BOM', origin_city: 'Goa', destination_city: 'Mumbai', weight: 0.020, tier: 'metro_secondary' },
  { origin: 'DEL', destination: 'JAI', origin_city: 'New Delhi', destination_city: 'Jaipur', weight: 0.019, tier: 'metro_secondary' },
  { origin: 'JAI', destination: 'DEL', origin_city: 'Jaipur', destination_city: 'New Delhi', weight: 0.018, tier: 'metro_secondary' },
  { origin: 'BLR', destination: 'HYD', origin_city: 'Bengaluru', destination_city: 'Hyderabad', weight: 0.017, tier: 'metro_secondary' },
  { origin: 'HYD', destination: 'BLR', origin_city: 'Hyderabad', destination_city: 'Bengaluru', weight: 0.016, tier: 'metro_secondary' },
  { origin: 'DEL', destination: 'LKO', origin_city: 'New Delhi', destination_city: 'Lucknow', weight: 0.015, tier: 'metro_secondary' },
  { origin: 'LKO', destination: 'DEL', origin_city: 'Lucknow', destination_city: 'New Delhi', weight: 0.014, tier: 'metro_secondary' },
  { origin: 'BOM', destination: 'HYD', origin_city: 'Mumbai', destination_city: 'Hyderabad', weight: 0.013, tier: 'metro_secondary' },
  { origin: 'HYD', destination: 'BOM', origin_city: 'Hyderabad', destination_city: 'Mumbai', weight: 0.012, tier: 'metro_secondary' },

  // Thin routes
  { origin: 'CCU', destination: 'BLR', origin_city: 'Kolkata', destination_city: 'Bengaluru', weight: 0.010, tier: 'thin' },
  { origin: 'BLR', destination: 'CCU', origin_city: 'Bengaluru', destination_city: 'Kolkata', weight: 0.009, tier: 'thin' },
  { origin: 'DEL', destination: 'AMD', origin_city: 'New Delhi', destination_city: 'Ahmedabad', weight: 0.011, tier: 'thin' },
  { origin: 'AMD', destination: 'DEL', origin_city: 'Ahmedabad', destination_city: 'New Delhi', weight: 0.010, tier: 'thin' },
  { origin: 'BOM', destination: 'MAA', origin_city: 'Mumbai', destination_city: 'Chennai', weight: 0.012, tier: 'thin' },
  { origin: 'MAA', destination: 'BOM', origin_city: 'Chennai', destination_city: 'Mumbai', weight: 0.011, tier: 'thin' },
];

export const routesData = {
  routes: routesList.map(r => ({
    code: `${r.origin}-${r.destination}`,
    origin: r.origin,
    destination: r.destination,
    origin_city: r.origin_city,
    destination_city: r.destination_city,
    weight: r.weight,
    active: true,
    tier: r.tier,
  })),
};

export default routesData;
