from __future__ import annotations

import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

from .discovery import DLC_DIRS, game_version_short
from .util import ensure_dir, state_root, write_json
from .versions import (
    SUPPORTED_VERSIONS,
    active_package_ids,
    default_version_dir,
    relative_file_collisions,
    resolve_load_folders,
)

TOKEN_RE = re.compile(r"[A-Za-z0-9_]+")


@dataclass
class DefRecord:
    def_type: str
    def_name: str | None
    label: str | None
    parent_name: str | None
    source_pack: str
    source_file: str
    xml_tag_count: int
    abstract: bool = False
    may_require: str | None = None
    xml_name: str | None = None  # the Name attribute: what ParentName refers to


def _iter_xml_files(root: Path) -> Iterable[Path]:
    if root.is_dir():
        yield from sorted(root.rglob("*.xml"))


def _read_defs(path: Path, source_pack: str) -> tuple[list[DefRecord], list[dict]]:
    records: list[DefRecord] = []
    errors: list[dict] = []
    try:
        tree = ET.parse(path)
        root = tree.getroot()
        if root.tag != "Defs":
            return records, errors
        for child in root:
            def_name = child.findtext("defName")
            label = child.findtext("label")
            records.append(
                DefRecord(
                    def_type=child.tag,
                    def_name=def_name.strip() if def_name else None,
                    label=label.strip() if label else None,
                    parent_name=child.attrib.get("ParentName"),
                    source_pack=source_pack,
                    source_file=str(path),
                    xml_tag_count=sum(1 for _ in child.iter()),
                    abstract=(child.attrib.get("Abstract", "").lower() == "true"),
                    may_require=child.attrib.get("MayRequire") or child.attrib.get("MayRequireAnyOf"),
                    xml_name=child.attrib.get("Name"),
                )
            )
    except (ET.ParseError, OSError) as exc:
        errors.append({"file": str(path), "error": str(exc)})
    return records, errors


def _defs_dir(folder: Path) -> Path | None:
    candidate = folder / "Defs"
    if candidate.is_dir():
        return candidate
    # A LoadFolders entry may point directly at a Defs folder.
    return folder if folder.name.lower() == "defs" and folder.is_dir() else None


def _mod_def_dirs(
    mod_dir: Path,
    active_version: str | None,
    active_ids: set[str] | None,
) -> tuple[list[Path], list[dict]]:
    """Def directories a mod actually loads, plus warnings about ambiguity.

    LoadFolders.xml supersedes the default version-folder rule. Without it the
    game loads root, Common and the highest version folder not newer than the
    running game (1.7 will happily load a 1.6 folder).
    """
    warnings: list[dict] = []
    folders, load_warnings = resolve_load_folders(mod_dir, active_version, active_ids)
    warnings.extend(load_warnings)
    if folders is not None:
        dirs = [d for d in (_defs_dir(folder) for folder in folders) if d]
        return dirs, warnings

    dirs: list[Path] = []
    flat = mod_dir / "Defs"
    if flat.is_dir():
        dirs.append(flat)
    common = mod_dir / "Common" / "Defs"
    if common.is_dir():
        dirs.append(common)
    if active_version is None:
        # No detected game version: index every supported version folder rather
        # than guessing which one the user runs.
        for version in SUPPORTED_VERSIONS:
            candidate = mod_dir / version / "Defs"
            if candidate.is_dir():
                dirs.append(candidate)
    else:
        chosen = default_version_dir(mod_dir, active_version)
        if chosen is not None:
            candidate = chosen / "Defs"
            if candidate.is_dir():
                dirs.append(candidate)
    return dirs, warnings


def build_index(
    game_root: Path,
    include_mods: list[Path] | Path | None = None,
    output: Path | None = None,
    active_version: str | None = None,
) -> dict:
    version = active_version or game_version_short(game_root)
    ids = active_package_ids()
    records: list[DefRecord] = []
    errors: list[dict] = []
    warnings: list[dict] = []
    data = game_root / "Data"
    for pack in DLC_DIRS:
        defs_dir = data / pack / "Defs"
        for path in _iter_xml_files(defs_dir):
            found, bad = _read_defs(path, pack)
            records.extend(found)
            errors.extend(bad)
    if include_mods is None:
        from .mods import mod_roots
        mod_dirs = [root for origin, root in mod_roots(game_root)]
    elif isinstance(include_mods, Path):
        mod_dirs = [include_mods]
    else:
        mod_dirs = list(include_mods)
    for mods_dir in mod_dirs:
        if not mods_dir.is_dir():
            continue
        for mod in sorted(p for p in mods_dir.iterdir() if p.is_dir()):
            dirs, mod_warnings = _mod_def_dirs(mod, version, ids)
            warnings.extend({"mod": mod.name, **warning} for warning in mod_warnings)
            for collision in relative_file_collisions(dirs):
                warnings.append({"mod": mod.name, "severity": "warning", **collision})
            for defs_dir in dirs:
                for path in _iter_xml_files(defs_dir):
                    found, bad = _read_defs(path, f"mod:{mod.name}")
                    records.extend(found)
                    errors.extend(bad)
    destination = output or default_index()
    payload = {
        "schema": 1,
        "game_root": str(game_root),
        "game_version": version,
        "mods_config_resolved": ids is not None,
        "record_count": len(records),
        "errors": errors,
        "warnings": warnings,
        "records": [asdict(r) for r in records],
    }
    write_json(destination, payload)
    return {
        "ok": True,
        "index": str(destination),
        "records": len(records),
        "parse_errors": len(errors),
        "warnings": len(warnings),
        "game_version": version,
    }


def default_index() -> Path:
    return state_root() / "indexes" / "defs-index.json"


def index_or_default(path: Path | None) -> Path | None:
    """An explicit index, else the state index when one was built, else None (no game knowledge)."""
    if path is not None:
        return path
    return default_index() if default_index().is_file() else None


def load_index(path: Path | None = None) -> dict:
    target = path or default_index()
    if not target.is_file():
        raise FileNotFoundError(f"Def index not found: {target}. Run `rwforge index` first.")
    with target.open("r", encoding="utf-8") as f:
        return json.load(f)


def _tokens(text: str) -> set[str]:
    return {t.lower() for t in TOKEN_RE.findall(text)}


def search_index(query: str, def_type: str | None = None, index_path: Path | None = None, limit: int = 20) -> list[dict]:
    data = load_index(index_path)
    q = query.strip().lower()
    qt = _tokens(q)
    scored: list[tuple[float, dict]] = []
    for rec in data.get("records", []):
        if def_type and rec.get("def_type", "").lower() != def_type.lower():
            continue
        name = (rec.get("def_name") or rec.get("xml_name") or "")
        label = (rec.get("label") or "")
        hay = f"{name} {label} {rec.get('def_type','')} {rec.get('source_pack','')}".lower()
        score = 0.0
        if name.lower() == q:
            score += 100
        if label.lower() == q:
            score += 80
        if q and q in name.lower():
            score += 35
        if q and q in label.lower():
            score += 25
        overlap = qt & _tokens(hay)
        score += 8 * len(overlap)
        if qt:
            score += 4 * len(overlap) / math.sqrt(len(qt))
        if score > 0:
            scored.append((score, rec))
    scored.sort(key=lambda x: (-x[0], x[1].get("def_name") or x[1].get("xml_name") or ""))
    return [{"score": round(score, 2), **rec} for score, rec in scored[: max(1, limit)]]


def _parent_chain(record: dict, by_name: dict[tuple[str, str], dict]) -> list[dict]:
    """Walk ParentName (a Name attribute, per Def type) through the index so agents can see the inheritance path."""
    chain: list[dict] = []
    seen: set[str] = set()
    current = record
    while True:
        parent_name = (current.get("parent_name") or "").strip()
        if not parent_name or parent_name.lower() in seen:
            break
        seen.add(parent_name.lower())
        parent = by_name.get((current.get("def_type") or "", parent_name))
        if not parent:
            chain.append({"name": parent_name, "found": False})
            break
        chain.append({
            "name": parent_name,
            "found": True,
            "def_type": parent.get("def_type"),
            "source_pack": parent.get("source_pack"),
            "source_file": parent.get("source_file"),
            "abstract": parent.get("abstract", False),
        })
        current = parent
    return chain


def _matches(def_type: str, def_name: str | None, xml_name: str | None, wanted: str, wanted_type: str | None) -> bool:
    if wanted_type and def_type.lower() != wanted_type.lower():
        return False
    return wanted.lower() in {(def_name or "").strip().lower(), (xml_name or "").lower()} - {""}


def inspect_def(def_name: str, index_path: Path | None = None, def_type: str | None = None) -> dict | None:
    data = load_index(index_path)
    records = data.get("records", [])
    hits = [r for r in records if _matches(r.get("def_type", ""), r.get("def_name"), r.get("xml_name"), def_name, def_type)]
    if not hits:
        return None
    rec = hits[0]
    xml = None
    try:
        for child in ET.parse(Path(rec["source_file"])).getroot():
            if _matches(child.tag, child.findtext("defName"), child.attrib.get("Name"), def_name, rec["def_type"]):
                xml = ET.tostring(child, encoding="unicode")
                break
    except (OSError, ET.ParseError):
        pass
    by_name = {(r["def_type"], r["xml_name"]): r for r in records if r.get("xml_name")}
    found = {
        **rec,
        "game_version": data.get("game_version"),
        "xml": xml,
        "parent_chain": _parent_chain(rec, by_name),
        "note": "Raw XML plus the ParentName chain. Forge does not emulate Verse.XmlInheritance merging; inherited fields must be read from the parent records.",
    }
    others = [{"def_type": r["def_type"], "source_pack": r["source_pack"], "source_file": r["source_file"]} for r in hits[1:]]
    if others:  # an animal is a ThingDef and a PawnKindDef of one name; a mod may also redefine a Def
        found["same_name"] = others
    return found
