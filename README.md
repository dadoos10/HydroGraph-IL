# HydroRAG-IL

Research-grade **Talk-to-DB** agent for official Israeli water and environment datasets.

This repository is the first building block of a larger research benchmark comparing LLM, RAG, and agentic architectures over Israeli hydro-environmental data.

## Project purpose

HydroRAG-IL aims to let researchers and practitioners ask natural-language questions about official Israeli water datasets and receive grounded, reproducible answers backed by SQL over cleaned tabular data.

## Current MVP scope (v0.1)

This version implements only the **Talk-to-DB foundation**:

`CSV/API -> cleaned table -> DuckDB -> natural language to SQL -> SQL validation -> execution -> answer -> evaluation logging`

**Implemented now:**
- Project scaffolding
- Kinneret (Sea of Galilee) ingestion: daily raw CSV -> monthly cleaned Parquet + metadata
- Dead Sea ingestion: raw CSV -> monthly cleaned Parquet + metadata

**Planned next (not yet implemented):**
- DuckDB loading and schema
- Rule-based and LLM text-to-SQL agents
- SQL validation and execution pipeline
- Evaluation benchmark runner
- CLI `hydrorag ask "..."`

**Explicitly out of scope for v0.1:**
- RAG retrieval
- Knowledge graph
- Agent memory
- Streamlit UI
- Satellite / computer-vision extensions

## Datasets

| File | Description | Status |
|------|-------------|--------|
| `data/raw/kineret.csv` | Kinneret water level (daily raw measurements) | Ingestion implemented |
| `data/raw/salt_sea.csv` | Dead Sea water level | Ingestion implemented |
| `data/raw/new_isr_rain_stat_web.csv` | Rain by station | Future phase |

Kinneret and Dead Sea ingestion aggregate readings to **monthly rows using the last reading per calendar month**.

## Architecture

```mermaid
flowchart LR
  rawCSV["data/raw/*.csv"]
  loader["ingestion loaders"]
  cleaned["monthly table"]
  parquet["data/processed/*.parquet"]
  meta["data/metadata/*.json"]
  rawCSV --> loader --> cleaned --> parquet
  cleaned --> meta
```

Future end-to-end pipeline:

```mermaid
flowchart LR
  ingest[Ingestion] --> duck[DuckDB]
  duck --> nl2sql[Text-to-SQL]
  nl2sql --> validate[SQL Validator]
  validate --> exec[Execute]
  exec --> answer[Answer]
  answer --> eval[Eval Logging]
```

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
pip install -e ".[dev]"
```

Copy environment template:

```bash
copy .env.example .env
```

## Run ingestion

Process Kinneret data from the project root:

```bash
python -m ingestion.load_kinneret
```

Process Dead Sea data from the project root:

```bash
python -m ingestion.load_salt_sea
```

Or via CLI:

```bash
hydrorag ingest-kinneret
hydrorag ingest-salt-sea
```

Outputs:
- `data/processed/kinneret.parquet`
- `data/metadata/kinneret.json`
- `data/processed/salt_sea.parquet`
- `data/metadata/salt_sea.json`

## Run tests

```bash
pytest
```

Skip integration test (requires full raw file):

```bash
pytest -m "not integration"
```

## Ask a question from the CLI

Not yet implemented. Placeholder:

```bash
hydrorag ask "What was the Kinneret level in June 2026?"
```

## Research direction

HydroRAG-IL is designed to support comparative research across:

1. **Baseline Talk-to-DB** — schema-aware SQL generation without retrieval
2. **RAG-augmented agents** — document and metadata retrieval before SQL
3. **Agentic workflows** — multi-step reasoning, validation, and repair loops
4. **Expanded datasets** — rain stations, additional hydrological series
5. **Multimodal extensions** — satellite and computer-vision signals (future)

Each architecture can be evaluated on the same benchmark questions with shared metrics and logging.

## Project layout

```
src/
  ingestion/       # CSV loading and cleaning
  db/              # DuckDB client (planned)
  agents/          # Text-to-SQL and validation (planned)
  evaluation/      # Benchmark runner (planned)
  utils/           # Logging and helpers
tests/             # Unit and integration tests
data/
  raw/             # Source CSV files
  processed/       # Cleaned Parquet output (gitignored)
  metadata/        # Ingestion provenance JSON
notebooks/         # Exploratory analysis
```
