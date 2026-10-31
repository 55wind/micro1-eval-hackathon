// Northwind Billing SDK: the public surface. Most of it is ordinary SDK plumbing around the payload encoder.
const { encodeInvoice } = require("./format");
const { Client } = require("./client");
const { validateInvoice } = require("./validate");

function toPayload(invoice) {
  validateInvoice(invoice);
  return Buffer.from(encodeInvoice(invoice)).toString("base64");
}

function createClient(options) {
  return new Client({ ...options, encode: toPayload });
}

module.exports = { toPayload, createClient, version: "3.2.1" };
