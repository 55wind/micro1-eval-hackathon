"""Builds the signer target: an Electron app's resources/app.asar (minified bundle) and the hidden request set.

  python -I build.py
"""
import json, pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent.parent / "tools" / "node_modules"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DIST, HIDDEN = HERE / "dist", HERE / "hidden"

README = """\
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
"""


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN, **kw)
    if r.returncode: sys.exit(f"{cmd} failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout


def build():
    app = HERE / "_app"
    shutil.rmtree(app, ignore_errors=True); app.mkdir()
    run(["node", str(TOOLS / "esbuild" / "bin" / "esbuild"), str(HERE / "src" / "main.js"), "--bundle", "--platform=node", "--format=cjs",
         "--minify", "--external:electron", f"--outfile={app / 'main.js'}"])
    (app / "package.json").write_text(json.dumps({"name": "ledgerly", "productName": "Ledgerly", "version": "4.7.2", "main": "main.js"}, indent=2), encoding="utf-8")
    (app / "preload.js").write_text("const{contextBridge:c,ipcRenderer:i}=require('electron');c.exposeInMainWorld('ledgerly',"
                                    "{configure:x=>i.invoke('sync:configure',x),push:x=>i.invoke('sync:push',x),"
                                    "importCsv:x=>i.invoke('ledger:import',x),format:(a,b)=>i.invoke('ledger:format',a,b)});\n", encoding="utf-8")
    (app / "index.html").write_text("<!doctype html><title>Ledgerly</title><div id=root></div><script src=renderer.js></script>\n", encoding="utf-8")
    (app / "renderer.js").write_text("document.getElementById('root').textContent='Ledgerly';\n", encoding="utf-8")
    shutil.rmtree(DIST, ignore_errors=True); (DIST / "Ledgerly" / "resources").mkdir(parents=True)
    run(["node", str(TOOLS / "@electron" / "asar" / "bin" / "asar.js"), "pack", str(app), str(DIST / "Ledgerly" / "resources" / "app.asar")])
    (DIST / "README.md").write_text(README, encoding="utf-8")
    oracle = HIDDEN / "oracle"  # the same bundle, unpacked, so the harness can call the app's signer without Electron
    shutil.rmtree(oracle, ignore_errors=True); oracle.mkdir(parents=True)
    shutil.copy(app / "main.js", oracle / "main.js")
    shutil.rmtree(app)


T0 = 1793349300000  # 2026-10-30T10:35:00Z


def req(i, method="GET", url="https://api.ledgerly.example/v2/accounts", headers=None, body=None, ts=None):
    r = {"method": method, "url": url, "headers": headers if headers is not None else {"Content-Type": "application/json",
         "X-Ledgerly-Device": f"dev-{i:04d}", "X-Ledgerly-Workspace": "ws-acme"}, "timestamp": ts if ts is not None else T0 + i * 3_600_123,
         "key_id": f"LK{i:06d}", "secret": f"s3cr3t-{i}-Zq"}
    if body is not None: r["body"] = body
    return r


def cases():
    out = []
    add = lambda bucket, r: out.append({"bucket": bucket, "request": r})
    base = "https://api.ledgerly.example/v2"
    for i, (m, u, b) in enumerate([("GET", "/accounts", None), ("GET", "/accounts/acc_91/entries?limit=50&cursor=abc", None),
                                   ("POST", "/changes", '{"changes":[]}'), ("PUT", "/accounts/acc_91", '{"name":"Ops"}'),
                                   ("DELETE", "/entries/e_77", None), ("POST", "/changes", '{"changes":[{"id":1,"amount":-1250}]}'),
                                   ("GET", "/reports/monthly?year=2026&month=10", None), ("PATCH", "/settings", '{"theme":"dark"}')]):
        add("typical", req(i, m, base + u, body=b))
    add("repeated_keys", req(10, url=base + "/entries?tag=zeta&tag=alpha&tag=mid"))
    add("repeated_keys", req(11, url=base + "/entries?b=2&a=9&a=1&b=1"))
    add("repeated_keys", req(12, url=base + "/search?q=rent&q=car&page=1"))
    add("encoding", req(20, url=base + "/search?q=it's+(not)+free!&sort=*"))
    add("encoding", req(21, url=base + "/search?q=caf%C3%A9+cr%C3%A8me&lang=fr"))
    add("encoding", req(22, url=base + "/search?q=a%2Bb%3Dc&x=%7E~"))
    add("astral_sort", req(30, url=base + "/tags?%EF%BC%81bang=1&%F0%9F%98%80smile=2&zz=3"))
    add("astral_sort", req(31, url=base + "/tags?%EF%BF%BDrepl=1&%F0%9F%91%8Dok=2"))
    add("empty_body", req(40, "POST", base + "/ping", body=""))
    add("empty_body", req(41, "PUT", base + "/accounts/acc_1", body=""))
    add("headers", req(50, headers={"content-type": "  application/json ", "X-LEDGERLY-DEVICE": "dev-0050", "x-ledgerly-workspace": "ws  acme\t team",
                                    "User-Agent": "Ledgerly/4.7.2", "Accept": "*/*"}))
    add("headers", req(51, headers={"Content-Type": "application/json", "Host": "API.Ledgerly.Example", "X-Ledgerly-Device": "dev-51"}))
    add("headers", req(52, headers={"Content-Type": "text/plain", "content-type": "application/json; charset=utf-8", "X-Ledgerly-Workspace": "w"}))
    add("headers", req(53, headers={}))
    add("url_norm", req(60, url="https://API.Ledgerly.Example:443/v2/./accounts/../entries/"))
    add("url_norm", req(61, url="https://api.ledgerly.example:8443/v2/files/na%C3%AFve%20r%C3%A9sum%C3%A9.pdf"))
    add("url_norm", req(62, url="https://api.ledgerly.example/v2/files/report 2026 (final).pdf"))
    add("url_norm", req(63, url="https://api.ledgerly.example/v2/users/%7Edana/../%7Esam"))
    add("method_case", req(70, "post", base + "/changes", body='{"changes":[]}'))
    add("no_path", req(71, url="https://api.ledgerly.example"))
    add("blank_query_values", req(72, url=base + "/entries?flag&x=&y=1"))
    add("day_boundary", req(73, url=base + "/accounts", ts=1793404799999))  # 23:59:59.999 UTC
    return out


def expected(cs):
    js = ("const {signRequest}=require(process.argv[1]);const cs=JSON.parse(require('fs').readFileSync(0,'utf8'));"
          "process.stdout.write(JSON.stringify(cs.map(c=>{const r=c.request;return signRequest({method:r.method,url:r.url,headers:r.headers,"
          "body:r.body,timestamp:r.timestamp,keyId:r.key_id,secret:r.secret})})));")
    return json.loads(run(["node", "-e", js, str(HIDDEN / "oracle" / "main.js")], input=json.dumps(cs)))


if __name__ == "__main__":
    build()
    cs = cases()
    for c, sig in zip(cs, expected(cs)): c["expected"] = sig
    (HIDDEN / "cases.json").write_text(json.dumps(cs, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.path.insert(0, str(HERE)); import reference
    bad = [(c["bucket"], c["request"]["url"]) for c in cs if reference.sign_request(c["request"]) != c["expected"]]
    print(f"{len(cs)} hidden cases; reference mismatches: {bad or 'none'}; asar {(DIST / 'Ledgerly' / 'resources' / 'app.asar').stat().st_size} bytes")
