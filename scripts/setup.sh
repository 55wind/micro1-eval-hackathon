#!/usr/bin/env bash
# Set up a fresh Linux/macOS machine (e.g. a Claude Code cloud session) to run the labs.
#   bash scripts/setup.sh
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m pip install -q -r requirements.txt
(cd lab/tools && npm ci --silent)   # esbuild, javascript-obfuscator, assemblyscript, @electron/asar, rea-agents (pinned by package-lock.json)

# WABT 1.0.42 (only the WASM reverse-engineering targets need it; REA finds it through REA_WABT_BIN_DIRECTORY)
if [ ! -x lab/tools/wabt/bin/wasm2wat ]; then
  os=$(uname -s | tr '[:upper:]' '[:lower:]'); [ "$os" = darwin ] && os=macos || os=ubuntu-20.04
  curl -sSL "https://github.com/WebAssembly/wabt/releases/download/1.0.42/wabt-1.0.42-${os}.tar.gz" | tar -xz -C lab/tools
  mv lab/tools/wabt-1.0.42 lab/tools/wabt
fi

# Subject-model CLIs. The labs call `claude -p` and `codex exec`; both need their own credentials in this environment
# (ANTHROPIC_API_KEY for claude, `codex login --with-api-key` with OPENAI_API_KEY for codex). Override paths with
# CLAUDE_BIN / CODEX_BIN if they are not on PATH.
command -v claude >/dev/null || echo "note: claude CLI not on PATH (npm i -g @anthropic-ai/claude-code)"
command -v codex >/dev/null || echo "note: codex CLI not on PATH (npm i -g @openai/codex)"

python3 lab/opslab.py selftest && python3 lab/credlab.py selftest && python3 lab/oncalllab.py selftest >/dev/null && echo "setup ok"
