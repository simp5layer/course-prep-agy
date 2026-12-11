#!/usr/bin/env python3
"""Register and open an Obsidian vault and Markdown note automatically.

Usage:
  open_obsidian.py [--vault PATH] [--note PATH] [--config PATH]
                   [--no-restart] [--dry-run] [--self-test]
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile
import time
from typing import Callable
import urllib.parse


def default_obsidian_config_path() -> Path:
    """Return the platform-specific path to Obsidian's global obsidian.json."""
    home = Path.home()
    if sys.platform == "darwin":
        return home / "Library" / "Application Support" / "obsidian" / "obsidian.json"
    if os.name == "nt":
        appdata = Path(os.environ.get("APPDATA", str(home / "AppData" / "Roaming")))
        return appdata / "obsidian" / "obsidian.json"
    xdg_config = Path(os.environ.get("XDG_CONFIG_HOME", str(home / ".config")))
    return xdg_config / "obsidian" / "obsidian.json"


def load_obsidian_config(config_path: Path) -> dict:
    """Load obsidian.json, returning a default structure if missing."""
    if not config_path.exists():
        return {"vaults": {}}
    raw = config_path.read_text(encoding="utf-8")
    if not raw.strip():
        return {"vaults": {}}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object in {config_path}")
    vaults = data.get("vaults")
    if vaults is None:
        data["vaults"] = {}
    elif not isinstance(vaults, dict):
        raise ValueError(f"Expected 'vaults' object in {config_path}")
    return data


def atomic_write_json(target: Path, data: dict) -> None:
    """Atomically write JSON to target with fsync."""
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(
        dir=str(target.parent), prefix=".obsidian-", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def find_registered_vault_id(data: dict, vault_path: Path) -> str | None:
    """Find an existing vault ID in obsidian.json matching vault_path."""
    target_real = os.path.realpath(str(vault_path))
    for vid, entry in (data.get("vaults") or {}).items():
        if not isinstance(entry, dict):
            continue
        epath = entry.get("path")
        if epath and os.path.realpath(str(epath)) == target_real:
            return vid
    return None


def resolve_vault_and_note(
    vault_arg: str | None,
    note_arg: str | None,
    config_data: dict,
) -> tuple[Path, Path | None]:
    """Resolve vault_path and optional note_path, validating containment."""
    note_path = Path(note_arg).expanduser().resolve() if note_arg else None

    if vault_arg:
        vault_path = Path(vault_arg).expanduser().resolve()
    elif note_path is not None:
        vault_path = None
        registered_paths = {
            os.path.realpath(str(entry["path"])): Path(str(entry["path"])).resolve()
            for entry in (config_data.get("vaults") or {}).values()
            if isinstance(entry, dict) and entry.get("path")
        }
        for parent in note_path.parents:
            parent_real = os.path.realpath(str(parent))
            if (parent / ".obsidian").is_dir() or parent_real in registered_paths:
                vault_path = parent
                break
        if vault_path is None:
            vault_path = note_path.parent
    else:
        vault_path = (Path.cwd() / "Vault").resolve()

    if note_path is not None and not note_path.is_relative_to(vault_path):
        raise ValueError(
            f"Note path '{note_path}' is outside vault directory '{vault_path}'."
        )

    return vault_path, note_path


def is_obsidian_running() -> bool:
    """Check whether Obsidian is currently running."""
    if sys.platform == "darwin":
        res = subprocess.run(
            ["pgrep", "-x", "Obsidian"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return res.returncode == 0
    if os.name == "nt":
        res = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq Obsidian.exe"],
            capture_output=True,
            text=True,
        )
        return "Obsidian.exe" in (res.stdout or "")
    res = subprocess.run(
        ["pgrep", "-xi", "obsidian"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return res.returncode == 0


def quit_obsidian_gracefully() -> None:
    """Ask Obsidian to quit gracefully so it flushes obsidian.json."""
    if sys.platform == "darwin":
        subprocess.run(
            ["osascript", "-e", 'tell application "Obsidian" to quit'],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    elif os.name == "nt":
        subprocess.run(
            ["taskkill", "/IM", "Obsidian.exe"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    else:
        subprocess.run(
            ["pkill", "-TERM", "-xi", "obsidian"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def launch_uri(uri: str) -> None:
    """Open an obsidian:// URI using the OS protocol handler."""
    if sys.platform == "darwin":
        subprocess.run(["open", uri], check=True)
    elif os.name == "nt":
        os.startfile(uri)  # type: ignore[attr-defined]
    else:
        subprocess.run(["xdg-open", uri], check=True)


def generate_vault_id(existing_vaults: dict) -> str:
    """Generate a unique 16-character lowercase hex vault ID."""
    while True:
        vid = secrets.token_hex(8)
        if vid not in existing_vaults:
            return vid


def build_open_uri(vault_id: str, vault_path: Path, note_path: Path | None) -> str:
    """Build an obsidian://open URI targeting vault_id and optional note_path."""
    if note_path is None:
        return f"obsidian://open?vault={vault_id}"
    rel_posix = note_path.relative_to(vault_path).as_posix()
    encoded_file = urllib.parse.quote(rel_posix, safe="")
    return f"obsidian://open?vault={vault_id}&file={encoded_file}"


def open_obsidian_vault(
    vault_arg: str | None = None,
    note_arg: str | None = None,
    config_path: Path | None = None,
    no_restart: bool = False,
    dry_run: bool = False,
    is_running_fn: Callable[[], bool] = is_obsidian_running,
    quit_fn: Callable[[], None] = quit_obsidian_gracefully,
    launch_fn: Callable[[str], None] = launch_uri,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict:
    """Register vault if needed and open it (and optional note) in Obsidian."""
    cfg_path = config_path or default_obsidian_config_path()
    data = load_obsidian_config(cfg_path)
    vault_path, note_path = resolve_vault_and_note(vault_arg, note_arg, data)

    if not dry_run:
        vault_path.mkdir(parents=True, exist_ok=True)
        (vault_path / ".obsidian").mkdir(parents=True, exist_ok=True)
        if note_path is not None:
            note_path.parent.mkdir(parents=True, exist_ok=True)
            note_path.touch(exist_ok=True)

    vault_id = find_registered_vault_id(data, vault_path)
    registered_new = False
    restarted_obsidian = False
    was_running = is_running_fn()

    if vault_id is None:
        registered_new = True
        if was_running and not no_restart and not dry_run:
            quit_fn()
            deadline = time.monotonic() + 8.0
            while is_running_fn():
                if time.monotonic() >= deadline:
                    raise TimeoutError(
                        "Obsidian did not exit gracefully within 8 seconds; "
                        "please quit Obsidian manually and retry."
                    )
                sleep_fn(0.2)
            sleep_fn(0.3)
            restarted_obsidian = True
            # Re-read obsidian.json after exit so Obsidian's flushed state is preserved.
            data = load_obsidian_config(cfg_path)
            vault_id = find_registered_vault_id(data, vault_path)
            if vault_id is not None:
                registered_new = False

        if vault_id is None:
            vault_id = generate_vault_id(data.get("vaults") or {})
            if not dry_run:
                data.setdefault("vaults", {})[vault_id] = {
                    "path": str(vault_path),
                    "ts": int(time.time() * 1000),
                    "open": True,
                }
                atomic_write_json(cfg_path, data)

    uri = build_open_uri(vault_id, vault_path, note_path)
    launched = False

    if not dry_run:
        launch_fn(uri)
        launched = True
        cold_start = (not was_running) or restarted_obsidian
        if cold_start and note_path is not None:
            sleep_fn(1.5)
            launch_fn(uri)

    return {
        "vault": str(vault_path),
        "vault_id": vault_id,
        "note": str(note_path) if note_path is not None else None,
        "uri": uri,
        "registered_new": registered_new,
        "restarted_obsidian": restarted_obsidian,
        "launched": launched,
        "dry_run": dry_run,
    }


def self_test() -> int:
    """Run isolated tests without touching real obsidian.json or Obsidian."""
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        cfg_path = tmp_path / "obsidian.json"

        # Pre-seed an unrelated existing vault to verify it stays intact.
        existing_vault = tmp_path / "PersonalVault"
        existing_vault.mkdir(parents=True)
        cfg_path.write_text(
            json.dumps(
                {
                    "vaults": {
                        "0011223344556677": {
                            "path": str(existing_vault.resolve()),
                            "ts": 1700000000000,
                            "open": True,
                        }
                    }
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        launched_uris: list[str] = []

        # 1. Brand-new course vault + missing Module 1.md (Obsidian closed).
        course1_vault = tmp_path / "CourseOne" / "Vault"
        course1_note = course1_vault / "Module 1.md"
        res1 = open_obsidian_vault(
            vault_arg=str(course1_vault),
            note_arg=str(course1_note),
            config_path=cfg_path,
            is_running_fn=lambda: False,
            quit_fn=lambda: None,
            launch_fn=launched_uris.append,
            sleep_fn=lambda _s: None,
        )
        assert res1["registered_new"] is True
        assert res1["restarted_obsidian"] is False
        assert res1["launched"] is True
        assert len(res1["vault_id"]) == 16
        assert "file=Module%201.md" in res1["uri"]
        assert (course1_vault / ".obsidian").is_dir()
        assert course1_note.is_file()
        assert len(launched_uris) == 2  # cold-start double launch

        # 2. Re-run on same vault (Obsidian running) -> reuses vault_id, no restart.
        launched_uris.clear()
        quit_calls = []
        res2 = open_obsidian_vault(
            vault_arg=str(course1_vault),
            note_arg=str(course1_note),
            config_path=cfg_path,
            is_running_fn=lambda: True,
            quit_fn=lambda: quit_calls.append("quit"),
            launch_fn=launched_uris.append,
            sleep_fn=lambda _s: None,
        )
        assert res2["registered_new"] is False
        assert res2["restarted_obsidian"] is False
        assert res2["vault_id"] == res1["vault_id"]
        assert quit_calls == []
        assert len(launched_uris) == 1

        # 3. Second distinct course Vault/ -> distinct 16-hex ID; Obsidian restarted once.
        launched_uris.clear()
        running_state = {"running": True}

        def fake_is_running() -> bool:
            return running_state["running"]

        def fake_quit() -> None:
            running_state["running"] = False

        course2_vault = tmp_path / "CourseTwo" / "Vault"
        course2_note = course2_vault / "Module 1.md"
        res3 = open_obsidian_vault(
            vault_arg=str(course2_vault),
            note_arg=str(course2_note),
            config_path=cfg_path,
            is_running_fn=fake_is_running,
            quit_fn=fake_quit,
            launch_fn=launched_uris.append,
            sleep_fn=lambda _s: None,
        )
        assert res3["registered_new"] is True
        assert res3["restarted_obsidian"] is True
        assert res3["vault_id"] != res1["vault_id"]
        assert len(launched_uris) == 2

        saved = load_obsidian_config(cfg_path)
        assert "0011223344556677" in saved["vaults"]
        assert len(saved["vaults"]) == 3

        # 4. Auto-detect --vault from nested --note when .obsidian/ is in parent dir.
        launched_uris.clear()
        nested_note = course1_vault / "Subfolder" / "Module 2.md"
        res4 = open_obsidian_vault(
            vault_arg=None,
            note_arg=str(nested_note),
            config_path=cfg_path,
            is_running_fn=lambda: True,
            quit_fn=lambda: None,
            launch_fn=launched_uris.append,
            sleep_fn=lambda _s: None,
        )
        assert res4["vault"] == str(course1_vault.resolve())
        assert res4["vault_id"] == res1["vault_id"]
        assert res4["registered_new"] is False
        assert "file=Subfolder%2FModule%202.md" in res4["uri"]

        # 5. Dry-run on unregistered vault does not mutate disk or quit Obsidian.
        dry_vault = tmp_path / "DryCourse" / "Vault"
        dry_note = dry_vault / "Module 1.md"
        dry_quits = []
        dry_launches = []
        res5 = open_obsidian_vault(
            vault_arg=str(dry_vault),
            note_arg=str(dry_note),
            config_path=cfg_path,
            dry_run=True,
            is_running_fn=lambda: True,
            quit_fn=lambda: dry_quits.append("quit"),
            launch_fn=dry_launches.append,
            sleep_fn=lambda _s: None,
        )
        assert res5["dry_run"] is True
        assert res5["registered_new"] is True
        assert res5["launched"] is False
        assert not dry_vault.exists()
        assert dry_quits == []
        assert dry_launches == []
        assert len(load_obsidian_config(cfg_path)["vaults"]) == 3

    print("self-test OK")
    return 0


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Register and open an Obsidian vault and note automatically."
    )
    parser.add_argument("--vault", help="Path to Obsidian vault directory (default: ./Vault)")
    parser.add_argument("--note", help="Path to Markdown note inside the vault")
    parser.add_argument("--config", help="Override path to obsidian.json")
    parser.add_argument(
        "--no-restart",
        action="store_true",
        help="Do not gracefully quit Obsidian when registering a brand-new vault",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview vault resolution and URI without modifying files or launching",
    )
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="Run isolated self-tests and exit",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.self_test:
        return self_test()

    try:
        cfg_path = Path(args.config).expanduser().resolve() if args.config else None
        result = open_obsidian_vault(
            vault_arg=args.vault,
            note_arg=args.note,
            config_path=cfg_path,
            no_restart=args.no_restart,
            dry_run=args.dry_run,
        )
    except Exception as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
