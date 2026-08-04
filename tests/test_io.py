from pathlib import Path

import pytest

from factorlab.io import read_dataset
from factorlab.models import ValidationError


def test_fixture_loads() -> None:
    provenance, observations = read_dataset(Path("fixtures/point_in_time.json"))
    assert provenance.license == "CC0-1.0"
    assert len(observations) == 5


def test_duplicate_json_key_fails(tmp_path: Path) -> None:
    path = tmp_path / "duplicate.json"
    path.write_text('{"provenance":{},"provenance":{},"observations":[]}', encoding="utf-8")
    with pytest.raises(ValidationError, match="duplicate JSON key"):
        read_dataset(path)
