"""Seedream Size menus, computed from each model's ``[size_limits]``.

``python3 -m engine_bytedance.sizes`` writes the options into every IMG TOML
that has limits, because the Transceiver reads those files directly.
``load_catalog`` fills the same options for a file that carries limits only.
"""

from __future__ import annotations

import math
import re
from pathlib import Path

from .datatypes import EngineError

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10
    import tomli as tomllib  # type: ignore[no-redef]

SHAPES = [(1, 1), (4, 3), (3, 4), (3, 2), (2, 3), (16, 9), (9, 16), (21, 9), (9, 21)]
STANDARD_PIXELS = 2048 * 2048
_WXH = re.compile(r"(\d+)x(\d+)")


def _largest(ratio: float, pixels: float, limits: dict) -> tuple[int, int]:
    """Sides that are multiples of 16, near ``ratio``; the biggest not above ``pixels``."""
    best = (0, 0)
    for h in range(16, 16384, 16):
        w = round(h * ratio / 16) * 16
        if w < 16 or abs(w / h / ratio - 1) > 0.01:
            continue
        if w * h > pixels or not limits["min_aspect"] <= w / h <= limits["max_aspect"]:
            continue
        if w * h > best[0] * best[1]:
            best = (w, h)
    return best


def _nearest(ratio: float, pixels: float) -> tuple[int, int]:
    h = round(math.sqrt(pixels / ratio) / 16) * 16
    return round(h * ratio / 16) * 16, h


def size_options(data: dict) -> list[dict]:
    """The named options already in the file, then each shape at a standard and a largest size."""
    limits = data["size_limits"]
    param = (data.get("params") or {}).get("size") or {}
    options = [o for o in param.get("options") or [] if not _WXH.fullmatch(str(o["value"]))]
    base = (data.get("pricing") or {}).get("base_cost")
    step = limits.get("price_step_pixels")
    standard = min(max(STANDARD_PIXELS, limits["min_pixels"]), limits["max_pixels"])
    for a, b in SHAPES:
        name = "square" if a == b else "landscape" if a > b else "portrait"
        ratio = a / b
        seen = set()
        for w, h in (_nearest(ratio, standard), _largest(ratio, limits["max_pixels"], limits)):
            if (w, h) in seen:
                continue
            seen.add((w, h))
            price = limits["price_above"] if step and w * h > step else base
            label = f"{a}:{b} {name} · {w}x{h}" + (f" · ${price}" if price is not None else "")
            options.append({"value": f"{w}x{h}", "label": label})
    return options


def check_size(value: object, limits: dict, model: str) -> None:
    """Refuse a typed WIDTHxHEIGHT outside the model's limits; named sizes pass."""
    match = _WXH.fullmatch(str(value).strip())
    if not match:
        return
    w, h = int(match.group(1)), int(match.group(2))
    if (
        limits["min_pixels"] <= w * h <= limits["max_pixels"]
        and limits["min_aspect"] <= w / h <= limits["max_aspect"]
    ):
        return
    raise EngineError(
        f"{model} takes sizes of {limits['min_pixels']:,} to {limits['max_pixels']:,} pixels, "
        f"with width and height no more than {limits['max_aspect']:g} times apart; "
        f"{value} is {w * h:,} pixels"
    )


def _render(options: list[dict]) -> str:
    lines = "".join(f'  {{ value = "{o["value"]}", label = "{o["label"]}" }},\n' for o in options)
    return f"options = [\n{lines}]\n"


def write_options(path: Path) -> None:
    text = path.read_text(encoding="utf-8")
    data = tomllib.loads(text)
    if "size_limits" not in data:
        return
    head, section, tail = re.match(r"(.*?\[params\.size\]\n)(.*?)(\n\[.*|\Z)", text, re.S).groups()
    section = re.sub(r"options = \[.*?\n\]\n", "", section, flags=re.S)
    path.write_text(head + section + _render(size_options(data)) + tail, encoding="utf-8")


if __name__ == "__main__":
    for toml_file in sorted((Path(__file__).parent / "endpoints" / "IMG-Models").glob("*.toml")):
        write_options(toml_file)
