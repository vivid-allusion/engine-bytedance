"""Bring the image and video models in line with BytePlus's model list.

    python scripts/refresh_models.py                # reads the page from the web
    python scripts/refresh_models.py --docs FILE    # reads FILE (the page's markdown); no network

A model new on the page is copied from its nearest sibling (TOML and standby profile); a model gone from it is
deleted with its standby; of the others only the resolution options and the duration min and max are updated.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENDPOINTS = ROOT / "engine_bytedance" / "endpoints"
STANDBY = ROOT / "engine_bytedance" / "profiles" / "standby"
URL = "https://docs.byteplus.com/en/docs/ModelArk/1330310"
ID = r"[a-z][a-z0-9-]*-\d{6}"


def section(page: str, name: str) -> str:
    m = re.search(rf"^## {name}\n(.*?)(?=^## |\Z)", page, re.S | re.M)
    return m.group(1) if m else ""


def subsection(text: str, name: str) -> str:
    m = re.search(rf"^### {name}\n(.*?)(?=^### |\Z)", text, re.S | re.M)
    return m.group(1) if m else ""


def read_page(page: str) -> dict[str, dict]:
    """{id: {"category": ..., "resolutions": [...], "min": n, "max": n}} for the page's image and video models."""
    found: dict[str, dict] = {}
    for category, name in (("VID", "Video generation"), ("IMG", "Image generation")):
        for line in subsection(section(page, name), "Capabilities").splitlines():
            if line.startswith("|["):
                for a, b in re.findall(rf"\[({ID})\]|`({ID})`", line.split("|")[1]):
                    found[a or b] = {"category": category}
    for line in subsection(section(page, "Video generation"), "Output").splitlines():
        m = re.match(rf"\|\[({ID})\]\([^)]*\) \|[^|]*\|([^|]*)\|[^|]*\|\s*(\d+)\\?-(\d+) seconds", line)
        if m and m[1] in found:
            found[m[1]].update(resolutions=[r.lower() for r in re.findall(r"(\d+p|4K)", m[2])],
                               min=int(m[3]), max=int(m[4]))
    return found


def label_of(model: str) -> str:
    """'seedream-5-0-lite-260128' -> 'Seedream 5.0 Lite'."""
    words = re.sub(r"-\d{6}$", "", model).split("-")
    words = [w for w in words if w not in ("dreamina", "dola")]
    out: list[str] = []
    for w in words:
        if w.isdigit() and out and re.fullmatch(r"\d+", out[-1]):
            out[-1] += "." + w
        else:
            out.append(w.capitalize() if not w.isdigit() else w)
    return " ".join(out)


def update(toml: str, info: dict) -> str:
    """Set the resolution options and the duration min and max; keep every other byte."""
    if "resolutions" not in info:
        return toml
    m = re.search(r"\[params\.resolution\].*?^options = \[\n(.*?)^\]\n", toml, re.S | re.M)
    if not m:
        sys.exit("a video model has no resolution list to update")
    labels = dict(re.findall(r'value = "([^"]+)", label = "([^"]*)"', m[1]))
    rows = "".join(f'  {{ value = "{r}", label = "{labels.get(r, r)}" }},\n' for r in info["resolutions"])
    toml = toml[:m.start(1)] + rows + toml[m.end(1):]
    for key in ("min", "max"):
        toml, n = re.subn(rf"(\[params\.duration\][^\[]*?^{key} = )\d+", rf"\g<1>{info[key]}", toml, flags=re.S | re.M)
        if n != 1:
            sys.exit(f"a video model has no duration {key} to update")
    return toml


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--docs", type=Path, metavar="FILE", help="the page's markdown; no network")
    args = parser.parse_args()
    if args.docs:
        page = args.docs.read_text(encoding="utf-8")
    else:
        with urllib.request.urlopen(URL, timeout=60) as r:
            page = r.read().decode("utf-8")
    models = read_page(page)
    if len(models) < 10:
        sys.exit(f"the page lists only {len(models)} image and video models; nothing changed")

    def path(category: str, model: str, standby: bool) -> Path:
        return (STANDBY / category / f"{model}.yaml") if standby else (ENDPOINTS / f"{category}-Models" / f"{model}.toml")

    have = {c: {p.stem for p in (ENDPOINTS / f"{c}-Models").glob("*.toml")} for c in ("IMG", "VID")}
    writes: dict[Path, str] = {}
    for model, info in models.items():
        category = info["category"]
        if model in have[category]:
            old = path(category, model, False)
            writes[old] = update(old.read_text(encoding="utf-8"), info)
            continue
        siblings = sorted(m for m in have[category] if m in models)
        if not siblings:
            sys.exit(f"{model} is new and has no sibling to copy from")
        near = max(siblings, key=lambda m: difflib.SequenceMatcher(None, m, model).ratio())
        for standby in (False, True):
            text = path(category, near, standby).read_text(encoding="utf-8")
            text = text.replace(near, model).replace(label_of(near), label_of(model))
            writes[path(category, model, standby)] = update(text, info) if not standby else text
    gone = [path(c, m, s) for c in have for m in have[c] - models.keys() for s in (False, True)]
    for file, text in writes.items():
        if not file.exists() or file.read_text(encoding="utf-8") != text:
            file.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {file.relative_to(ROOT)}")
    for file in gone:
        file.unlink()
        print(f"deleted {file.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
