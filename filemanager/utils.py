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
        env = os.environ.copy()
        if getattr(sys, "frozen", False):
            original_library_path = env.pop("LD_LIBRARY_PATH_ORIG", None)
            if original_library_path is None:
                env.pop("LD_LIBRARY_PATH", None)
            else:
                env["LD_LIBRARY_PATH"] = original_library_path
        subprocess.Popen(["xdg-open", path], env=env)
