// HTTP plumbing (never called by the eval: no network access).
const DEFAULTS = { baseUrl: "https://billing.northwind.example/v3", timeoutMs: 8000, retries: 3 };

function sleep(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

function backoff(attempt) {
  return Math.min(4000, 250 * 2 ** attempt) + Math.floor(Math.random() * 100);
}

class Client {
  constructor(options) {
    this.options = { ...DEFAULTS, ...options };
    if (!this.options.apiKey) throw new Error("apiKey is required");
  }

  headers(extra) {
    return { authorization: `Bearer ${this.options.apiKey}`, "content-type": "application/x-nwx", "user-agent": "northwind-billing-js/3.2.1", ...extra };
  }

  async request(path, body) {
    let last;
    for (let attempt = 0; attempt <= this.options.retries; attempt++) {
      try {
        const res = await fetch(this.options.baseUrl + path, { method: "POST", headers: this.headers(), body, signal: AbortSignal.timeout(this.options.timeoutMs) });
        if (res.status === 429 || res.status >= 500) throw new Error(`retryable status ${res.status}`);
        if (!res.ok) throw new Error(`request failed with status ${res.status}`);
        return await res.json();
      } catch (e) {
        last = e;
        await sleep(backoff(attempt));
      }
    }
    throw last;
  }

  async submitInvoice(invoice) {
    return this.request("/invoices", this.options.encode(invoice));
  }
}

module.exports = { Client };
