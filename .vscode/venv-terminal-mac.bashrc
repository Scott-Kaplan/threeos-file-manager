# Load user shell config first.
if [ -f "$HOME/.bashrc" ]; then
    . "$HOME/.bashrc"
fi

__vscode_git_branch() {
    local branch_name
    branch_name="$(git rev-parse --abbrev-ref HEAD 2>/dev/null)" || return
    [ "$branch_name" = "HEAD" ] && return
    printf " (%s)" "$branch_name"
}

PS1='\[\e[1;32m\]\u@\h\[\e[0m\]:\[\e[1;34m\]\w\[\e[0m\]\[\e[1;36m\]$(__vscode_git_branch)\[\e[0m\]\$ '

# Always start this workspace terminal in the project virtual environment.
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$(cd -- "$SCRIPT_DIR/.." && pwd)"

if [ -f "$WORKSPACE_DIR/.venv/bin/activate" ]; then
    . "$WORKSPACE_DIR/.venv/bin/activate"
fi
