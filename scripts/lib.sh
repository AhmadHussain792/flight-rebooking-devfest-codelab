# Shared helpers for the top-level scripts. Source it; don't run it.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT" || exit 1
export PATH="$HOME/.local/bin:$PATH"   # where the uv installer puts uv
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"
export UV_NO_PROGRESS=1 PYTHONUTF8=1 PYTHONIOENCODING=utf-8

ok()   { printf '\033[32m✅ %s\033[0m\n' "$*"; }
bad()  { printf '\033[31m❌ %s\033[0m\n' "$*"; }
info() { printf '   %s\n' "$*"; }
step() { printf '\n\033[1m%s\033[0m\n' "$*"; }

# Read one value from .env without running it.
env_get() { [ -f .env ] && sed -n "s/^$1=//p" .env | tail -1; }

# Stop whatever listens on a TCP port (the server on 8080, adk web on 8000).
stop_port() {
  if command -v fuser >/dev/null 2>&1; then fuser -k "$1/tcp" >/dev/null 2>&1
  elif command -v lsof >/dev/null 2>&1; then lsof -ti "tcp:$1" | xargs -r kill
  fi
  for _ in 1 2 3 4 5 6 7 8 9 10; do port_busy "$1" || break; sleep 0.5; done   # wait until it is free
  return 0
}

port_busy() { (exec 3<>"/dev/tcp/127.0.0.1/$1") 2>/dev/null; }
