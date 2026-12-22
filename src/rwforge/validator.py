from __future__ import annotations

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from .patches import DefSource, check_operations
from .util import DEF_NAME_RE, PACKAGE_ID_RE, read_json, write_json
from .versions import SUPPORTED_VERSIONS

REFERENCE_FIELDS = {
    "thingDef", "hediffDef", "pawnKind", "pawnKindDef", "recipeDef", "researchPrerequisite",
    "researchPrerequisites", "factionDef", "geneDef", "xenotype", "xenotypeDef", "body", "bodyDef",
    "soundDef", "designationCategory", "designationCategoryDef", "terrainDef", "stuffCategories",
}


# Tags whose text is a texture path under Textures/.
TEXTURE_FIELDS = {"texPath", "iconPath", "uiIconPath", "wornGraphicPath"}
IMAGE_SUFFIXES = (".png", ".dds", ".jpg", ".jpeg", ".tga")


def _problem(level: str, code: str, message: str, file: str | None = None, **extra: Any) -> dict[str, Any]:
    return {"level": level, "code": code, "message": message, "file": file, **extra}


def _declared_asset_present(source: Path, asset: dict[str, Any]) -> bool:
    target = asset.get("target") or asset.get("path")
    if not target:
        return True
    path = source / str(target).replace("\\", "/")
    if path.is_file():
        return True
    if asset.get("kind") == "pawn_directional" and asset.get("directions"):
        return all(path.with_name(f"{path.stem}_{direction}{path.suffix}").is_file()
                   for direction in asset["directions"])
    return False


def _texture_exists(source: Path, tex_path: str) -> bool:
    base = source / "Textures" / Path(tex_path.replace("\\", "/"))
    if any(base.with_name(base.name + ext).is_file() for ext in IMAGE_SUFFIXES):
        return True
    if base.is_dir():  # Graphic_Random, Graphic_StackCount and the like take a folder of images
        return any(p.suffix.lower() in IMAGE_SUFFIXES for p in base.iterdir())
    parent = base.parent
    if parent.is_dir():
        stem = base.name.lower()
        return any(p.is_file() and p.stem.lower().startswith(stem + "_") for p in parent.iterdir())
    return False


def validate_workspace(workspace: Path, vanilla_index: Path | None = None) -> dict[str, Any]:
    workspace = workspace.resolve()
    source = workspace / "source"
    problems: list[dict[str, Any]] = []
    stats = {"xml_files": 0, "defs": 0, "textures_referenced": 0}
    versions: list[str] = []
    about_path = source / "About" / "About.xml"
    if not about_path.is_file():
        problems.append(_problem("error", "about.missing", "About/About.xml is required", str(about_path)))
    else:
        try:
            root = ET.parse(about_path).getroot()
            if root.tag != "ModMetaData":
                problems.append(_problem("error", "about.root", "About.xml root must be ModMetaData", str(about_path)))
            required = {tag: root.findtext(tag) for tag in ("name", "author", "packageId", "description")}
            for tag, text in required.items():
                if not text or not text.strip():
                    level = "warning" if tag == "author" else "error"
                    problems.append(_problem(level, f"about.{tag}", f"About.xml should have a non-empty <{tag}>", str(about_path)))
            pid = (root.findtext("packageId") or "").strip()
            if pid and (not PACKAGE_ID_RE.match(pid) or "." not in pid):
                problems.append(_problem("error", "about.packageId_format", "packageId must be distinctive, dot-qualified, and use letters/numbers/._-", str(about_path)))
            versions = [((li.text or "").strip()) for li in root.findall("./supportedVersions/li")]
            if not any(v in SUPPORTED_VERSIONS for v in versions):
                problems.append(_problem("warning", "about.version", f"About.xml declares no supported version Forge knows ({', '.join(SUPPORTED_VERSIONS)})", str(about_path)))
            if not (source / "About" / "Preview.png").is_file():
                problems.append(_problem("warning", "about.preview", "About/Preview.png is required by the game and Workshop", str(source / "About" / "Preview.png")))
        except ET.ParseError as exc:
            problems.append(_problem("error", "about.xml", str(exc), str(about_path)))
    known_defs: set[str] = set()
    records: list[dict[str, Any]] = []
    if vanilla_index and vanilla_index.is_file():
        try:
            data = read_json(vanilla_index)
            records = data.get("records", [])
            known_defs.update(r["def_name"].lower() for r in records if r.get("def_name"))
        except Exception as exc:
            problems.append(_problem("warning", "index.unreadable", f"Could not read vanilla index: {exc}", str(vanilla_index)))
    project_defs: dict[tuple[str, str], str] = {}
    parsed_nodes: list[tuple[Path, ET.Element]] = []
    defs_root = source / "Defs"
    for path in sorted(defs_root.rglob("*.xml")) if defs_root.is_dir() else []:
        stats["xml_files"] += 1
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            problems.append(_problem("error", "xml.parse", str(exc), str(path)))
            continue
        if root.tag != "Defs":
            problems.append(_problem("error", "defs.root", "Def XML root must be <Defs>", str(path)))
            continue
        for node in root:
            stats["defs"] += 1
            parsed_nodes.append((path, node))
            dn = (node.findtext("defName") or "").strip()
            if not dn:
                if node.attrib.get("Abstract", "false").lower() != "true":
                    problems.append(_problem("warning", "def.no_name", f"{node.tag} has no defName", str(path)))
                continue
            if not DEF_NAME_RE.match(dn):
                problems.append(_problem("error", "def.name_format", f"Invalid defName: {dn}", str(path), defName=dn))
            key = (node.tag, dn.lower())  # each Def type has its own names
            if key in project_defs:
                problems.append(_problem("error", "def.duplicate", f"Duplicate {node.tag} defName {dn}; first seen in {project_defs[key]}", str(path), defName=dn))
            else:
                project_defs[key] = str(path)
    known_defs.update(name for _, name in project_defs)
    for path, node in parsed_nodes:
        for elem in node.iter():
            if elem.tag in TEXTURE_FIELDS and elem.text and elem.text.strip():
                stats["textures_referenced"] += 1
                tex = elem.text.strip()
                if not _texture_exists(source, tex):
                    problems.append(_problem("warning", "texture.missing", f"No local texture found for {elem.tag} '{tex}' (fine when it is a game texture)", str(path), texPath=tex))
            if not vanilla_index or elem.tag not in REFERENCE_FIELDS:
                continue
            for value in filter(None, ((e.text or "").strip() for e in (elem, *elem.findall("li")))):
                if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", value) and value.lower() not in known_defs:
                    problems.append(_problem("warning", "reference.unresolved_candidate", f"Reference-like field <{elem.tag}> points to unknown '{value}'", str(path), value=value))
    patch_root = source / "Patches"
    def_source = DefSource(records, [node for _, node in parsed_nodes]) if records else None
    stats.update(patch_operations=0, patch_xpaths_matched=0, patch_xpaths_unchecked=0)
    for path in sorted(patch_root.rglob("*.xml")) if patch_root.is_dir() else []:
        stats["xml_files"] += 1
        try:
            root = ET.parse(path).getroot()
            if root.tag != "Patch":
                problems.append(_problem("warning", "patch.root", "Patch XML normally uses <Patch> root", str(path)))
                continue
            found, counts = check_operations(root.findall("Operation"), def_source)
            problems.extend(_problem(level, code, message, str(path)) for level, code, message in found)
            for key, count in counts.items():
                stats[key] += count
        except ET.ParseError as exc:
            problems.append(_problem("error", "patch.parse", str(exc), str(path)))
    load_folders = source / "LoadFolders.xml"
    if load_folders.is_file():
        try:
            lf_root = ET.parse(load_folders).getroot()
            if lf_root.tag != "loadFolders":
                problems.append(_problem("error", "loadfolders.root", "LoadFolders.xml root must be <loadFolders>", str(load_folders)))
            declared_blocks = {node.tag.lstrip("vV") for node in lf_root}
            for node in lf_root:
                for li in node.findall("li"):
                    text = (li.text or "").strip()
                    relative = text.strip("./").strip("/")
                    if relative and not (source / relative).is_dir():
                        problems.append(_problem("warning", "loadfolders.missing", f"Load folder does not exist: {text}", str(load_folders)))
            for version in versions:
                if version in SUPPORTED_VERSIONS and version not in declared_blocks:
                    problems.append(_problem("warning", "loadfolders.version", f"About.xml declares {version} but LoadFolders.xml has no v{version} block", str(load_folders)))
        except ET.ParseError as exc:
            problems.append(_problem("error", "loadfolders.parse", str(exc), str(load_folders)))
    assets_manifest = workspace / "plans" / "ASSETS-NEEDED.json"
    if assets_manifest.is_file():
        try:
            manifest = read_json(assets_manifest)
            for asset in manifest.get("assets", []):
                if not _declared_asset_present(source, asset):
                    target = asset.get("target") or asset.get("path")
                    problems.append(_problem("warning", "asset.missing", f"Declared asset not present: {target}", str(assets_manifest), asset=asset))
        except Exception as exc:
            problems.append(_problem("error", "asset.manifest", f"Invalid ASSETS-NEEDED.json: {exc}", str(assets_manifest)))
    errors = [p for p in problems if p["level"] == "error"]
    warnings = [p for p in problems if p["level"] == "warning"]
    result = {
        "ok": not errors,
        "evidence": {
            "syntax_valid": not errors,
            "references_valid": bool(vanilla_index) and not any(p["code"].startswith("reference.") and p["level"] == "error" for p in problems),
            "compiled": None,
            "load_tested": False,
            "runtime_tested": False,
            "visual_tested": False,
        },
        "stats": stats,
        "errors": errors,
        "warnings": warnings,
        "problems": problems,
        "note": "Static validation is not RimWorld runtime evidence. Load and gameplay testing remain separate evidence tiers.",
    }
    write_json(workspace / "reports" / "validation.json", result)
    return result
