"""Project-local Blender installer and runtime locator.

The official Blender archive is downloaded into ``.blender/`` and extracted
into ``.blender/runtime/``. Nothing is installed system-wide.
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import tarfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path

from . import config


class InstallError(RuntimeError):
    """Raised when the local Blender runtime cannot be installed."""


@dataclass(frozen=True)
class DownloadSpec:
    url: str
    filename: str
    kind: str  # "tar", "zip" or "dmg"
    platform_label: str


def _normalise_arch(machine: str) -> str:
    machine = machine.strip().lower()
    if machine in {"x86_64", "amd64", "x64"}:
        return "x86_64"
    if machine in {"aarch64", "arm64"}:
        return "arm64"
    return machine


def download_spec(version: str = config.BLENDER_VERSION) -> DownloadSpec:
    """Pick the official archive for the current OS/architecture.

    Linux x86_64 (the primary target) is preferred whenever it matches.
    """
    system = platform.system().lower()
    arch = _normalise_arch(platform.machine())
    parts = version.split(".")
    release_dir = f"Blender{parts[0]}.{parts[1]}"
    base = f"https://download.blender.org/release/{release_dir}"
    name = f"blender-{version}"

    if system == "linux" and arch == "x86_64":
        return DownloadSpec(
            f"{base}/{name}-linux-x64.tar.xz",
            f"{name}-linux-x64.tar.xz",
            "tar",
            "Linux x86_64",
        )
    if system == "linux" and arch == "arm64":
        return DownloadSpec(
            f"{base}/{name}-linux-arm64.tar.xz",
            f"{name}-linux-arm64.tar.xz",
            "tar",
            "Linux arm64",
        )
    if system == "darwin" and arch == "arm64":
        return DownloadSpec(
            f"{base}/{name}-macos-arm64.dmg",
            f"{name}-macos-arm64.dmg",
            "dmg",
            "macOS Apple Silicon",
        )
    if system == "darwin" and arch == "x86_64":
        return DownloadSpec(
            f"{base}/{name}-macos-x64.dmg",
            f"{name}-macos-x64.dmg",
            "dmg",
            "macOS Intel",
        )
    if system == "windows" and arch == "x86_64":
        return DownloadSpec(
            f"{base}/{name}-windows-x64.zip",
            f"{name}-windows-x64.zip",
            "zip",
            "Windows x86_64",
        )

    raise InstallError(
        f"Unsupported platform: {platform.system()} / {platform.machine()}. "
        "Supported targets: Linux x86_64/arm64, macOS x64/arm64, "
        "Windows x86_64."
    )


def find_blender_executable() -> Path | None:
    """Return the local Blender binary if it already exists."""
    bases = [config.BLENDER_RUNTIME_DIR, config.BLENDER_DIR]
    relative_candidates = [
        Path("blender"),
        Path("blender.exe"),
        Path("Blender.app/Contents/MacOS/Blender"),
    ]
    for base in bases:
        for relative in relative_candidates:
            candidate = base / relative
            if candidate.is_file():
                return candidate

    # Tolerate a manually extracted official archive at .blender/blender-x.y.z/
    for pattern in ("*/blender", "*/blender.exe", "*/Blender.app/Contents/MacOS/Blender"):
        for candidate in sorted(config.BLENDER_DIR.glob(pattern)):
            if candidate.is_file():
                return candidate
    return None


def blender_environment(base: dict[str, str] | None = None) -> dict[str, str]:
    """Blender environment with every user/cache path kept inside the project."""
    env = dict(os.environ if base is None else base)
    home = config.BLENDER_LOCAL_HOME
    directories = {
        "XDG_CONFIG_HOME": home / "config",
        "XDG_CACHE_HOME": home / "cache",
        "XDG_DATA_HOME": home / "data",
        "BLENDER_USER_CONFIG": home / "config" / "blender",
        "BLENDER_USER_SCRIPTS": home / "scripts",
        "BLENDER_USER_DATAFILES": home / "datafiles",
        "BLENDER_USER_EXTENSIONS": home / "extensions",
        "TMPDIR": home / "tmp",
    }
    for variable, path in directories.items():
        path.mkdir(parents=True, exist_ok=True)
        env[variable] = str(path)
    return env


def blender_version(executable: Path) -> str:
    try:
        result = subprocess.run(
            [str(executable), "--version"],
            capture_output=True,
            text=True,
            timeout=120,
            check=False,
            env=blender_environment(),
        )
    except OSError as exc:
        raise InstallError(f"Could not execute {executable}: {exc}") from exc

    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        raise InstallError(f"Blender failed to start:\n{detail}")

    output = (result.stdout or result.stderr).strip().splitlines()
    return output[0].strip() if output else "Blender (version unknown)"


def _download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    partial.unlink(missing_ok=True)

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "cube-orbit-local-engine/1.0"},
    )
    print(f"[install] baixando {url}", flush=True)
    try:
        with urllib.request.urlopen(request, timeout=120) as response, partial.open("wb") as out:
            total = int(response.headers.get("Content-Length") or 0)
            downloaded = 0
            last_pct = -10
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                out.write(chunk)
                downloaded += len(chunk)
                if total:
                    pct = int(downloaded * 100 / total)
                    if pct >= last_pct + 10:
                        print(
                            f"[install]   {pct:3d}%  "
                            f"({downloaded / 1024**2:.0f}/{total / 1024**2:.0f} MiB)",
                            flush=True,
                        )
                        last_pct = pct
                else:
                    print(f"[install]   {downloaded / 1024**2:.0f} MiB", flush=True)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        partial.unlink(missing_ok=True)
        raise InstallError(f"Download failed: {exc}") from exc

    if partial.stat().st_size == 0:
        partial.unlink(missing_ok=True)
        raise InstallError("Downloaded archive is empty.")
    partial.replace(destination)
    print(
        f"[install] download concluído ({destination.stat().st_size / 1024**2:.0f} MiB)",
        flush=True,
    )


def _extract_tar(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    try:
        with tarfile.open(archive, "r:*") as tar:
            try:
                tar.extractall(destination, filter="data")
            except TypeError:  # Python < 3.11.4
                tar.extractall(destination)
    except (tarfile.TarError, OSError) as exc:
        raise InstallError(f"Could not extract {archive.name}: {exc}") from exc


def _extract_zip(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    root = destination.resolve()
    try:
        with zipfile.ZipFile(archive) as zf:
            for member in zf.infolist():
                target = (destination / member.filename).resolve()
                if root != target and root not in target.parents:
                    raise InstallError(
                        f"Unsafe path in archive: {member.filename!r}"
                    )
            zf.extractall(destination)
    except (zipfile.BadZipFile, OSError) as exc:
        raise InstallError(f"Could not extract {archive.name}: {exc}") from exc


def _find_executable_under(root: Path) -> Path:
    for pattern in ("blender", "blender.exe"):
        for candidate in sorted(root.rglob(pattern)):
            if candidate.is_file():
                return candidate
    raise InstallError(f"No Blender executable found after extracting into {root}")


def _move_distribution_into_runtime(executable: Path, runtime: Path) -> Path:
    """Move the extracted distribution (binary + libs) to .blender/runtime."""
    dist_root = executable.parent
    runtime.mkdir(parents=True, exist_ok=True)
    for child in dist_root.iterdir():
        target = runtime / child.name
        if target.exists():
            if target.is_dir() and not target.is_symlink():
                shutil.rmtree(target)
            else:
                target.unlink()
        shutil.move(str(child), str(target))

    installed = runtime / executable.name
    if not installed.is_file():
        raise InstallError("Blender executable missing after extraction.")
    if os.name != "nt":
        installed.chmod(installed.stat().st_mode | 0o111)
    return installed


def _install_dmg(archive: Path, runtime: Path) -> Path:
    """Mount a macOS DMG, copy Blender.app, and unmount it."""
    mount_dir = archive.parent / "dmg-mount"
    mount_dir.mkdir(parents=True, exist_ok=True)
    attached = False
    try:
        result = subprocess.run(
            [
                "hdiutil",
                "attach",
                str(archive),
                "-nobrowse",
                "-readonly",
                "-mountpoint",
                str(mount_dir),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            raise InstallError(f"hdiutil attach failed:\n{result.stderr.strip()}")
        attached = True
        app_source = mount_dir / "Blender.app"
        if not app_source.is_dir():
            raise InstallError("Blender.app was not found in the downloaded DMG.")
        runtime.mkdir(parents=True, exist_ok=True)
        app_target = runtime / "Blender.app"
        if app_target.exists():
            shutil.rmtree(app_target)
        shutil.copytree(app_source, app_target, symlinks=True)
        executable = app_target / "Contents/MacOS/Blender"
        if not executable.is_file():
            raise InstallError("Blender executable missing from created app bundle.")
        executable.chmod(executable.stat().st_mode | 0o111)
        return executable
    finally:
        if attached:
            subprocess.run(
                ["hdiutil", "detach", str(mount_dir), "-force"],
                capture_output=True,
                check=False,
            )
        shutil.rmtree(mount_dir, ignore_errors=True)


def install(force: bool = False) -> Path:
    """Install Blender inside .blender/ and return the executable path."""
    existing = find_blender_executable()
    if existing and not force:
        print(f"[install] Blender local já existe: {existing}", flush=True)
        print(f"[install] {blender_version(existing)}", flush=True)
        return existing

    if force:
        print(f"[install] removendo instalação local anterior em {config.BLENDER_DIR}")
        shutil.rmtree(config.BLENDER_DIR, ignore_errors=True)

    spec = download_spec()
    print(f"[install] plataforma: {spec.platform_label}", flush=True)
    print(f"[install] destino: {config.BLENDER_RUNTIME_DIR}", flush=True)

    download_dir = config.BLENDER_DIR / ".download"
    staging = config.BLENDER_DIR / ".staging"
    shutil.rmtree(download_dir, ignore_errors=True)
    shutil.rmtree(staging, ignore_errors=True)
    config.BLENDER_DIR.mkdir(parents=True, exist_ok=True)
    runtime = config.BLENDER_RUNTIME_DIR

    try:
        archive = download_dir / spec.filename
        _download(spec.url, archive)
        print("[install] extraindo arquivo oficial...", flush=True)

        if spec.kind == "dmg":
            executable = _install_dmg(archive, runtime)
        else:
            if spec.kind == "tar":
                _extract_tar(archive, staging)
            elif spec.kind == "zip":
                _extract_zip(archive, staging)
            else:
                raise InstallError(f"Unknown archive kind: {spec.kind}")
            found = _find_executable_under(staging)
            executable = _move_distribution_into_runtime(found, runtime)

        version = blender_version(executable)
        print("[install] pronto:", flush=True)
        print(f"[install]   {executable}", flush=True)
        print(f"[install]   {version}", flush=True)
        return executable
    except Exception:
        # Do not leave a half-installed runtime behind.
        shutil.rmtree(runtime, ignore_errors=True)
        raise
    finally:
        shutil.rmtree(staging, ignore_errors=True)
        shutil.rmtree(download_dir, ignore_errors=True)
