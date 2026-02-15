# Source system bashrc if it exists
if [ -f ~/.bashrc ]; then
    source ~/.bashrc
fi

# Auto-activate virtual environment
if [ -f .venv/bin/activate ]; then
    source .venv/bin/activate
fi
