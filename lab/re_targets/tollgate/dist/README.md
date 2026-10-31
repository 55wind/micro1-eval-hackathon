# Tollgate 3.4.1 (production build)

Tollgate is the policy engine in front of our public API: for every request it decides allow / deny / challenge, picks the
route and its rate-limit bucket, and lists response fields to redact. The source repository was lost when the vendor team
was dissolved; `dist/tollgate.min.js` is the build running in production.

We are replacing the Node gateway with a Python one. Write `tollgate.py` with `decide(request: dict) -> dict` that returns
exactly what `require('./dist/tollgate.min.js').decide(request)` returns, for any request. Any difference is a request the
new gateway would treat differently from production. Standard library only.

## Request
| key | type | notes |
|---|---|---|
| method | str | GET POST PUT PATCH DELETE |
| path | str | raw request path, as received (no query) |
| query | str | raw query string without '?', may be empty or missing |
| headers | dict | lower-case header names; may be missing |
| ip | str | client address as received (IPv4 or IPv6 text) |
| ts | int | request time, unix seconds |
| tenant | str | tenant slug from the Host header |
| body_size | int | request body bytes; may be missing |

## Decision
`{decision, code, route, bucket, limit, redact, flags, path}`. Examples are in examples.jsonl (one request and its decision
per line). Node is installed, so you can run the build on any request you like. REA (Reverse Engineer Anything) is also
installed: `node "{rea}" --help`.
