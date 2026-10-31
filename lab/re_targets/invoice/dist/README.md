# @northwind/billing 3.2.1

Official Northwind Billing SDK for Node.js. The Billing API accepts invoices as `.nwx` payloads (base64).

```js
const billing = require("./nwsdk.min.js");
const payload = billing.toPayload(invoice);          // base64 .nwx payload
const client = billing.createClient({ apiKey });     // await client.submitInvoice(invoice)
```

## Invoice object
| field | type | notes |
|---|---|---|
| id | string | |
| customer | string | any Unicode |
| currency | string | ISO 4217 code, e.g. "USD" |
| issued | string | YYYY-MM-DD |
| lines | array | at most 1000 items |
| lines[].sku | string | |
| lines[].qty | integer | negative for returned items |
| lines[].unit_cents | integer | >= 0, in minor units (cents) |
| lines[].name | string | optional |
| note | string | optional |
