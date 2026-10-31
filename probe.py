"""Send one prompt to several OpenRouter models and save each answer under runs/.

Usage: python probe.py prompt.txt -m <model-id> -m <model-id>
Model ids: https://openrouter.ai/models
"""
import argparse
import json
import os
import pathlib
import sys
import time
import urllib.request


def load_env(path=".env"):
    p = pathlib.Path(path)
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())


def ask(model, prompt, key):
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps({"model": model, "messages": [{"role": "user", "content": prompt}]}).encode(),
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)["choices"][0]["message"]["content"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("prompt_file")
    ap.add_argument("-m", "--model", action="append", required=True)
    args = ap.parse_args()

    load_env()
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("OPENROUTER_API_KEY is not set (copy .env.example to .env)")

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    prompt = pathlib.Path(args.prompt_file).read_text(encoding="utf-8")
    out_dir = pathlib.Path("runs") / time.strftime("%Y%m%d-%H%M%S")
    out_dir.mkdir(parents=True)

    for model in args.model:
        try:
            answer = ask(model, prompt, key)
        except Exception as e:
            answer = f"ERROR: {e}"
        (out_dir / (model.replace("/", "__") + ".md")).write_text(answer, encoding="utf-8")
        print(f"## {model}\n{answer}\n")
    print(f"saved to {out_dir}")


if __name__ == "__main__":
    main()
