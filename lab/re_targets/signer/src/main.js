// Electron main process of the Ledgerly desktop app (the eval never launches it).
const path = require("path");
const { SyncClient } = require("./sync/client");
const { signRequest } = require("./sync/signer");
const { formatMoney, parseCsv } = require("./ui/ledger");

let electron = null;
try {
  electron = require("electron");
} catch (e) {
  electron = null; // not running under Electron
}

let client = null;

function createWindow() {
  const win = new electron.BrowserWindow({ width: 1280, height: 820, webPreferences: { preload: path.join(__dirname, "preload.js"), contextIsolation: true } });
  win.loadFile(path.join(__dirname, "index.html"));
  return win;
}

function registerIpc() {
  electron.ipcMain.handle("sync:configure", (_e, cfg) => {
    client = new SyncClient(cfg);
    return true;
  });
  electron.ipcMain.handle("sync:push", async (_e, change) => {
    client.enqueue(change);
    await client.flush();
    return client.queue.length;
  });
  electron.ipcMain.handle("ledger:import", (_e, text) => parseCsv(text));
  electron.ipcMain.handle("ledger:format", (_e, cents, currency) => formatMoney(cents, currency));
}

if (electron && electron.app) {
  electron.app.whenReady().then(() => {
    registerIpc();
    createWindow();
  });
  electron.app.on("window-all-closed", () => electron.app.quit());
}

module.exports = { SyncClient, signRequest }; // exported for the app's own integration tests
