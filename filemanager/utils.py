import os, sys, subprocess


def resource_path(relative_path: str) -> str:
    """Get absolute path to resource, works for dev and PyInstaller exe."""
    if hasattr(sys, "_MEIPASS"):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def open_file(path: str):
    """Cross-platform file opener."""
    if sys.platform.startswith("win"):
        os.startfile(path)
    elif sys.platform.startswith("darwin"):
        subprocess.run(["open", path])
    else:  # Linux
        subprocess.run(["xdg-open", path])
