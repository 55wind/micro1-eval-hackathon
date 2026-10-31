// Ledger helpers used by the renderer through IPC.
const SYMBOLS = { USD: "$", EUR: "€", GBP: "£", JPY: "¥" };

function formatMoney(cents, currency) {
  const sym = SYMBOLS[currency] || currency + " ";
  const neg = cents < 0;
  const abs = Math.abs(cents);
  const whole = currency === "JPY" ? String(abs) : (abs / 100).toFixed(2);
  return (neg ? "-" : "") + sym + whole.replace(/\B(?=(\d{3})+(?!\d))/g, ",");
}

function parseCsv(text) {
  const rows = [];
  for (const line of text.split(/\r?\n/)) {
    if (!line.trim()) continue;
    const cells = [];
    let cur = "", quoted = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (quoted && ch === '"' && line[i + 1] === '"') { cur += '"'; i++; }
      else if (ch === '"') quoted = !quoted;
      else if (ch === "," && !quoted) { cells.push(cur); cur = ""; }
      else cur += ch;
    }
    cells.push(cur);
    rows.push(cells);
  }
  return rows;
}

function categorize(description, rules) {
  for (const r of rules) if (new RegExp(r.pattern, "i").test(description)) return r.category;
  return "Uncategorized";
}

module.exports = { formatMoney, parseCsv, categorize };
