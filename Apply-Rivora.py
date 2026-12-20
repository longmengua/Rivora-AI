"""Safe, local-only source overlay for an exact clean Git baseline (Python 3.12)."""
import argparse
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
from pathlib import Path, PurePosixPath

PACKAGE = Path(__file__).resolve().parent


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args])


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def path_for(root, relative):
    path = PurePosixPath(relative)
    if (path.is_absolute() or not path.parts or path.as_posix() != relative
            or any(part in {".", ".."} or ":" in part or "\\" in part for part in path.parts)
            or any(part.casefold() in {".git", ".runtime", ".venv", ".models", ".env",
                                       "outputs", "dist", "node_modules"} for part in path.parts)):
        raise ValueError(f"Unsafe package path: {relative}")
    target = root
    for part in path.parts:
        target /= part
        if os.path.lexists(target):
            info = target.lstat()
            if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
                raise ValueError(f"Symlink or Windows reparse point: {target}")
    return target


def apply(root, preview):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Choose the project directory")
    if PACKAGE == root or PACKAGE.is_relative_to(root):
        raise ValueError("Extract this package OUTSIDE the Git repo")
    actual = Path(os.fsdecode(git(root, "rev-parse", "--show-toplevel")).strip()).resolve()
    if actual != root:
        raise ValueError("Choose the exact Git repository root")
    manifest = json.loads((PACKAGE / "manifest.json").read_text(encoding="utf-8"))
    if git(root, "rev-parse", "HEAD").decode().strip() != manifest["baseline"]:
        raise ValueError("HEAD differs from the package baseline. Do not force the overlay.")
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        raise ValueError("Working tree is not clean. Commit or separately back up changes first.")
    tracked = {os.fsdecode(p) for p in git(root, "ls-files", "-z").split(b"\0") if p}
    before = set(manifest["baseline_paths"])
    final = manifest["files"]
    deletes = set(manifest["deleted"])
    writes = set(manifest["updated"]) | set(manifest["added"])
    if tracked != before or deletes != before - set(final) or set(manifest["added"]) != set(final) - before:
        raise ValueError("Manifest and Git index do not match")
    if not writes <= set(final) or set(manifest["updated"]) != (writes & before):
        raise ValueError("Invalid write set")
    if len({p.casefold() for p in final}) != len(final):
        raise ValueError("Case-insensitive path collision")
    for relative, expected in final.items():
        source = path_for(PACKAGE / "project", relative)
        dest = path_for(root, relative)
        if not source.is_file() or digest(source) != expected:
            raise ValueError(f"Package file missing or changed: {relative}")
        if relative in manifest["added"] and os.path.lexists(dest):
            raise ValueError(f"New path conflicts with existing file: {relative}")
        if relative in before and not dest.is_file():
            raise ValueError(f"Tracked path is missing or not a regular file: {relative}")
    for relative in deletes:
        if not path_for(root, relative).is_file():
            raise ValueError(f"Deletion target missing: {relative}")
    print(f"Baseline {manifest['baseline']}: {len(writes)} writes, {len(deletes)} deletes, {len(final)} final files")
    if preview:
        print("Preview only. No changes made.")
        return
    # Every path is verified before modifying anything; only the exact tracked
    # obsolete files are unlinked. No recursive deletions and no Git push.
    for relative in sorted(writes):
        source = path_for(PACKAGE / "project", relative)
        dest = path_for(root, relative)
        dest.parent.mkdir(parents=True, exist_ok=True)
        fd, name = tempfile.mkstemp(prefix=".rivora-", dir=dest.parent)
        os.close(fd)
        tmp = Path(name)
        try:
            shutil.copyfile(source, tmp)
            if dest.exists():
                shutil.copymode(dest, tmp)
            os.replace(tmp, dest)
        finally:
            tmp.unlink(missing_ok=True)
    for relative in sorted(deletes):
        path_for(root, relative).unlink()
    subprocess.run(["git", "-C", str(root), "diff", "--check"], check=True)
    print("Overlay complete. Review git status; no commit or push performed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--project-root", type=Path, required=True)
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    try:
        apply(args.project_root, args.preview)
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Stopped: {error}\nIf a write had started, inspect git status before retrying.\n")
