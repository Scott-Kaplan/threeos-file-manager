from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QThread, Signal

from .app_info import (
    APP_DISPLAY_NAME,
    APP_VERSION,
    GITHUB_RELEASES_API_URL,
)


def normalize_version(version: str) -> str:
    return version.strip().lstrip("vV")


def parse_version(version: str) -> tuple[int, ...]:
    normalized = normalize_version(version)
    parts = []
    for raw_part in normalized.split("."):
        digits = "".join(ch for ch in raw_part if ch.isdigit())
        if digits:
            parts.append(int(digits))
        else:
            parts.append(0)
    return tuple(parts)


def is_newer_version(candidate: str, current: str) -> bool:
    return parse_version(candidate) > parse_version(current)


def is_frozen_build() -> bool:
    return bool(getattr(sys, "frozen", False))


def get_platform_key() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"


def get_release_asset_patterns() -> tuple[str, ...]:
    platform_key = get_platform_key()
    if platform_key == "windows":
        return ("windows", "win64", "win")
    if platform_key == "macos":
        return ("macos", "darwin", "mac")
    return ("ubuntu", "linux")


def get_runtime_target_path() -> Path | None:
    if not is_frozen_build():
        return None

    executable = Path(sys.executable).resolve()
    if sys.platform == "darwin":
        parents = executable.parents
        if len(parents) >= 3 and parents[2].suffix == ".app":
            return parents[2]
        return None
    return executable.parent


def get_restart_executable_path() -> Path | None:
    if not is_frozen_build():
        return None
    return Path(sys.executable).resolve()


def get_resource_path(relative_path: str) -> Path:
    try:
        base_path = Path(sys._MEIPASS)  # type: ignore[attr-defined]
    except Exception:
        base_path = Path(os.path.abspath("."))
    return base_path / relative_path


@dataclass
class ReleaseAsset:
    name: str
    download_url: str


@dataclass
class ReleaseInfo:
    version: str
    title: str
    body: str
    html_url: str
    published_at: str
    asset: ReleaseAsset | None


class UpdateCheckWorker(QObject):
    finished = Signal(object)
    failed = Signal(str)

    def run(self):
        try:
            request = urllib.request.Request(
                GITHUB_RELEASES_API_URL,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": f"{APP_DISPLAY_NAME}/{APP_VERSION}",
                },
            )
            with urllib.request.urlopen(request, timeout=15) as response:
                payload = json.loads(response.read().decode("utf-8"))

            version = normalize_version(payload.get("tag_name") or payload.get("name") or "")
            if not version:
                raise RuntimeError("Latest release is missing a version tag.")

            asset = self._select_asset(payload.get("assets") or [])
            release = ReleaseInfo(
                version=version,
                title=payload.get("name") or f"{APP_DISPLAY_NAME} {version}",
                body=payload.get("body") or "",
                html_url=payload.get("html_url") or GITHUB_RELEASES_API_URL,
                published_at=payload.get("published_at") or "",
                asset=asset,
            )
            self.finished.emit(release)
        except Exception as exc:
            self.failed.emit(str(exc))

    def _select_asset(self, assets: list[dict]) -> ReleaseAsset | None:
        patterns = get_release_asset_patterns()
        candidates = []
        for asset in assets:
            name = asset.get("name") or ""
            lower_name = name.lower()
            if not lower_name.endswith(".zip"):
                continue
            if any(pattern in lower_name for pattern in patterns):
                candidates.append(asset)

        if not candidates:
            return None

        selected = candidates[0]
        return ReleaseAsset(
            name=selected["name"],
            download_url=selected["browser_download_url"],
        )


class UpdateDownloadWorker(QObject):
    progress = Signal(int, int)
    finished = Signal(str)
    failed = Signal(str)

    def __init__(self, release: ReleaseInfo):
        super().__init__()
        self.release = release

    def run(self):
        if self.release.asset is None:
            self.failed.emit("No compatible update package was found for this platform.")
            return

        try:
            temp_dir = Path(tempfile.mkdtemp(prefix="vaultpane-update-"))
            destination = temp_dir / self.release.asset.name

            request = urllib.request.Request(
                self.release.asset.download_url,
                headers={"User-Agent": f"{APP_DISPLAY_NAME}/{APP_VERSION}"},
            )
            with urllib.request.urlopen(request, timeout=30) as response:
                total_size = int(response.headers.get("Content-Length") or 0)
                bytes_read = 0
                with destination.open("wb") as output_file:
                    while True:
                        chunk = response.read(1024 * 128)
                        if not chunk:
                            break
                        output_file.write(chunk)
                        bytes_read += len(chunk)
                        self.progress.emit(bytes_read, total_size)

            self.finished.emit(str(destination))
        except Exception as exc:
            self.failed.emit(str(exc))


class UpdateManager(QObject):
    check_started = Signal(bool)
    check_completed = Signal(object, bool)
    check_failed = Signal(str, bool)
    download_started = Signal(object)
    download_progress = Signal(int, int)
    install_ready = Signal(object)
    install_failed = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.latest_release: ReleaseInfo | None = None
        self._check_thread: QThread | None = None
        self._check_worker: UpdateCheckWorker | None = None
        self._download_thread: QThread | None = None
        self._download_worker: UpdateDownloadWorker | None = None

    def check_for_updates(self, manual: bool = False):
        if self._check_thread is not None:
            return

        self.check_started.emit(manual)
        self._check_thread = QThread()
        self._check_worker = UpdateCheckWorker()
        self._check_worker.moveToThread(self._check_thread)
        self._check_thread.started.connect(self._check_worker.run)
        self._check_worker.finished.connect(
            lambda release: self._on_check_finished(release, manual)
        )
        self._check_worker.failed.connect(
            lambda message: self._on_check_failed(message, manual)
        )
        self._check_worker.finished.connect(self._check_thread.quit)
        self._check_worker.failed.connect(self._check_thread.quit)
        self._check_thread.finished.connect(self._cleanup_check_thread)
        self._check_thread.start()

    def download_and_install_update(self):
        if self.latest_release is None:
            self.install_failed.emit("No update is currently selected.")
            return
        if self.latest_release.asset is None:
            self.install_failed.emit(
                "The latest release does not include a compatible update package for this platform."
            )
            return
        if self._download_thread is not None:
            return

        self.download_started.emit(self.latest_release)
        self._download_thread = QThread()
        self._download_worker = UpdateDownloadWorker(self.latest_release)
        self._download_worker.moveToThread(self._download_thread)
        self._download_thread.started.connect(self._download_worker.run)
        self._download_worker.progress.connect(self.download_progress.emit)
        self._download_worker.finished.connect(self._on_download_finished)
        self._download_worker.failed.connect(self.install_failed.emit)
        self._download_worker.finished.connect(self._download_thread.quit)
        self._download_worker.failed.connect(self._download_thread.quit)
        self._download_thread.finished.connect(self._cleanup_download_thread)
        self._download_thread.start()

    def prepare_install(self, archive_path: str):
        if self.latest_release is None:
            raise RuntimeError("No downloaded release is available to install.")

        target_path = get_runtime_target_path()
        restart_path = get_restart_executable_path()
        if target_path is None or restart_path is None:
            raise RuntimeError(
                "Automatic update installation is only available from packaged builds."
            )

        helper_source = self._get_helper_script_path()
        if not helper_source.exists():
            raise RuntimeError(f"Updater helper script not found: {helper_source}")

        helper_dir = Path(tempfile.mkdtemp(prefix="vaultpane-updater-"))
        helper_target = helper_dir / helper_source.name
        shutil.copy2(helper_source, helper_target)

        command = self._build_helper_command(
            helper_target=helper_target,
            archive_path=Path(archive_path),
            target_path=target_path,
            restart_path=restart_path,
        )

        creation_flags = 0
        popen_kwargs: dict = {}
        if sys.platform.startswith("win"):
            creation_flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
            popen_kwargs["creationflags"] = creation_flags
        else:
            popen_kwargs["start_new_session"] = True

        subprocess.Popen(command, **popen_kwargs)
        self.install_ready.emit(self.latest_release)

    def _build_helper_command(
        self,
        helper_target: Path,
        archive_path: Path,
        target_path: Path,
        restart_path: Path,
    ) -> list[str]:
        if sys.platform.startswith("win"):
            return [
                "powershell.exe",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(helper_target),
                "-ZipPath",
                str(archive_path),
                "-TargetPath",
                str(target_path),
                "-RestartPath",
                str(restart_path),
                "-ProcessId",
                str(os.getpid()),
            ]

        platform_key = get_platform_key()
        return [
            "/bin/bash",
            str(helper_target),
            "--zip-path",
            str(archive_path),
            "--target-path",
            str(target_path),
            "--restart-path",
            str(restart_path),
            "--process-id",
            str(os.getpid()),
            "--platform",
            platform_key,
        ]

    def _get_helper_script_path(self) -> Path:
        if sys.platform.startswith("win"):
            return get_resource_path(os.path.join("resources", "updates", "apply_update_windows.ps1"))
        return get_resource_path(os.path.join("resources", "updates", "apply_update_unix.sh"))

    def _on_check_finished(self, release: ReleaseInfo, manual: bool):
        self.latest_release = release if is_newer_version(release.version, APP_VERSION) else None
        self.check_completed.emit(release, manual)

    def _on_check_failed(self, message: str, manual: bool):
        self.check_failed.emit(message, manual)

    def _on_download_finished(self, archive_path: str):
        try:
            self.prepare_install(archive_path)
        except Exception as exc:
            self.install_failed.emit(str(exc))

    def _cleanup_check_thread(self):
        self._check_worker = None
        self._check_thread = None

    def _cleanup_download_thread(self):
        self._download_worker = None
        self._download_thread = None
