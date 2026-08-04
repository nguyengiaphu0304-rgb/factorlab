from __future__ import annotations

import io
import json
import tarfile
import zipfile
from pathlib import Path

import pytest

from scripts.release_evidence import generate, verify
from scripts.release_verify import canonical_sdist, inspect_wheel


def _metadata(name: str = "factorlab-research", version: str = "1.0.0") -> bytes:
    return f"Metadata-Version: 2.4\nName: {name}\nVersion: {version}\n\n".encode()


def _sdist(path: Path, members: list[tuple[str, bytes, str]]) -> None:
    with tarfile.open(path, "w:gz") as archive:
        for name, content, kind in members:
            info = tarfile.TarInfo(name)
            if kind == "symlink":
                info.type = tarfile.SYMTYPE
                info.linkname = "README.md"
                archive.addfile(info)
            else:
                info.size = len(content)
                archive.addfile(info, io.BytesIO(content))


def _wheel(path: Path, metadata: bytes | None = None, *, duplicate: bool = False) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("factorlab/__init__.py", b"__version__ = '1.0.0'\n")
        archive.writestr("factorlab_research-1.0.0.dist-info/METADATA", metadata or _metadata())
        if duplicate:
            archive.writestr("factorlab/__init__.py", b"tampered\n")


def test_release_evidence_is_deterministic_and_exact(tmp_path: Path) -> None:
    checked = tmp_path / "checked"
    generated = tmp_path / "generated"
    generate(checked)
    generate(generated)
    assert {path.name: path.read_bytes() for path in checked.iterdir()} == {
        path.name: path.read_bytes() for path in generated.iterdir()
    }
    verify(checked)


def test_release_evidence_rejects_drift_and_extra_file(tmp_path: Path) -> None:
    output = tmp_path / "evidence"
    generate(output)
    manifest = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
    manifest["synthetic_only"] = False
    (output / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(ValueError, match="drift"):
        verify(output)
    generate(output)
    (output / "unexpected.txt").write_text("unexpected", encoding="utf-8")
    with pytest.raises(ValueError, match="file set"):
        verify(output)


@pytest.mark.parametrize(
    "name",
    [
        "/factorlab_research-1.0.0/PKG-INFO",
        "factorlab_research-1.0.0/../PKG-INFO",
        "factorlab_research-1.0.0\\PKG-INFO",
    ],
)
def test_sdist_rejects_unsafe_paths(tmp_path: Path, name: str) -> None:
    archive = tmp_path / "unsafe.tar.gz"
    _sdist(archive, [(name, _metadata(), "file")])
    with pytest.raises(ValueError):
        canonical_sdist(archive)


def test_sdist_rejects_links_and_duplicate_members(tmp_path: Path) -> None:
    link = tmp_path / "link.tar.gz"
    prefix = "factorlab_research-1.0.0/"
    _sdist(
        link,
        [
            (f"{prefix}PKG-INFO", _metadata(), "file"),
            (f"{prefix}README.md", b"", "symlink"),
        ],
    )
    with pytest.raises(ValueError, match="non-regular"):
        canonical_sdist(link)

    duplicate = tmp_path / "duplicate.tar.gz"
    _sdist(
        duplicate,
        [
            (f"{prefix}PKG-INFO", _metadata(), "file"),
            (f"{prefix}PKG-INFO", _metadata(), "file"),
        ],
    )
    with pytest.raises(ValueError, match="uniqueness"):
        canonical_sdist(duplicate)


def test_wheel_rejects_duplicate_and_wrong_identity(tmp_path: Path) -> None:
    duplicate = tmp_path / "duplicate.whl"
    with pytest.warns(UserWarning, match="Duplicate name"):
        _wheel(duplicate, duplicate=True)
    with pytest.raises(ValueError, match="uniqueness"):
        inspect_wheel(duplicate)

    wrong = tmp_path / "wrong.whl"
    _wheel(wrong, _metadata(version="9.9.9"))
    with pytest.raises(ValueError, match="identity"):
        inspect_wheel(wrong)
