# RideCo fare engine (web build)

`fares.wasm` is the fare engine the RideCo web app runs in the browser; `fares.js` is its loader.
`quoteTrip(trip)` returns the fare in cents (an integer).

| trip key | type | notes |
|---|---|---|
| pickup_zone | integer | 0-9 (zones 8 and 9 opened in 2026) |
| dropoff_zone | integer | 0-9 |
| meters | integer | 0 to 20,000,000 |
| minute_of_day | integer | 0-1439, local time |
| passengers | integer | 1-8 |
| promo | string | optional; A-Z and 0-9, at most 12 characters |
