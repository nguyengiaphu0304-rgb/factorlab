from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Final

from factorlab import __version__

ROOT: Final = Path(__file__).resolve().parents[1]
EVIDENCE_FILES: Final = (
    "point-in-time-report.json",
    "return-report.json",
    "evaluation-report.json",
)
GENERATORS: Final = (
    "scripts/demo.py",
    "scripts/returns_demo.py",
    "scripts/evaluation_demo.py",
    "scripts/release_evidence.py",
)
SOURCES: Final = ("fixtures/point_in_time.json",)


def _sha256(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def _run(script: str, output: Path) -> None:
    subprocess.run(  # noqa: S603 - scripts come only from the fixed release command tuple.
        [sys.executable, script, "--output", str(output)],
        cwd=ROOT,
        check=True,
    )
    subprocess.run(  # noqa: S603 - scripts come only from the fixed release command tuple.
        [sys.executable, script, "--output", str(output), "--verify"],
        cwd=ROOT,
        check=True,
    )


def generate(output_dir: Path) -> None:
    """Generate and independently replay the complete offline evidence set."""
    output_dir.mkdir(parents=True, exist_ok=True)
    commands = (
        ("scripts/demo.py", "point-in-time-report.json"),
        ("scripts/returns_demo.py", "return-report.json"),
        ("scripts/evaluation_demo.py", "evaluation-report.json"),
    )
    for script, name in commands:
        _run(script, output_dir / name)

    reports = {name: _sha256((output_dir / name).read_bytes()) for name in EVIDENCE_FILES}
    generators = {path: _sha256((ROOT / path).read_bytes()) for path in sorted(GENERATORS)}
    sources = {path: _sha256((ROOT / path).read_bytes()) for path in sorted(SOURCES)}
    manifest = {
        "artifact_schema": "factorlab.release-evidence.v1",
        "generators": generators,
        "package_version": __version__,
        "reports": reports,
        "sources": sources,
        "synthetic_only": True,
    }
    encoded = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    (output_dir / "manifest.json").write_text(f"{encoded}\n", encoding="utf-8")


def verify(output_dir: Path) -> None:
    """Regenerate evidence and require an exact checked-in file set and bytes."""
    with tempfile.TemporaryDirectory(prefix="factorlab-evidence-") as temporary:
        regenerated = Path(temporary)
        generate(regenerated)
        expected = tuple(sorted((*EVIDENCE_FILES, "manifest.json")))
        actual = tuple(sorted(path.name for path in output_dir.iterdir() if path.is_file()))
        if actual != expected:
            raise ValueError("release evidence file set is not exact")
        for name in expected:
            if (output_dir / name).read_bytes() != (regenerated / name).read_bytes():
                raise ValueError(f"release evidence drift: {name}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate or verify v1.0 release evidence")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--verify", action="store_true")
    arguments = parser.parse_args()
    if arguments.verify:
        verify(arguments.output_dir)
    else:
        generate(arguments.output_dir)


if __name__ == "__main__":
    main()
