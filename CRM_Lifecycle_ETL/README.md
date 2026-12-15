# CRM Lifecycle ETL

Furnishka technical assignment. A Python and Pandas pipeline cleans CRM data, calculates lead scores, routes leads and stores results in SQLite. The reference date is 2026-11-16.

## Run
Install Python 3.10 or newer. Open a terminal in this folder.

```bash
python -m venv .venv
```
Windows: `.venv\Scripts\activate` (Command Prompt). Linux/macOS: `source .venv/bin/activate`.

```bash
pip install -r requirements.txt
python pipeline.py
python run_analytics.py
python -m unittest discover -s tests -v
```

No database server or credentials are required. SQLite is included with Python. Re-running the pipeline rebuilds the snapshot instead of appending duplicate rows.

## Files
- `data/raw/`: five original CSV extracts.
- `pipeline.py`: cleaning, deduplication, scoring, routing and loading.
- `docs/lifecycle_design.md`: routing rules and scoring.
- `docs/decisions.md`: assumptions and production plan.
- `sql/analytics.sql`: five SQL answers; `sql/results.txt`: actual query results.
- `outputs/`: SQLite database, nine team queues, reject audit, log and analytics CSVs.
- `tests/`: automated cleaning and routing tests.

Keep the repository private. Add the designated reviewer as collaborator and submit the private repository link according to the assignment instructions. Review the assumptions and be ready to explain them.
