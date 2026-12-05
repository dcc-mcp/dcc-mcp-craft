"""Admission for this candidate's self-contained static-solid .ecproj profile."""

from __future__ import annotations

import json
import re
from pathlib import Path


def validate_static_project(path: Path) -> dict:
    """Keep staged projects inside the documented solid/comp scope.

    Official root flags check command paths, not an OS-level sandbox around
    arbitrary nested footage/proxy/expression references in a project file.
    This candidate deliberately excludes those project features.
    """
    if path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError("static-solid project exceeds 8 MiB")

    def invalid_constant(value):
        raise ValueError("nonfinite project number: " + value)

    try:
        project = json.loads(path.read_text(encoding="utf-8"), parse_constant=invalid_constant)
    except (OSError, UnicodeError, ValueError, RecursionError) as exc:
        raise ValueError("a bounded JSON .ecproj is required") from exc
    if not isinstance(project, dict) or not isinstance(project.get("items"), dict):
        raise ValueError("EffectCraft project must contain an items object")
    items = project["items"]
    if len(items) > 64 or project.get("render_queue"):
        raise ValueError("static-solid profile permits at most 64 items and no render queue")
    comps = 0
    for item in items.values():
        kind = item.get("kind") if isinstance(item, dict) else None
        if not isinstance(kind, dict) or kind.get("type") not in {"Comp", "Solid", "Folder"}:
            raise ValueError("only composition, solid and folder items are admitted")
        if kind["type"] in {"Comp", "Solid"}:
            for dimension in ("width", "height"):
                value = kind.get(dimension)
                if type(value) is not int or not 1 <= value <= 1920:
                    raise ValueError("project geometry exceeds the static-solid profile")
        if kind["type"] == "Comp":
            comps += 1
            layers = kind.get("layers", [])
            if not isinstance(layers, list) or len(layers) > 32:
                raise ValueError("composition layer count exceeds the static-solid profile")
            for layer in layers:
                source = layer.get("source") if isinstance(layer, dict) else None
                if not isinstance(source, dict) or source.get("type") != "Solid":
                    raise ValueError("only original solid layers are admitted by this candidate")
    pending = [(project, 0)]
    visited = 0
    while pending:
        value, depth = pending.pop()
        visited += 1
        if depth > 64 or visited > 50000:
            raise ValueError("project nesting exceeds the static-solid profile")
        if isinstance(value, dict):
            if value.get("proxy"):
                raise ValueError("proxy media is outside the static-solid profile")
            # EffectCraft Property serializes the optional Expression as `expr`.
            # GroupKind::Effect and ParamUi::File can carry indirect file inputs.
            if value.get("expr") not in (None, "", False) or value.get("expression") not in (None, "", False):
                raise ValueError("expressions are outside the static-solid profile")
            if value.get("kind") in ("Effect", "File"):
                raise ValueError("effects and file-backed parameters are outside the static-solid profile")
            if value.get("keys"):
                raise ValueError("keyframes are outside the static-solid profile")
            pending.extend((child, depth + 1) for child in value.values())
        elif isinstance(value, list):
            pending.extend((child, depth + 1) for child in value)
        elif isinstance(value, str) and (
            value.startswith(("/", "\\", "file://")) or re.match(r"^[A-Za-z]:[\\/]", value)
        ):
            raise ValueError("external absolute references are outside the static-solid profile")
    return {"items": len(items), "compositions": comps, "self_contained_static_solid_profile": True}
