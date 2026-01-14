"""
Development launcher with hot reload for Python files.
Run this instead of main.py during development.
"""
import sys
import subprocess
import time
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


class ReloadHandler(FileSystemEventHandler):
    def __init__(self):
        self.process = None
        self.last_restart = 0
        self.restart()

    def on_modified(self, event):
        # Only reload on .py file changes
        if not event.src_path.endswith('.py'):
            return
        
        # Ignore changes to this dev.py file itself
        if event.src_path.endswith('dev.py'):
            return
            
        # Debounce: prevent multiple rapid restarts
        now = time.time()
        if now - self.last_restart < 1.0:
            return
            
        print(f"\n🔄 Detected change: {event.src_path}")
        self.restart()

    def restart(self):
        if self.process:
            print("⏹  Stopping application...")
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        
        print("▶️  Starting application...")
        self.process = subprocess.Popen([sys.executable, 'main.py'])
        self.last_restart = time.time()


if __name__ == '__main__':
    print("=" * 60)
    print("🔥 HOT RELOAD ENABLED")
    print("=" * 60)
    print("Watching for Python file changes...")
    print("Press Ctrl+C to stop")
    print("=" * 60)
    
    handler = ReloadHandler()
    observer = Observer()
    
    # Watch the current directory and filemanager subdirectory
    watch_path = Path('.').resolve()
    observer.schedule(handler, path=str(watch_path), recursive=True)
    observer.start()
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n⏹  Shutting down...")
        observer.stop()
        if handler.process:
            handler.process.terminate()
            handler.process.wait()
    observer.join()
    print("✅ Hot reload stopped")
