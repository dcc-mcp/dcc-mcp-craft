"""Bounded filesystem-only CLI discovery shared by the product profiles.

Launcher manifests are location hints, never executable provenance. This module
does not spawn a binary, bind a host, install an editor or update the Launcher.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import stat
import sys
from pathlib import Path

MAX_MANIFEST_BYTES = 1024 * 1024
_PRODUCT = re.compile(r"[a-z][a-z0-9_-]{0,63}\Z")
_TITLES = {"deckcraft": "DeckCraft", "effectcraft": "EffectCraft", "vectorcraft": "VectorCraft"}


def _executable(path: Path) -> Path:
    path = path.expanduser().resolve(strict=True)
    if not path.is_file() or (os.name != "nt" and not os.access(path, os.X_OK)):
        raise ValueError("configured native CLI is not an executable file")
    return path


def _read_manifest(path: Path) -> dict:
    # O_NONBLOCK ensures a swapped FIFO is rejected by fstat without hanging.
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    descriptor = os.open(path, flags)
    try:
        metadata = os.fstat(descriptor)
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_MANIFEST_BYTES:
            raise ValueError("Launcher manifest is not a bounded regular file")
        with os.fdopen(descriptor, "rb", closefd=False) as source:
            data = source.read(MAX_MANIFEST_BYTES + 1)
        if len(data) > MAX_MANIFEST_BYTES:
            raise ValueError("Launcher manifest exceeded its byte bound")
        value = json.loads(data)
        if not isinstance(value, dict):
            raise ValueError("Launcher manifest must be an object")
        return value
    finally:
        os.close(descriptor)


def _launcher_directories() -> list[Path]:
    home = Path.home()
    configured = os.environ.get("ARTCRAFT_LAUNCHER_DATA_DIR")
    roots = [Path(configured)] if configured and Path(configured).is_absolute() else []
    if sys.platform == "win32":
        roots.append(Path(os.environ.get("LOCALAPPDATA", home / "AppData/Local")) / "ArtCraft Launcher")
    elif sys.platform == "darwin":
        roots.append(home / "Library/Application Support/ArtCraft Launcher")
    else:
        roots.extend(
            [
                Path(os.environ.get("XDG_DATA_HOME", home / ".local/share")) / "artcraft-launcher",
                home / ".var/app/ai.storyteller.artcraft-launcher/data/artcraft-launcher",
            ]
        )
    return list(dict.fromkeys(roots))


def _platform_candidates(product: str) -> list[Path]:
    title = _TITLES.get(product, product)
    if sys.platform == "win32":
        roots = [Path(os.environ.get("ProgramFiles", "C:/Program Files")) / title]
        local = os.environ.get("LOCALAPPDATA")
        if local:
            roots.append(Path(local) / title)
        return [root / (product + "-cli.exe") for root in roots]
    return [Path("/usr/bin") / (product + "-cli"), Path("/usr/local/bin") / (product + "-cli")]


def resolve_cli(product: str, configured: str | Path | None = None) -> tuple[Path | None, str]:
    """Resolve an explicit CLI or hint; invalid explicit settings never fall back."""
    if not isinstance(product, str) or not _PRODUCT.fullmatch(product):
        raise ValueError("a lowercase product identity is required")
    envvar = product.upper().replace("-", "_") + "_CLI"
    selected = configured if configured is not None else os.environ.get(envvar)
    if selected is not None:
        if not str(selected).strip():
            raise ValueError(envvar + " must not be empty")
        return _executable(Path(selected)), "constructor" if configured is not None else "environment"
    found = shutil.which(product + "-cli")
    if found:
        return _executable(Path(found)), "PATH"
    for directory in _launcher_directories():
        try:
            location = _read_manifest(directory / "installed.json")["apps"][product]["path"]
            if not isinstance(location, str) or not Path(location).is_absolute():
                continue
            recorded = Path(location)
            if recorded.suffix.lower() == ".app":
                # These app bundles do not establish that a separate CLI ships
                # inside. Configure the official standalone CLI explicitly.
                continue
            if recorded.name.lower() in {product, product + ".exe"}:
                roots = [recorded.parent]
            elif recorded.is_dir():
                roots = [recorded / "bin", recorded]
            else:
                roots = []
            for root in roots:
                for name in (product + "-cli.exe", product + "-cli"):
                    try:
                        return _executable(root / name), "Launcher hint"
                    except (OSError, ValueError):
                        continue
        except (OSError, ValueError, KeyError, TypeError, RecursionError):
            continue
    for candidate in _platform_candidates(product):
        try:
            return _executable(candidate), "platform hint"
        except (OSError, ValueError):
            continue
    return None, "not found"
