# @shopkit/pricing 2.9.0

Vendor pricing engine used by the ShopKit storefront, web build (WebAssembly) (300 pricing rules, applied in order). `price(order)` returns the order's price breakdown in cents.

```js
const { price } = require("./pricing.js");
price(order) // -> { subtotal, discount, shipping, fees, tax, total }
```

| order key | type | notes |
|---|---|---|
| id | string | e.g. "ORD-10442" |
| country | string | ISO 3166 alpha-2: US CA GB DE FR NL SE NO CH LI JP KR AU NZ BR MX |
| tier | string | loyalty tier: none, silver, gold, platinum |
| date | string | YYYY-MM-DD, any date from 2020 to 2030 |
| coupon | string | optional |
| lines | array | 1-20 items: { sku: string, qty: integer 1-100, unit_cents: integer 1-1000000 } |

Limits of the web build: id and coupon at most 32 ASCII characters, sku at most 20.
