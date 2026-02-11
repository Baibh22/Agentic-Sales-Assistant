from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Optional

from data_loader import load_leads_csv, write_csv
from logger import get_logger
from processor import Lead, validate_and_parse_leads


@dataclass(frozen=True)
class WorkflowResult:
    command: str
    as_of: str
    record_count: int
    result: dict[str, Any]
    rows: list[dict[str, object]]
    csv_path: Optional[str] = None
    json_path: Optional[str] = None

    def to_json_text(self) -> str:
        payload = {
            "command": self.command,
            "as_of": self.as_of,
            "record_count": self.record_count,
            "result": self.result,
            "rows": self.rows,
            "csv_path": self.csv_path,
            "json_path": self.json_path,
        }
        return json.dumps(payload, sort_keys=True, indent=2)


def daily_summary(
    data_path: str | Path,
    *,
    as_of: date,
    save_json: bool = False,
    output_dir: str | Path = "outputs",
) -> WorkflowResult:
    logger = get_logger()
    logger.info("workflow_start", command="daily_summary", data_path=str(data_path), as_of=as_of.isoformat())

    raw_rows = load_leads_csv(data_path)
    leads = validate_and_parse_leads(raw_rows)

    open_leads = [l for l in leads if not _is_closed(l)]
    follow_up = _filter_follow_up_leads(open_leads, as_of=as_of, min_days=7)

    by_stage = _group_pipeline_by_stage(open_leads)
    top_deals = sorted(open_leads, key=lambda l: (-l.deal_value, l.lead_name.lower()))[:5]

    result = {
        "total_leads": len(leads),
        "open_leads": len(open_leads),
        "converted_leads": len([l for l in leads if l.converted]),
        "open_pipeline_value": round(sum(l.deal_value for l in open_leads), 2),
        "follow_up_needed": len(follow_up),
        "by_stage": by_stage,
        "top_open_deals": [
            {
                "Lead Name": l.lead_name,
                "Deal Value": l.deal_value,
                "Stage": l.stage,
                "Last Contacted Date": l.last_contacted_date.isoformat() if l.last_contacted_date else "",
            }
            for l in top_deals
        ],
    }

    rows: list[dict[str, object]] = []
    json_path = _maybe_write_json(
        command="daily_summary",
        payload=result,
        as_of=as_of,
        save_json=save_json,
        output_dir=output_dir,
    )

    logger.info(
        "workflow_end",
        command="daily_summary",
        record_count=len(leads),
        json_path=json_path,
    )
    return WorkflowResult(
        command="daily_summary",
        as_of=as_of.isoformat(),
        record_count=len(leads),
        result=result,
        rows=rows,
        json_path=json_path,
    )


def follow_up_leads(
    data_path: str | Path,
    *,
    as_of: date,
    min_days_since_contact: int = 7,
    save_csv: bool = False,
    save_json: bool = False,
    output_dir: str | Path = "outputs",
) -> WorkflowResult:
    logger = get_logger()
    logger.info(
        "workflow_start",
        command="follow_up_leads",
        data_path=str(data_path),
        as_of=as_of.isoformat(),
        min_days_since_contact=min_days_since_contact,
    )

    raw_rows = load_leads_csv(data_path)
    leads = validate_and_parse_leads(raw_rows)

    open_leads = [l for l in leads if not _is_closed(l)]
    follow_up = _filter_follow_up_leads(
        open_leads, as_of=as_of, min_days=min_days_since_contact
    )

    rows = [_lead_follow_up_row(l, as_of=as_of) for l in follow_up]
    csv_path = _maybe_write_csv(
        command="follow_up_leads",
        rows=rows,
        save_csv=save_csv,
        as_of=as_of,
        output_dir=output_dir,
    )

    result = {
        "follow_up_count": len(follow_up),
        "min_days_since_contact": min_days_since_contact,
        "criteria": "Open leads with no contact date OR last contact >= min_days_since_contact",
    }

    json_path = _maybe_write_json(
        command="follow_up_leads",
        payload={"result": result, "rows": rows},
        as_of=as_of,
        save_json=save_json,
        output_dir=output_dir,
    )

    logger.info(
        "workflow_end",
        command="follow_up_leads",
        record_count=len(leads),
        follow_up_count=len(follow_up),
        csv_path=csv_path,
        json_path=json_path,
    )

    return WorkflowResult(
        command="follow_up_leads",
        as_of=as_of.isoformat(),
        record_count=len(leads),
        result=result,
        rows=rows,
        csv_path=csv_path,
        json_path=json_path,
    )


def weekly_pipeline_report(
    data_path: str | Path,
    *,
    as_of: date,
    save_json: bool = False,
    output_dir: str | Path = "outputs",
) -> WorkflowResult:
    logger = get_logger()
    logger.info("workflow_start", command="weekly_pipeline_report", data_path=str(data_path), as_of=as_of.isoformat())

    raw_rows = load_leads_csv(data_path)
    leads = validate_and_parse_leads(raw_rows)

    open_leads = [l for l in leads if not _is_closed(l)]
    contacted_last_7 = [
        l
        for l in open_leads
        if l.last_contacted_date and (as_of - l.last_contacted_date).days < 7
    ]
    stale_7_plus = _filter_follow_up_leads(open_leads, as_of=as_of, min_days=7)

    by_stage = _group_pipeline_by_stage(open_leads)

    result = {
        "snapshot": "Pipeline snapshot report (weekly use-case)",
        "open_leads": len(open_leads),
        "open_pipeline_value": round(sum(l.deal_value for l in open_leads), 2),
        "contacted_last_7_days": len(contacted_last_7),
        "stale_7_plus_days": len(stale_7_plus),
        "by_stage": by_stage,
    }

    rows: list[dict[str, object]] = []
    json_path = _maybe_write_json(
        command="weekly_pipeline_report",
        payload=result,
        as_of=as_of,
        save_json=save_json,
        output_dir=output_dir,
    )

    logger.info(
        "workflow_end",
        command="weekly_pipeline_report",
        record_count=len(leads),
        json_path=json_path,
    )
    return WorkflowResult(
        command="weekly_pipeline_report",
        as_of=as_of.isoformat(),
        record_count=len(leads),
        result=result,
        rows=rows,
        json_path=json_path,
    )


def lead_conversion_rate(
    data_path: str | Path,
    *,
    as_of: date,
    save_json: bool = False,
    output_dir: str | Path = "outputs",
) -> WorkflowResult:
    logger = get_logger()
    logger.info("workflow_start", command="lead_conversion_rate", data_path=str(data_path), as_of=as_of.isoformat())

    raw_rows = load_leads_csv(data_path)
    leads = validate_and_parse_leads(raw_rows)

    total = len(leads)
    converted = [l for l in leads if l.converted]
    overall_rate = (len(converted) / total) if total else 0.0

    by_stage: dict[str, dict[str, object]] = {}
    stages = sorted({l.stage for l in leads}, key=lambda s: s.lower())
    for stage in stages:
        stage_leads = [l for l in leads if l.stage == stage]
        stage_total = len(stage_leads)
        stage_converted = len([l for l in stage_leads if l.converted])
        rate = (stage_converted / stage_total) if stage_total else 0.0
        by_stage[stage] = {
            "total": stage_total,
            "converted": stage_converted,
            "conversion_rate": round(rate, 4),
        }

    result = {
        "total_leads": total,
        "converted_leads": len(converted),
        "conversion_rate": round(overall_rate, 4),
        "by_stage": by_stage,
    }

    rows: list[dict[str, object]] = []
    json_path = _maybe_write_json(
        command="lead_conversion_rate",
        payload=result,
        as_of=as_of,
        save_json=save_json,
        output_dir=output_dir,
    )

    logger.info(
        "workflow_end",
        command="lead_conversion_rate",
        record_count=len(leads),
        json_path=json_path,
    )
    return WorkflowResult(
        command="lead_conversion_rate",
        as_of=as_of.isoformat(),
        record_count=len(leads),
        result=result,
        rows=rows,
        json_path=json_path,
    )


def _is_closed(lead: Lead) -> bool:
    stage_lower = lead.stage.strip().lower()
    return lead.converted or stage_lower.startswith("closed")


def _filter_follow_up_leads(open_leads: list[Lead], *, as_of: date, min_days: int) -> list[Lead]:
    stale: list[Lead] = []
    for lead in open_leads:
        if lead.last_contacted_date is None:
            stale.append(lead)
            continue
        days = (as_of - lead.last_contacted_date).days
        if days >= min_days:
            stale.append(lead)
    return sorted(stale, key=lambda l: (l.last_contacted_date or date.min, l.lead_name.lower()))


def _lead_follow_up_row(lead: Lead, *, as_of: date) -> dict[str, object]:
    days_since = (
        (as_of - lead.last_contacted_date).days if lead.last_contacted_date else None
    )
    return {
        "Lead Name": lead.lead_name,
        "Contact Status": lead.contact_status,
        "Last Contacted Date": lead.last_contacted_date.isoformat()
        if lead.last_contacted_date
        else "",
        "Days Since Contact": days_since if days_since is not None else "",
        "Deal Value": lead.deal_value,
        "Stage": lead.stage,
    }


def _group_pipeline_by_stage(open_leads: list[Lead]) -> dict[str, dict[str, object]]:
    stages = sorted({l.stage for l in open_leads}, key=lambda s: s.lower())
    by_stage: dict[str, dict[str, object]] = {}
    for stage in stages:
        items = [l for l in open_leads if l.stage == stage]
        total_value = sum(l.deal_value for l in items)
        avg_value = (total_value / len(items)) if items else 0.0
        by_stage[stage] = {
            "count": len(items),
            "total_value": round(total_value, 2),
            "avg_value": round(avg_value, 2),
        }
    return by_stage


def _maybe_write_csv(
    *,
    command: str,
    rows: list[dict[str, object]],
    save_csv: bool,
    as_of: date,
    output_dir: str | Path,
) -> Optional[str]:
    if not save_csv:
        return None
    out_dir = Path(output_dir)
    file_path = out_dir / f"{command}_{as_of.isoformat()}.csv"
    fieldnames = list(rows[0].keys()) if rows else ["Lead Name"]
    write_csv(file_path, rows, fieldnames=fieldnames)
    return str(file_path)


def _maybe_write_json(
    *,
    command: str,
    payload: dict[str, Any],
    as_of: date,
    save_json: bool,
    output_dir: str | Path,
) -> Optional[str]:
    if not save_json:
        return None
    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    file_path = out_dir / f"{command}_{as_of.isoformat()}.json"
    with file_path.open("w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, sort_keys=True)
        f.write("\n")
    return str(file_path)
