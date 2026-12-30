#!/usr/bin/env python3
"""Deploy minimal matrix-portal game files to a CircuitPython volume."""

import argparse
import ast
import json
import os
import shutil
import sys
from pathlib import Path
from typing import List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DEST = Path("/Volumes/CIRCUITPY")
APP_DIR_NAME = "matrix-portal"

CODE_PY_CONTENT = """import sys

APP_ROOT = "/matrix-portal"
if APP_ROOT not in sys.path:
    sys.path.insert(0, APP_ROOT)

from apps.game import run

run()
"""


def read_default_game(config_path: Path) -> str:
    """Extract the DEFAULT_GAME string literal from apps/game/config.py via AST."""
    try:
        source = config_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"Error: cannot read config file {config_path}: {exc}")

    tree = ast.parse(source, filename=str(config_path))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "DEFAULT_GAME":
                    if (
                        isinstance(node.value, ast.Constant)
                        and isinstance(node.value.value, str)
                        and node.value.value
                    ):
                        return node.value.value
                    raise SystemExit(
                        f"Error: DEFAULT_GAME in {config_path} must be a non-empty string literal"
                    )
        elif (
            isinstance(node, ast.AnnAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "DEFAULT_GAME"
        ):
            if (
                node.value is not None
                and isinstance(node.value, ast.Constant)
                and isinstance(node.value.value, str)
                and node.value.value
            ):
                return node.value.value
            raise SystemExit(
                f"Error: DEFAULT_GAME in {config_path} must be a non-empty string literal"
            )

    raise SystemExit(f"Error: DEFAULT_GAME not found in {config_path}")


def validate_plain_name(name: object, label: str, source: Path, reject_json: bool = False) -> str:
    """Validate that a referenced asset/level name is a plain basename."""
    if not isinstance(name, str) or not name:
        raise SystemExit(f"Error: invalid {label} {name!r} in {source}")
    if "/" in name or "\\" in name or ".." in name:
        raise SystemExit(f"Error: {label} must be a plain basename, got {name!r} in {source}")
    if reject_json and name.endswith(".json"):
        raise SystemExit(f"Error: {label} must not include '.json', got {name!r} in {source}")
    return name


def load_json_object(path: Path, label: str) -> dict:
    """Load a JSON file and ensure its root is a dict."""
    if not path.is_file():
        raise SystemExit(f"Error: missing {label} file: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Error: failed to load {label} {path}: {exc}")
    if not isinstance(data, dict):
        raise SystemExit(f"Error: {label} JSON root must be an object in {path}")
    return data


def collect_manifest(repo_root: Path, game_name: str) -> List[Path]:
    """Return sorted repo-relative paths strictly needed to run game_name."""
    validate_plain_name(game_name, "game name", repo_root / "apps/game/config.py", reject_json=True)

    apps_init = Path("apps/__init__.py")
    if not (repo_root / apps_init).is_file():
        raise SystemExit(f"Error: missing required file: {repo_root / apps_init}")

    game_dir = repo_root / "apps/game"
    if not game_dir.is_dir():
        raise SystemExit(f"Error: missing game directory: {game_dir}")

    rel_paths: Set[Path] = {apps_init}

    for py_file in game_dir.rglob("*.py"):
        if "__pycache__" in py_file.parts:
            continue
        rel_paths.add(py_file.relative_to(repo_root))

    assets_dir = game_dir / "assets"
    game_rel = Path(f"apps/game/assets/games/{game_name}.json")
    game_path = repo_root / game_rel
    game_data = load_json_object(game_path, "game")

    raw_levels = game_data.get("levels")
    if not isinstance(raw_levels, list) or len(raw_levels) < 1:
        raise SystemExit(f"Error: 'levels' must be a non-empty list in {game_path}")

    rel_paths.add(game_rel)
    sprites_needed: Set[str] = set()

    for raw_level in raw_levels:
        level_name = validate_plain_name(raw_level, "level name", game_path, reject_json=True)
        level_rel = Path(f"apps/game/assets/levels/{level_name}.json")
        level_path = repo_root / level_rel
        level_data = load_json_object(level_path, "level")
        rel_paths.add(level_rel)

        sky = level_data.get("sky")
        sprites_needed.add(validate_plain_name(sky, "sky sprite", level_path))

        for layer in ("background", "foreground"):
            entries = level_data.get(layer)
            if not isinstance(entries, list):
                raise SystemExit(f"Error: level field {layer!r} must be a list in {level_path}")
            for idx, entry in enumerate(entries):
                if not isinstance(entry, dict) or "sprite" not in entry:
                    raise SystemExit(
                        f"Error: level {layer}[{idx}] must be an object with 'sprite' in {level_path}"
                    )
                sprites_needed.add(
                    validate_plain_name(entry["sprite"], f"{layer}[{idx}].sprite", level_path)
                )

    for sprite_name in sorted(sprites_needed):
        sprite_rel = Path(f"apps/game/assets/sprites/{sprite_name}")
        sprite_path = assets_dir / "sprites" / sprite_name
        if not sprite_path.is_file():
            raise SystemExit(f"Error: missing referenced sprite: {sprite_path}")
        rel_paths.add(sprite_rel)

    return sorted(rel_paths, key=lambda p: p.as_posix())


def find_stale_entries(target_root: Path, keep_relpaths: Set[str]) -> Tuple[List[Path], List[Path]]:
    """Collect stale files and directories that will be empty under target_root."""
    stale_files: List[Path] = []
    stale_dirs: List[Path] = []
    if not target_root.exists():
        return stale_files, stale_dirs

    keep_dirs: Set[Path] = {target_root}
    for rel in keep_relpaths:
        cur = target_root / rel
        for parent in cur.parents:
            keep_dirs.add(parent)
            if parent == target_root:
                break

    for dirpath, dirnames, filenames in os.walk(target_root, topdown=False):
        dp = Path(dirpath)
        for fname in filenames:
            fpath = dp / fname
            rel_posix = fpath.relative_to(target_root).as_posix()
            if rel_posix not in keep_relpaths:
                stale_files.append(fpath)
        if dp != target_root and dp not in keep_dirs:
            stale_dirs.append(dp)
        for dname in dirnames:
            sub = dp / dname
            if sub not in keep_dirs and sub not in stale_dirs:
                stale_dirs.append(sub)

    stale_files.sort()
    stale_dirs.sort(key=lambda p: len(p.parts), reverse=True)
    return stale_files, stale_dirs


def format_bytes(num_bytes: int) -> str:
    """Format byte count for human-readable output."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 * 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes / (1024 * 1024):.2f} MB"


def format_usage(path: Path) -> str:
    """Return formatted disk usage string for path."""
    usage = shutil.disk_usage(path)
    return (
        f"total={format_bytes(usage.total)}, "
        f"used={format_bytes(usage.used)}, "
        f"free={format_bytes(usage.free)}"
    )


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Deploy minimal matrix-portal game files to a CircuitPython volume."
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=DEFAULT_DEST,
        help=f"Target CircuitPython mount or directory (default: {DEFAULT_DEST})",
    )
    parser.add_argument(
        "--game",
        default=None,
        help="Game definition name under apps/game/assets/games/ (default: config.DEFAULT_GAME)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned copies and stale deletions without modifying disk",
    )
    return parser.parse_args(argv)


def main(argv: List[str]) -> int:
    args = parse_args(argv)
    dest: Path = args.dest
    game_name = args.game if args.game is not None else read_default_game(REPO_ROOT / "apps/game/config.py")

    manifest = collect_manifest(REPO_ROOT, game_name)
    total_bytes = sum((REPO_ROOT / rel).stat().st_size for rel in manifest)
    keep_relpaths = {rel.as_posix() for rel in manifest}

    if not dest.is_dir():
        raise SystemExit(f"Error: destination does not exist or is not a directory: {dest}")

    target_root = dest / APP_DIR_NAME
    stale_files, stale_dirs = find_stale_entries(target_root, keep_relpaths)

    print(f"Game: {game_name}")
    print(f"Destination: {target_root}")
    print(f"Disk before: {format_usage(dest)}")
    print(f"Manifest: {len(manifest)} files ({format_bytes(total_bytes)})")
    print(f"Stale to remove: {len(stale_files)} files, {len(stale_dirs)} directories")

    if args.dry_run:
        print("\nFiles to deploy:")
        for rel in manifest:
            size = (REPO_ROOT / rel).stat().st_size
            print(f"  + {rel.as_posix()} ({size} B)")
        if stale_files:
            print("\nStale files to remove:")
            for sf in stale_files:
                print(f"  - {sf.relative_to(target_root).as_posix()}")
        if stale_dirs:
            print("\nStale directories to remove:")
            for sd in stale_dirs:
                print(f"  - {sd.relative_to(target_root).as_posix()}/")
        code_py = dest / "code.py"
        if not code_py.exists():
            print(f"\nWould create: {code_py}")
        elif code_py.read_text(encoding="utf-8", errors="replace") != CODE_PY_CONTENT:
            print(f"\nWarning: existing {code_py} differs from expected bootstrap (will leave untouched)")
        print("\nDry run complete; no changes made.")
        return 0

    removed_files = 0
    for sf in stale_files:
        try:
            sf.unlink()
            removed_files += 1
        except FileNotFoundError:
            pass

    removed_dirs = 0
    for sd in stale_dirs:
        try:
            sd.rmdir()
            removed_dirs += 1
        except OSError:
            pass

    copied = 0
    unchanged = 0
    for rel in manifest:
        src = REPO_ROOT / rel
        dst = target_root / rel
        data = src.read_bytes()
        if dst.is_file():
            try:
                if dst.read_bytes() == data:
                    unchanged += 1
                    continue
            except OSError:
                pass
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        copied += 1

    code_py = dest / "code.py"
    if not code_py.exists():
        code_py.write_text(CODE_PY_CONTENT, encoding="utf-8")
        print(f"Created {code_py}")
    elif code_py.read_text(encoding="utf-8", errors="replace") != CODE_PY_CONTENT:
        print(f"Warning: existing {code_py} differs from expected bootstrap (left untouched)")

    if hasattr(os, "sync"):
        os.sync()

    print(
        f"Done: {copied} copied, {unchanged} unchanged, "
        f"{removed_files} stale files removed, {removed_dirs} stale dirs removed"
    )
    print(f"Disk after: {format_usage(dest)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
