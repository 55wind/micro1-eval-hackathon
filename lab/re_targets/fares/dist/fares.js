// RideCo fare engine loader, as shipped with the web app.
const fs = require("fs");
const path = require("path");

let engine = null;

function load() {
  if (!engine) {
    const bytes = fs.readFileSync(path.join(__dirname, "fares.wasm"));
    engine = new WebAssembly.Instance(new WebAssembly.Module(bytes), { env: { abort() { throw new Error("fare engine abort"); } } }).exports;
  }
  return engine;
}

function quoteTrip(trip) {
  const e = load();
  const code = Buffer.from(trip.promo || "", "utf8");
  new Uint8Array(e.memory.buffer).set(code, e.scratch());
  return e.quote(trip.pickup_zone, trip.dropoff_zone, trip.meters, trip.minute_of_day, trip.passengers, code.length);
}

module.exports = { quoteTrip };
