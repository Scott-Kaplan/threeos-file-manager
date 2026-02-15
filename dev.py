"""Development launcher with hot reload for Python files.

Run this instead of main.py during development.

Notes:
- On Windows, GUI processes can be stubborn to terminate; use `taskkill /T /F` on the
    tracked PID to avoid leaving orphaned windows around.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

# Suppress harmless GTK module loading warnings
os.environ['GTK_MODULES'] = ''

import psutil
from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer
 

class ReloadHandler(FileSystemEventHandler):
    def __init__(self):
        self.process = None
        self.last_restart = 0
        self.restart()

    def on_modified(self, event):
        # Only reload on .py file changes
        if not event.src_path.endswith(".py"):
            return

        # Ignore changes to this dev.py file itself
        if event.src_path.endswith("dev.py"):
            return

        # Debounce: prevent multiple rapid restarts
        now = time.time()
        if now - self.last_restart < 1.0:
            return

        print(f"\n🔄 Detected change: {event.src_path}")
        self.restart()

    def restart(self):
        if self.process and self.process.poll() is None:
            print("⏹  Stopping application...")
            pid = self.process.pid

            try:
                if sys.platform == "win32":
                    # Most reliable on Windows: kill process tree by PID.
                    subprocess.run(
                        ["taskkill", "/PID", str(pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
                else:
                    # Non-Windows: try terminate, then kill.
                    self.process.terminate()

                # Give it a moment to exit.
                try:
                    self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    try:
                        self.process.kill()
                    except Exception:
                        pass
            except Exception as e:
                print(f"⚠️  Warning during shutdown: {e}")

            # Safety net: if anything with our hot-reload marker is still around, kill it.
            try:
                for proc in psutil.process_iter(["pid", "cmdline"]):
                    cmdline = proc.info.get("cmdline") or []
                    if "--hotreload-child" in cmdline:
                        try:
                            proc.kill()
                        except (psutil.NoSuchProcess, psutil.AccessDenied):
                            pass
            except Exception:
                pass

            self.process = None

        # Small delay to let the OS release resources/window handles.
        time.sleep(0.25)

        print("▶️  Starting application...")
        cmd = [sys.executable, "main.py", "--hotreload-child"]
        if sys.platform == "win32":
            self.process = subprocess.Popen(
                cmd,
                creationflags=subprocess.CREATE_NEW_PROCESS_GROUP,
            )
        else:
            self.process = subprocess.Popen(cmd)

        self.last_restart = time.time()


if __name__ == "__main__":
    print("=" * 60)
    print("🔥 HOT RELOAD ENABLED")
    print("=" * 60)
    print("Watching for Python file changes...")
    print("Press Ctrl+C to stop")
    print("=" * 60)

    handler = ReloadHandler()
    observer = Observer()

    # Watch the current directory and filemanager subdirectory
    watch_path = Path(".").resolve()
    observer.schedule(handler, path=str(watch_path), recursive=True)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n⏹  Shutting down...")
        observer.stop()
        # Best-effort: reuse restart() shutdown logic without launching a new instance.
        if handler.process and handler.process.poll() is None:
            try:
                if sys.platform == "win32":
                    subprocess.run(
                        ["taskkill", "/PID", str(handler.process.pid), "/T", "/F"],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
                else:
                    handler.process.terminate()
                    handler.process.wait(timeout=2)
            except Exception:
                pass
    observer.join()
    print("✅ Hot reload stopped")
