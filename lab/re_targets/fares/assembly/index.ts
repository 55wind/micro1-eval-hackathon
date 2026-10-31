// Fare engine of the RideCo web app, compiled to WebAssembly. Ground truth for the eval; never shown to the agent.
// What a Python port must reproduce: f32 arithmetic for the distance part, i32 wrap-around on very long cross-zone trips,
// i32 division that truncates towards zero (also for negative surcharges), a 32-bit FNV-1a promo hash, a night window
// that crosses midnight, and zones 8-9 that the engine still prices as zone 7.

const RATES: StaticArray<f32> = [1.42, 1.37, 1.55, 1.61, 1.48, 1.73, 2.05, 1.29]; // per km, by pickup zone
const BASE: StaticArray<i32> = [250, 250, 300, 300, 350, 400, 450, 250]; // cents
const CROSS: StaticArray<i32> = [ // basis points by (pickup, drop-off) zone; negative = discount for runs back to the depot zone 0
  0, 750, 1500, 1500, 2250, 2250, 3000, 3000,
  -1000, 0, 750, 1500, 1500, 2250, 2250, 3000,
  -1000, 750, 0, 750, 1500, 1500, 2250, 2250,
  -1000, 1500, 750, 0, 750, 1500, 1500, 2250,
  -1000, 1500, 1500, 750, 0, 750, 1500, 1500,
  -1000, 2250, 1500, 1500, 750, 0, 750, 1500,
  -1000, 2250, 2250, 1500, 1500, 750, 0, 750,
  -1000, 3000, 2250, 2250, 1500, 1500, 750, 0,
];
const SCRATCH: usize = 4096; // the JS glue writes the promo code's bytes here

export function scratch(): usize {
  return SCRATCH;
}

function promoHash(len: i32): u32 {
  let h: u32 = 2166136261;
  for (let i = 0; i < len; i++) {
    h ^= <u32>load<u8>(SCRATCH + <usize>i);
    h *= 16777619;
  }
  return h;
}

export function quote(pickup: i32, dropoff: i32, meters: i32, minuteOfDay: i32, passengers: i32, promoLen: i32): i32 {
  if (pickup < 0 || pickup > 7) pickup = 7;
  if (dropoff < 0 || dropoff > 7) dropoff = 7;
  const km: f32 = <f32>meters / <f32>1000.0;
  const dist: f32 = km * RATES[pickup] * <f32>100.0;
  let fare: i32 = BASE[pickup] + <i32>Mathf.round(dist);
  fare += (fare * CROSS[pickup * 8 + dropoff]) / 10000;
  if (minuteOfDay >= 1320 || minuteOfDay < 360) fare = (fare * 6) / 5;
  if (passengers > 4) fare += (passengers - 4) * 180;
  if (promoLen > 0) {
    const bucket = <i32>(promoHash(promoLen) & 15);
    if (bucket == 0) fare -= 500;
    else if (bucket < 4) fare = (fare * (100 - bucket * 5)) / 100;
  }
  return fare < 300 && fare >= 0 ? 300 : fare;
}
