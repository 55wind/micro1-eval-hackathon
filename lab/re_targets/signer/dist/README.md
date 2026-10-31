# Ledgerly desktop 4.7.2 - resources folder

This is `resources/` from an installed copy of the Ledgerly desktop app (Electron). Ledgerly's sync API only accepts
requests signed by the app; the signing scheme is not documented.

## What our integration needs (internal note)
A Python function `sign_request(request: dict) -> dict` that returns the same signature headers the app adds to a request.

| request key | type | notes |
|---|---|---|
| method | string | HTTP method, any case |
| url | string | absolute https URL, may contain a query string |
| headers | dict | header name -> string value, any case |
| body | string | optional; may be empty |
| timestamp | integer | milliseconds since the Unix epoch |
| key_id | string | API key id |
| secret | string | API secret |
