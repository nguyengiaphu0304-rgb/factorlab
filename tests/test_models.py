from datetime import UTC, datetime
from decimal import Decimal

import pytest

from factorlab.models import Observation, Provenance, ValidationError

NOW = datetime(2026, 1, 20, tzinfo=UTC)


def test_provenance_requires_license() -> None:
    with pytest.raises(ValidationError, match="license"):
        Provenance("dataset", "synthetic", "", NOW)


def test_timestamp_must_be_aware() -> None:
    with pytest.raises(ValidationError, match="timezone-aware"):
        Observation("A", datetime(2025, 1, 1), NOW, 0, Decimal(1), Decimal(1), Decimal(1))


@pytest.mark.parametrize("field", ["close", "shares_outstanding", "book_equity"])
def test_non_positive_financial_input_fails(field: str) -> None:
    values = {
        "close": Decimal(1),
        "shares_outstanding": Decimal(1),
        "book_equity": Decimal(1),
    }
    values[field] = Decimal(0)
    with pytest.raises(ValidationError, match="positive"):
        Observation(
            "A", NOW, NOW, 0, values["close"], values["shares_outstanding"], values["book_equity"]
        )


def test_availability_cannot_precede_event() -> None:
    with pytest.raises(ValidationError, match="precede"):
        Observation(
            "A",
            NOW,
            datetime(2025, 1, 1, tzinfo=UTC),
            0,
            Decimal(1),
            Decimal(1),
            Decimal(1),
        )


def test_security_id_must_already_use_nfc() -> None:
    with pytest.raises(ValidationError, match="NFC normalization"):
        Observation(
            "Cafe\u0301",
            NOW,
            NOW,
            0,
            Decimal(1),
            Decimal(1),
            Decimal(1),
        )
