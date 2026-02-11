from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Iterable, Optional


REQUIRED_COLUMNS: tuple[str, ...] = (
    "Lead Name",
    "Contact Status",
    "Last Contacted Date",
    "Deal Value",
    "Stage",
    "Converted (Yes/No)",
)


class DataValidationError(ValueError):
    """Raised when the dataset is present but invalid."""


@dataclass(frozen=True)
class Lead:
    lead_name: str
    contact_status: str
    last_contacted_date: Optional[date]
    deal_value: float
    stage: str
    converted: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "Lead Name": self.lead_name,
            "Contact Status": self.contact_status,
            "Last Contacted Date": self.last_contacted_date.isoformat()
            if self.last_contacted_date
            else "",
            "Deal Value": self.deal_value,
            "Stage": self.stage,
            "Converted (Yes/No)": "Yes" if self.converted else "No",
        }


def validate_and_parse_leads(rows: Iterable[dict[str, str]]) -> list[Lead]:
    """
    Validates schema and converts raw CSV rows into typed Lead objects.

    This module enforces strict parsing (e.g., ISO dates) because deterministic,
    rule-based automation depends on predictable inputs.
    """

    rows_list = list(rows)
    _validate_required_columns(rows_list)

    leads: list[Lead] = []
    errors: list[str] = []
    for idx, row in enumerate(rows_list, start=1):
        try:
            leads.append(_parse_lead_row(row))
        except DataValidationError as e:
            errors.append(f"row={idx} {e}")

    if errors:
        errors_sorted = sorted(errors)
        raise DataValidationError("Invalid dataset:\n" + "\n".join(errors_sorted))

    leads_sorted = sorted(leads, key=lambda l: (l.lead_name.lower(), l.stage.lower()))
    return leads_sorted


def _validate_required_columns(rows: list[dict[str, str]]) -> None:
    if not rows:
        raise DataValidationError("Dataset is empty")

    present = set(rows[0].keys())
    missing = [c for c in REQUIRED_COLUMNS if c not in present]
    if missing:
        raise DataValidationError(f"Missing required columns: {missing}")


def _parse_lead_row(row: dict[str, str]) -> Lead:
    lead_name = _required_str(row.get("Lead Name", ""), "Lead Name")
    contact_status = _required_str(row.get("Contact Status", ""), "Contact Status")
    last_contacted_date = _parse_iso_date(row.get("Last Contacted Date", ""))
    deal_value = _parse_non_negative_float(row.get("Deal Value", ""))
    stage = _required_str(row.get("Stage", ""), "Stage")
    converted = _parse_yes_no(row.get("Converted (Yes/No)", ""))

    return Lead(
        lead_name=lead_name,
        contact_status=contact_status,
        last_contacted_date=last_contacted_date,
        deal_value=deal_value,
        stage=stage,
        converted=converted,
    )


def _required_str(value: str, field: str) -> str:
    v = (value or "").strip()
    if not v:
        raise DataValidationError(f"{field} is required")
    return v


def _parse_iso_date(value: str) -> Optional[date]:
    v = (value or "").strip()
    if not v:
        return None
    try:
        return datetime.strptime(v, "%Y-%m-%d").date()
    except ValueError as e:
        raise DataValidationError(
            f"Last Contacted Date must be YYYY-MM-DD or empty, got {v!r}"
        ) from e


def _parse_non_negative_float(value: str) -> float:
    v = (value or "").strip()
    if not v:
        raise DataValidationError("Deal Value is required")
    try:
        num = float(v)
    except ValueError as e:
        raise DataValidationError(f"Deal Value must be a number, got {v!r}") from e
    if num < 0:
        raise DataValidationError(f"Deal Value must be >= 0, got {num}")
    return num


def _parse_yes_no(value: str) -> bool:
    v = (value or "").strip().lower()
    if v in {"yes", "y", "true", "1"}:
        return True
    if v in {"no", "n", "false", "0"}:
        return False
    raise DataValidationError(
        f"Converted (Yes/No) must be Yes/No (or true/false), got {value!r}"
    )

