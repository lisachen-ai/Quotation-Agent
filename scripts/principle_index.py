#!/usr/bin/env python3
"""Fingerprint index for the user's principle/ folder (initialization, stage 3).

Commands (each prints one line of JSON on stdout):
  scan <principle_dir>                  compare references/ with .index.json
  mark <principle_dir> <rel_path>...    record current fingerprints
  forget <principle_dir> <rel_path>...  drop entries from the index
  init-step <principle_dir> <round>     record initialization progress
  create <principle_dir>                make references/ and copy the template, never overwriting
  mark-principles <principle_dir>       snapshot principles.md sections
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent))
from quote_constants import (  # noqa: E402
    INDEX_FILENAME, INDEX_OPERATION_ERROR, INIT_ROUNDS, PRINCIPLE_CREATE_ERROR, PRINCIPLES_FILENAME,
    PRINCIPLES_INDEX_KEY,
    REFERENCES_DIRNAME, SECTION_HEADING_PREFIXES, STATUS_CONFIRMED, STATUS_LINE_PREFIX,
    TIME_FORMAT,
)

CHUNK_BYTES = 64 * 1024
TEMPLATE_PATH = Path(__file__).resolve().parent.parent / "templates" / "principles-template.md"
STATUS_SEPARATOR = "｜"


def _now() -> str:
    return datetime.now().strftime(TIME_FORMAT)


def _nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def _sha256_chunks(chunks: Iterable[bytes]) -> str:
    h = hashlib.sha256()
    for chunk in chunks:
        h.update(chunk)
    return h.hexdigest()


def _sha256_bytes(data: bytes) -> str:
    return _sha256_chunks((data,))


def _sha256(path: Path) -> str:
    with path.open("rb") as f:
        return _sha256_chunks(iter(lambda: f.read(CHUNK_BYTES), b""))


def split_sections(text: str) -> List[Tuple[str, str]]:
    """Split principles.md into (heading, body) pairs in file order.

    Headings are lines starting with SECTION_HEADING_PREFIXES; text before the first
    heading (title, status line) is dropped. Line endings and trailing spaces are
    normalized and blank lines around a body are removed. A repeated heading gets
    " (2)", " (3)", ... appended to its key so each copy is tracked separately; the
    suffix keeps increasing until the key is unique (a heading may itself end in " (2)").
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    sections = []  # type: List[Tuple[str, List[str]]]
    used = set()  # type: set
    for line in (l.rstrip() for l in lines):
        if line.startswith(SECTION_HEADING_PREFIXES):
            base = key = line.strip()
            n = 1
            while key in used:
                n += 1
                key = "%s (%d)" % (base, n)
            used.add(key)
            sections.append((key, []))
        elif sections:
            sections[-1][1].append(line)
    return [(key, "\n".join(body).strip("\n")) for key, body in sections]


def _diff_sections(old: Dict[str, str], new: List[Tuple[str, str]]) -> List[dict]:
    changes = []  # type: List[dict]
    new_keys = set()
    for key, body in new:
        new_keys.add(key)
        if key not in old:
            changes.append({"section": key, "kind": "added", "before": None, "after": body})
        elif old[key] != body:
            changes.append({"section": key, "kind": "modified", "before": old[key], "after": body})
    for key, body in old.items():
        if key not in new_keys:
            changes.append({"section": key, "kind": "removed", "before": body, "after": None})
    return changes


def _principles_status(principles_md: Path, snapshot: Optional[dict]) -> Optional[dict]:
    """Compare principles.md with its snapshot; None if the file cannot be read."""
    try:
        data = principles_md.read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    if snapshot is None:
        return {"baseline": "missing"}
    if snapshot.get("sha256") == _sha256_bytes(data):
        return {"changed": []}
    return {"changed": _diff_sections(snapshot["sections"], split_sections(text))}


def _list_references(principle_dir: Path) -> Dict[str, Path]:
    root = principle_dir / REFERENCES_DIRNAME
    found = {}  # type: Dict[str, Path]
    if not root.is_dir():
        return found
    real_root = root.resolve()
    for p in root.rglob("*"):
        rel = p.relative_to(root)
        if any(part.startswith(".") for part in rel.parts) or not p.is_file():
            continue
        if real_root not in p.resolve().parents:  # symlink pointing outside references/
            continue
        found[_nfc(rel.as_posix())] = p
    return found


def read_status(principles_md: Path) -> str:
    """Return "done" if the status line says confirmed, else "in_progress"."""
    try:
        text = principles_md.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return "in_progress"
    for line in text.splitlines():
        if line.startswith(STATUS_LINE_PREFIX):
            value = line[len(STATUS_LINE_PREFIX):].split(STATUS_SEPARATOR, 1)[0].strip()
            return "done" if value == STATUS_CONFIRMED else "in_progress"
    return "in_progress"


def _read_index(principle_dir: Path) -> dict:
    empty = {"init": {}, "files": {}}
    try:
        data = json.loads((principle_dir / INDEX_FILENAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return empty
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        return empty
    init = data.get("init", {})
    if not isinstance(init, dict):
        init = {}
    files = {_nfc(k): v for k, v in data["files"].items() if isinstance(v, dict)}
    out = {"init": init, "files": files}
    snapshot = data.get(PRINCIPLES_INDEX_KEY)
    if isinstance(snapshot, dict) and isinstance(snapshot.get("sections"), dict):
        out[PRINCIPLES_INDEX_KEY] = snapshot
    return out


def _write_index(principle_dir: Path, index: dict) -> None:
    tmp_name = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=str(principle_dir),
                                         delete=False) as tmp:
            tmp_name = tmp.name
            json.dump(index, tmp, ensure_ascii=False, indent=2)
        os.replace(tmp_name, str(principle_dir / INDEX_FILENAME))
    except BaseException:
        if tmp_name and os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise


def _normalize_rel(rel: str) -> str:
    """Lexically normalize a references/-relative path to the key form scan produces."""
    return _nfc(Path(os.path.normpath(rel)).as_posix())


def scan(principle_dir: Path) -> dict:
    """Report initialization status and reference or principle changes."""
    principle_dir = Path(principle_dir)
    principles_md = principle_dir / PRINCIPLES_FILENAME
    status = read_status(principles_md) if principles_md.is_file() else "missing"
    index = _read_index(principle_dir)
    current = _list_references(principle_dir)
    recorded = index["files"]
    result = {"new": [], "changed": [], "deleted": [], "unchanged": [],
              "unreadable": []}  # type: Dict[str, List[str]]
    for rel, path in current.items():
        try:
            digest = _sha256(path)
        except OSError:
            result["unreadable"].append(rel)
            continue
        entry = recorded.get(rel)
        if entry is None:
            result["new"].append(rel)
        elif entry.get("sha256") == digest:
            result["unchanged"].append(rel)
        else:
            result["changed"].append(rel)
    result["deleted"] = [rel for rel in recorded if rel not in current]
    round_ = index["init"].get("round")
    if status == "missing" or round_ not in INIT_ROUNDS:
        round_ = "0"
    principles = None  # type: Optional[dict]
    if status == "done":
        principles = _principles_status(principles_md, index.get(PRINCIPLES_INDEX_KEY))
        if principles is None:
            result["unreadable"].append(PRINCIPLES_FILENAME)
    out = {"status": status, "round": round_}
    out.update({k: sorted(v) for k, v in result.items()})
    out["principles"] = principles
    return out


def mark(principle_dir: Path, rel_paths: List[str]) -> int:
    """Record fingerprints for the confirmed reference files."""
    principle_dir = Path(principle_dir)
    root = (principle_dir / REFERENCES_DIRNAME).resolve()
    resolved = {}  # type: Dict[str, Path]
    listed = None  # type: Optional[Dict[str, Path]]
    for raw in rel_paths:
        rel = _normalize_rel(raw)
        path = (root / rel).resolve()
        if not path.is_file():  # NFC key vs. differently normalized name on disk
            if listed is None:
                listed = _list_references(principle_dir)
            path = listed.get(rel, path).resolve()
        if (root not in path.parents or not path.is_file()
                or any(part.startswith(".") for part in Path(rel).parts)):
            raise ValueError("not a file inside %s/: %s" % (REFERENCES_DIRNAME, raw))
        resolved[rel] = path
    index = _read_index(principle_dir)
    now = _now()
    for rel, path in resolved.items():
        index["files"][rel] = {"sha256": _sha256(path), "read_at": now}
    _write_index(principle_dir, index)
    return len(resolved)


def forget(principle_dir: Path, rel_paths: List[str]) -> int:
    """Remove acknowledged reference paths from the index."""
    principle_dir = Path(principle_dir)
    index = _read_index(principle_dir)
    removed = 0
    for raw in rel_paths:
        if index["files"].pop(_normalize_rel(raw), None) is not None:
            removed += 1
    _write_index(principle_dir, index)
    return removed


def init_step(principle_dir: Path, round_: str) -> str:
    """Persist the validated initialization round."""
    if round_ not in INIT_ROUNDS:
        raise ValueError("round must be one of %s" % ", ".join(INIT_ROUNDS))
    principle_dir = Path(principle_dir)
    index = _read_index(principle_dir)
    index["init"] = {"round": round_, "updated_at": _now()}
    _write_index(principle_dir, index)
    return round_


def create(principle_dir: Path) -> dict:
    """Create references/ and principles.md from the template, keeping anything that exists."""
    principle_dir = Path(principle_dir)
    out = {"created": [], "kept": []}
    refs = principle_dir / REFERENCES_DIRNAME
    if refs.is_dir():
        out["kept"].append(REFERENCES_DIRNAME)
    else:
        refs.mkdir(parents=True)  # raises when a plain file blocks the folder
        out["created"].append(REFERENCES_DIRNAME)
    target = principle_dir / PRINCIPLES_FILENAME
    if target.exists():
        out["kept"].append(PRINCIPLES_FILENAME)
    else:
        started = False
        try:
            with TEMPLATE_PATH.open("rb") as src, target.open("xb") as dst:  # "x" never overwrites
                started = True
                shutil.copyfileobj(src, dst)
        except OSError:
            if started:
                target.unlink()  # drop only the partial file this call created
            raise
        out["created"].append(PRINCIPLES_FILENAME)
    return out


def mark_principles(principle_dir: Path) -> None:
    """Snapshot the current principles.md sections into the index."""
    principle_dir = Path(principle_dir)
    principles_md = principle_dir / PRINCIPLES_FILENAME
    if not principles_md.is_file():
        raise ValueError("%s not found in %s" % (PRINCIPLES_FILENAME, principle_dir))
    data = principles_md.read_bytes()
    sections = split_sections(data.decode("utf-8"))
    index = _read_index(principle_dir)
    index[PRINCIPLES_INDEX_KEY] = {"sha256": _sha256_bytes(data), "sections": dict(sections),
                                   "marked_at": _now()}
    _write_index(principle_dir, index)


def main(argv=None) -> int:
    """Dispatch index commands and report safe CLI results."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("scan", "mark", "forget", "init-step", "mark-principles", "create"):
        p = sub.add_parser(name)
        p.add_argument("principle_dir")
        if name in ("mark", "forget"):
            p.add_argument("files", nargs="+")
        elif name == "init-step":
            p.add_argument("round")
    args = parser.parse_args(argv)
    pdir = Path(args.principle_dir)
    try:
        if args.command == "scan":
            out = scan(pdir)
        elif args.command == "mark":
            out = {"marked": mark(pdir, args.files)}
        elif args.command == "forget":
            out = {"forgotten": forget(pdir, args.files)}
        elif args.command == "mark-principles":
            mark_principles(pdir)
            out = {"marked": PRINCIPLES_INDEX_KEY}
        elif args.command == "create":
            try:
                out = create(pdir)
            except OSError:
                print("error: " + PRINCIPLE_CREATE_ERROR, file=sys.stderr)
                return 1
        else:
            out = {"round": init_step(pdir, args.round)}
    except (ValueError, OSError):
        print("error: " + INDEX_OPERATION_ERROR, file=sys.stderr)
        return 1
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
