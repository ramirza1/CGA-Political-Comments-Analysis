"""results_io.py: dated results folders, shared by the Python scripts that write results (not run by itself).

    descriptive_results/<name>/runs/<id>/   tables of one run, never overwritten
    descriptive_results/<name>/latest/      copy of the newest run: what write-ups and other scripts read
    graphical_output/<name>/runs|latest/    the same for figures
<id> is the date and time, plus a short label for what changed (e.g. 20261222_2002_kwv1). run_info.json in each folder says
which script, options and input versions made it. Same pattern as the reddit-ai-politicization project.

A partial run (e.g. --skip-cmv) replaces only its own files in latest/. A run that fails leaves latest/ untouched and
its own folder without a run_info.json; delete that folder.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent  # repo root (this file is in scripts/)


def file_hash(path) -> str | None:
    p = Path(path)
    return hashlib.md5(p.read_bytes()).hexdigest()[:10] if p.is_file() else None


class Run:
    def __init__(self, name: str, label: str = "", figures: bool = False, root: Path = REPO):
        stamp = datetime.now().strftime("%Y%m%d_%H%M")
        base, n = stamp + (f"_{label}" if label else ""), 2
        self.id, self.root, self.name = base, Path(root), name
        self.kinds = ["descriptive_results"] + (["graphical_output"] if figures else [])
        while self._dir(self.kinds[0]).exists():
            self.id, n = f"{base}_{n}", n + 1
        for k in self.kinds:
            self._dir(k).mkdir(parents=True)
        self.tables = self._dir("descriptive_results")
        self.figures = self._dir("graphical_output") if figures else None

    def _dir(self, kind: str) -> Path:
        return self.root / kind / self.name / "runs" / self.id

    def finish(self, inputs: dict | None = None, partial: bool = False, **info) -> Path:
        """Write run_info.json and refresh latest/. inputs: {label: path}, recorded with a hash of each file."""
        meta = {"run_id": self.id, "script": Path(sys.argv[0]).name, "options": sys.argv[1:],
                "finished": datetime.now().isoformat(timespec="seconds"), "partial": partial,
                "inputs": {k: {"file": Path(p).name, "md5": file_hash(p)} for k, p in (inputs or {}).items()}, **info}
        for k in self.kinds:
            src = self._dir(k)
            (src / "run_info.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
            refresh(src, src.parent.parent / "latest", keep=partial)
        print(f"Run {self.id} -> {self.tables.parent.parent / 'latest'} (kept in runs/{self.id})")
        return self.tables.parent.parent / "latest"


def refresh(src: Path, latest: Path, keep: bool) -> None:
    latest.mkdir(parents=True, exist_ok=True)
    try:
        new = {f.name for f in src.iterdir() if f.is_file()}
        for f in src.iterdir():
            if f.is_file():
                shutil.copy2(f, latest / f.name)
        if not keep:  # files the new run no longer makes
            for f in latest.iterdir():
                if f.is_file() and f.name not in new:
                    f.unlink()
    except PermissionError as e:
        raise SystemExit(f"Could not update {latest}: {e.filename} is open in another program. Close it, then copy the "
                         f"files of {src} there. The run itself is complete.")


def latest_run(name: str, kind: str = "descriptive_results", root: Path = REPO) -> Path:
    """The newest run's folder under runs/, from latest/run_info.json."""
    p = Path(root) / kind / name / "latest" / "run_info.json"
    if not p.exists():
        raise SystemExit(f"No {p}: run the script that makes it first.")
    return p.parent.parent / "runs" / json.loads(p.read_text(encoding="utf-8"))["run_id"]
