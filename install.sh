#!/usr/bin/env bash
# macOS and Linux installer: gets uv and a private Python, then setup.py does the rest. Extra arguments go to setup.py.
set -e
here="$(cd "$(dirname "$0")" && pwd)"
data="${RSS_DATA:-$HOME/.roblox-story-shorts}"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:$PATH" PYTHONUTF8=1
if ! command -v uv >/dev/null; then
  echo "Installing uv (Python manager)"
  if command -v curl >/dev/null; then curl -LsSf https://astral.sh/uv/install.sh | sh; else wget -qO- https://astral.sh/uv/install.sh | sh; fi
  command -v uv >/dev/null || { echo "INSTALL FAILED: uv could not be installed. See https://docs.astral.sh/uv/"; exit 1; }
fi
if [ "$(uname)" = Linux ] && ! ldconfig -p 2>/dev/null | grep -q 'libEGL.so.1'; then
  s=""; [ "$(id -u)" = 0 ] || s="sudo -n"
  command -v apt-get >/dev/null && { $s apt-get update -qq && $s apt-get install -y -qq libegl1 libgl1 libgl1-mesa-dri; } || echo "Note: libEGL is missing and could not be installed automatically"
fi
py="$data/env/bin/python"
"$py" -c pass 2>/dev/null || uv venv --clear --managed-python --python 3.12 "$data/env"
exec "$py" "$here/setup.py" "$@"
