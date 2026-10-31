"""Run a model on the tasks and save every raw reply.

  python run.py --model openrouter:openai/gpt-6-sol --effort high --trials 3            # API (judges): needs OPENROUTER_API_KEY
  python run.py --model codex-cli:gpt-6-sol --effort high --trials 3                    # how our GPT runs were made (Codex CLI)
  python run.py --model claude-cli:claude-opus-5-5 --effort high --trials 3             # how our Claude runs were made (Claude Code)
  options: --tasks T01,T05   --control (send the text control instead of the diagram)

Replies go to results/<model>__<effort>[__control]/<task>/trial_<k>.json; score them with grade.py.
CLI runs start in a fresh empty temp dir outside any repository, so no project instructions or memory reach the model.
"""
import argparse, base64, json, os, pathlib, re, shutil, subprocess, tempfile, time, urllib.request

HERE = pathlib.Path(__file__).resolve().parent
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def ask(model, effort, prompt, image):
    backend, name = model.split(":", 1)
    if backend == "openrouter":
        content = [{"type": "text", "text": prompt}]
        if image: content.append({"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(image.read_bytes()).decode()}})
        body = {"model": name, "messages": [{"role": "user", "content": content}], "reasoning": {"effort": effort}}
        req = urllib.request.Request("https://openrouter.ai/api/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=1800) as r:
            return json.load(r)["choices"][0]["message"]["content"] or ""
    cwd = pathlib.Path(tempfile.mkdtemp(prefix="diagram_eval_"))
    try:
        if backend == "codex-cli":
            out = cwd / "last.txt"
            subprocess.run([os.environ.get("CODEX_BIN") or shutil.which("codex"), "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only",
                            "-C", str(cwd), "-m", name, "-c", f'model_reasoning_effort="{effort}"', *(["-i", str(image)] if image else []),
                            "-o", str(out), "-"], input=prompt + " Do not run commands.", capture_output=True, text=True, encoding="utf-8",
                           creationflags=NOWIN, timeout=1800)
            return out.read_text(encoding="utf-8") if out.exists() else ""
        if backend == "claude-cli":
            content = [{"type": "text", "text": prompt}]
            if image: content.insert(0, {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(image.read_bytes()).decode()}})
            r = subprocess.run([os.environ.get("CLAUDE_BIN") or shutil.which("claude"), "-p", "--setting-sources", "", "--strict-mcp-config", "--tools", "",
                                "--disable-slash-commands", "--no-session-persistence", "--model", name, "--effort", effort, "--input-format", "stream-json",
                                "--output-format", "stream-json", "--verbose"], input=json.dumps({"type": "user", "message": {"role": "user", "content": content}}) + "\n",
                               capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN, timeout=1800, cwd=cwd)
            for line in reversed(r.stdout.splitlines()):
                try: ev = json.loads(line)
                except ValueError: continue
                if ev.get("type") == "result": return ev.get("result", "")
            return r.stdout[-2000:]
    finally:
        shutil.rmtree(cwd, ignore_errors=True)
    raise ValueError(f"unknown backend {backend!r}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True); ap.add_argument("--effort", default="high"); ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--tasks", default=""); ap.add_argument("--control", action="store_true")
    a = ap.parse_args()
    if (HERE / ".env").exists():
        for line in (HERE / ".env").read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.lstrip().startswith("#"): os.environ.setdefault(*map(str.strip, line.split("=", 1)))
    run = re.sub(r"[^\w.-]+", "_", a.model) + f"__{a.effort}" + ("__control" if a.control else "")
    for d in sorted((HERE / "tasks").iterdir()):
        t = json.loads((d / "task.json").read_text(encoding="utf-8"))
        if a.tasks and t["id"] not in a.tasks.split(","): continue
        if a.control and "control_prompt" not in t: continue
        for k in range(a.trials):
            f = HERE / "results" / run / t["id"] / f"trial_{k}.json"
            if f.exists(): continue  # resumable
            t0 = time.time()
            reply = ask(a.model, a.effort, t["control_prompt"] if a.control else t["prompt"], None if a.control else d / t["image"])
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(json.dumps({"model": a.model, "effort": a.effort, "task": t["id"], "trial": k, "control": a.control,
                                     "date": time.strftime("%Y-%m-%d"), "seconds": round(time.time() - t0), "reply": reply}, indent=1), encoding="utf-8")
            print(run, t["id"], k, f"{time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main()
