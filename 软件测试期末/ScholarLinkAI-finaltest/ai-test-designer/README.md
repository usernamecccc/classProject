# AI Test Designer (Qwen-driven Multi-requirement)

This tool runs a Qwen-driven dynamic test design loop for multiple requirements:

1. Split requirement sources into requirement chunks
2. Parse requirement text with LLM (with structured_fields normalization)
3. Generate ECP/BVA/DecisionTable test cases with LLM
4. Generate executable oracles with LLM
5. Execute API validation
6. Export requirement artifacts and batch summary

## Requirements

- Python 3.10+
- `QWEN_API_KEY` from `.env` (recommended) or system environment variable
- Backend API running at `--base-url` (default `http://localhost:3001`)
- For UI automation: Chrome browser runtime (Selenium + webdriver-manager)

## Quick Start

```bash
cd ai-test-designer
pip install -r requirements.txt
# create .env in ai-test-designer with:
# QWEN_API_KEY=your_key_here
python src/main.py --req data/sample_requirements/r_reco_search.md --base-url http://localhost:3001 --llm-base-url https://dashscope.aliyuncs.com/compatible-mode/v1 --llm-model qwen-plus --output-dir data/outputs
```

If you do not want `.env`, you can still set a system/user environment variable once.

## Input modes

Single file (alias):

```bash
python src/main.py --req-file data/sample_requirements/r_reco_search.md --base-url http://localhost:3001
```

Single file with multiple `R-XXX` entries:

```bash
python src/main.py --req-file data/sample_requirements/multi_requirements.md --base-url http://localhost:3001
```

Directory batch mode (`*.md` + `*.txt`):

```bash
python src/main.py --req-dir data/sample_requirements --base-url http://localhost:3001
```

Manual direct input:

```bash
python src/main.py --req-text "R-PAPER-LIST: 分页返回论文列表..." --base-url http://localhost:3001
```

CSV input:

```bash
python src/main.py --req-csv data/sample_requirements/requirements.csv --base-url http://localhost:3001
```

Batch mode is requirement-isolated: one requirement failure is recorded and the tool continues with remaining requirements.

## Web input page (FR1.0)

Run a lightweight web page + API:

```bash
cd ai-test-designer
python api/server.py
```

Open [http://localhost:8765](http://localhost:8765), then choose one input mode:

- CSV upload
- text file upload (`.md/.txt`)
- manual requirement text input

The server converts all sources into a unified input package (`batch_id/source_type/items[]`) and feeds the existing pipeline.

## Fail-fast behavior

The pipeline immediately aborts when any LLM output violates schema for:

- requirement structure
- test case structure
- oracle structure

No fallback path is used.

## Output Files

- `data/outputs/requirements/<REQ_ID>/test_cases.json`
- `data/outputs/requirements/<REQ_ID>/test_results.csv`
- `data/outputs/requirements/<REQ_ID>/summary.json`
- `data/outputs/batch_summary.json`

## UI automation with Selenium

This project includes a minimal Selenium smoke test for FR3 page:

- Test file: `tests/ui/test_fr3_page.py`
- Default URL: `http://127.0.0.1:8765/fr3.html`

1) Start the web server:

```bash
cd ai-test-designer
python api/server.py
```

2) Run Selenium tests and export JUnit XML:

```bash
cd ai-test-designer
RUN_UI_TESTS=1 python -m pytest -q tests/ui --junitxml=reports/ui-junit.xml
```

Notes:

- UI tests are skipped by default unless `RUN_UI_TESTS=1` is set.
- You can override page URL with `UI_BASE_URL`, e.g. `UI_BASE_URL=http://127.0.0.1:8765`.

