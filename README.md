# LLMs for Data Engineering

This repository contains a reproducibility and extension project for an LLM-based data engineering task. The project studies whether candidate-aware prompting can improve the `NameGuess` task: predicting meaningful column names from tabular data.

The original seminar template was extended into a reproducible experiment pipeline with an additional candidate-generation stage. Generated datasets, API responses, cache files, and the source paper PDF are intentionally not included in this public version.

## What The Project Does

- Downloads and preprocesses benchmark data for the `NameGuess` task.
- Builds baseline LLM requests with and without table context.
- Adds a candidate-aware prompting approach that first proposes likely column-name candidates, then uses them in the final prediction prompt.
- Executes requests through a configurable API proxy.
- Evaluates predictions with exact match and token-level metrics.
- Produces analysis plots and summary tables for baseline vs. candidate-aware prompting.

## Pipeline

```text
download.py
  -> preprocess.py
  -> prepare_requests.py
  -> execute_requests.py
  -> evaluate.py
  -> analyze_candidates.py / plot.py
```

Candidate-aware extension:

```text
preprocess.py
  -> prepare_request_pattern.py
  -> execute_requests.py
  -> prepare_requests.py --pattern_exp ...
  -> execute_requests.py
  -> evaluate.py
```

## Key Files

- `steps/preprocess.py`: creates evaluation instances from raw benchmark data.
- `steps/prepare_requests.py`: builds baseline and candidate-aware LLM request payloads.
- `steps/prepare_request_pattern.py`: generates candidate-name proposal prompts.
- `steps/execute_requests.py`: executes prepared requests through an API proxy.
- `steps/evaluate.py`: evaluates LLM predictions.
- `steps/analyze_candidates.py`: compares candidate-aware runs against baselines.
- `steps/plot.py`: creates aggregate plots and result tables.
- `reproduce.sh`: runs the full experiment sequence.

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
export PYTHONPATH="${PYTHONPATH}:./"
```

The request execution script expects API proxy configuration through environment variables:

```bash
export AIDM_PROXY_USER="your_proxy_user"
export AIDM_PROXY_URL="https://your-proxy.example.com"
```

If you only want to inspect request generation and evaluation code, no credentials are needed. Running the full `reproduce.sh` requires access to a compatible API proxy and benchmark data source.

## Run

```bash
bash reproduce.sh
```

The script runs:

1. Baseline with context.
2. Baseline without context.
3. Candidate-aware prompting with context.
4. Candidate-aware prompting without context.
5. Candidate analysis and aggregate plotting.

## Privacy And Reproducibility Notes

- The public repository excludes generated `data/`, API cache files, local virtual environments, IDE metadata, and paper PDFs.
- The commit history was sanitized before publication to remove private proxy identifiers and generated artifacts.
- `steps/execute_requests.py` reads proxy credentials from environment variables rather than hardcoding them.
- The code is intended to demonstrate the experiment design, request construction, evaluation logic, and candidate-aware prompting extension.
