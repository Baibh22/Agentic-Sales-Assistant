# Agentic Sales Assistant (Python, Backend-First)

Deterministic, production-style **internal sales workflow automation** implemented in Python.  
This is **not a chatbot**. It is a rule-based automation assistant that executes repeatable workflows against a leads dataset and produces reproducible JSON/CSV outputs plus audit-friendly logs.

## What This Project Demonstrates

- **Automation workflows**: each command runs a multi-step pipeline (load → validate → process → output → log).
- **Data processing discipline**: strict schema validation and typed parsing for reliable downstream logic.
- **Modular architecture**: clear separation of concerns across small, readable modules.
- **Reproducible outputs**: stable sorting and an `--as-of` date ensure deterministic results.
- **Production hygiene**: structured JSON logs, basic error handling, optional output artifacts.

## Commands (Workflows)

All commands operate on the same dataset schema and produce structured JSON to stdout.

| Command | Purpose | Typical Output |
|---|---|---|
| `daily_summary` | Daily snapshot of open pipeline + follow-up needs | Summary metrics + stage breakdown + top open deals |
| `follow_up_leads` | Identify open leads not contacted recently | List of leads requiring follow-up (optionally saved as CSV/JSON) |
| `weekly_pipeline_report` | Weekly pipeline health report | Stage breakdown + contacted last 7 days + stale leads count |
| `lead_conversion_rate` | Conversion rate analytics | Overall conversion rate + conversion rate by stage |

## Data Source

Primary dataset: **CSV** at `leads.csv`.

### Required Columns

The system validates these columns exactly:

- `Lead Name`
- `Contact Status`
- `Last Contacted Date` (ISO format `YYYY-MM-DD` or empty)
- `Deal Value` (number, must be `>= 0`)
- `Stage`
- `Converted (Yes/No)` (`Yes/No` or `true/false`)

Sample dataset: [leads.csv](file:///d:/Agentic%20Sales/leads.csv)

## Project Structure

Backend-focused modules with clean separation of concerns:

- [main.py](file:///d:/Agentic%20Sales/main.py): CLI entrypoint, command routing, argument parsing, error handling.
- [workflows.py](file:///d:/Agentic%20Sales/workflows.py): deterministic multi-step workflows per command.
- [processor.py](file:///d:/Agentic%20Sales/processor.py): strict validation + typed parsing into `Lead` objects.
- [data_loader.py](file:///d:/Agentic%20Sales/data_loader.py): CSV read/write only (I/O concerns).
- [logger.py](file:///d:/Agentic%20Sales/logger.py): JSONL logging (audit-friendly, structured fields).

Runtime artifacts:
- `logs/agentic_sales.log`: JSON-lines execution logs
- `outputs/`: optional generated CSV/JSON outputs

## How It Works (Architecture)

Each workflow follows the same internal automation pattern:

1. **Load dataset** from CSV (`data_loader.load_leads_csv`)
2. **Validate & parse** into typed models (`processor.validate_and_parse_leads`)
3. **Run deterministic rules** (filters, groupings, metrics) in `workflows.py`
4. **Format structured output** as JSON (printed to stdout)
5. **Log execution** start/end + key metrics in `logs/agentic_sales.log`
6. **Optionally persist artifacts** (CSV/JSON under `outputs/`)

This mirrors real internal tooling where you want predictable, auditable automation that can be scheduled (daily/weekly) and integrated into reporting.

## Running The Project

### Prerequisites

- Python 3.10+ recommended.  
  On Windows, use the Python Launcher:
  - `py --version`

No third-party dependencies.

### Run (Interactive CLI)

```powershell
cd "D:\Agentic Sales"
py .\main.py
```

Then type one of:
- `daily_summary`
- `follow_up_leads`
- `weekly_pipeline_report`
- `lead_conversion_rate`

### Run (Non-Interactive / Automation-Friendly)

Use `--as-of` for reproducible outputs (recommended for evaluation):

```powershell
py .\main.py daily_summary --data .\leads.csv --as-of 2026-02-11
```

Follow-ups with output artifacts:

```powershell
py .\main.py follow_up_leads --data .\leads.csv --as-of 2026-02-11 --min-days 7 --save-csv --save-json
```

Weekly report:

```powershell
py .\main.py weekly_pipeline_report --data .\leads.csv --as-of 2026-02-11
```

Conversion rate:

```powershell
py .\main.py lead_conversion_rate --data .\leads.csv --as-of 2026-02-11
```

## Outputs

### Standard Output (JSON)

Every command prints structured JSON to stdout. This is easy to:
- pipe into files
- parse in scripts
- send to other internal systems

### Optional Files

Some workflows can write outputs:

- `--save-csv`: saves row outputs (when applicable) under `outputs/`
- `--save-json`: saves JSON payload under `outputs/`

Example artifacts:
- `outputs/follow_up_leads_2026-02-11.csv`
- `outputs/follow_up_leads_2026-02-11.json`

### Logs (Audit Trail)

Every run writes structured logs to:

- `logs/agentic_sales.log`

Logs are JSON lines with fields like `command`, `record_count`, and output paths, which is typical for production automation.

## Determinism / Reproducibility Notes

This project is designed to be deterministic:
- Stable sorting is applied to leads and workflow outputs.
- `--as-of` allows “time travel” for repeatable reporting snapshots.
- Output formatting uses stable JSON ordering and consistent fields.

## Extending The System

### Add a New Workflow Command

1. Add a function in [workflows.py](file:///d:/Agentic%20Sales/workflows.py) that follows the pattern:
   - load → validate → compute → output → log → optional persist
2. Register the command in [main.py](file:///d:/Agentic%20Sales/main.py) (`SUPPORTED_COMMANDS` + routing).

### Add New Dataset Fields

1. Update `REQUIRED_COLUMNS` and parsing in [processor.py](file:///d:/Agentic%20Sales/processor.py).
2. Update workflows that use the new fields in [workflows.py](file:///d:/Agentic%20Sales/workflows.py).

### Switch CSV to SQLite (Minimal Change Strategy)

Recommended approach:
- Add a `load_leads_sqlite()` function in [data_loader.py](file:///d:/Agentic%20Sales/data_loader.py) that returns the same row dict shape.
- Keep [processor.py](file:///d:/Agentic%20Sales/processor.py) and all workflows unchanged.

This preserves the validation layer as a contract, which is a common internal automation design pattern.

## Optional Minimal API Wrapper (No Frontend)

If needed for integration, you can wrap workflows with a small HTTP API (FastAPI/Flask) while keeping the core deterministic engine unchanged:
- POST `/run/{command}`
- Body: `{ "data": "leads.csv", "as_of": "YYYY-MM-DD", ... }`
- Response: the same JSON currently printed by the CLI

No frontend is required for the project’s goals.

