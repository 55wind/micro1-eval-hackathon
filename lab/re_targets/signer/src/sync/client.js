// Sync client: queues local changes and pushes them to the Ledgerly API with signed requests.
const { signRequest } = require("./signer");

const API = "https://api.ledgerly.example/v2";

class SyncClient {
  constructor({ keyId, secret, deviceId, workspace }) {
    Object.assign(this, { keyId, secret, deviceId, workspace });
    this.queue = [];
  }

  enqueue(change) {
    this.queue.push({ ...change, queuedAt: Date.now() });
  }

  buildRequest(method, path, body) {
    const headers = { "Content-Type": "application/json", "X-Ledgerly-Device": this.deviceId, "X-Ledgerly-Workspace": this.workspace,
      "User-Agent": "Ledgerly/4.7.2 (Electron)" };
    const signed = signRequest({ method, url: API + path, headers, body, timestamp: Date.now(), keyId: this.keyId, secret: this.secret });
    return { method, url: API + path, headers: { ...headers, ...signed }, body };
  }

  async flush() {
    while (this.queue.length) {
      const batch = this.queue.splice(0, 50);
      const req = this.buildRequest("POST", "/changes", JSON.stringify({ changes: batch }));
      const res = await fetch(req.url, { method: req.method, headers: req.headers, body: req.body });
      if (!res.ok) {
        this.queue.unshift(...batch);
        throw new Error(`sync failed: ${res.status}`);
      }
    }
  }
}

module.exports = { SyncClient };
