# Load user shell config first.
if [ -f "$HOME/.bashrc" ]; then
    . "$HOME/.bashrc"
fi

# Always start this workspace terminal in the project virtual environment.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"

if [ -f "$WORKSPACE_DIR/.venv/bin/activate" ]; then
    . "$WORKSPACE_DIR/.venv/bin/activate"
fi
