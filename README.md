# Intelligent CV Builder

A GPT-powered CLI tool that analyzes job offers and generates tailored, context-aware CVs in Markdown (and optionally PDF).

## How it works

```
Job offer (text)
      │
      ▼
┌─────────────────────┐
│  Job Analysis       │  → Extracts skills, culture signals, keywords
└─────────────────────┘
      │
      ▼
┌─────────────────────┐
│  Strategy Deduction │  → Chooses role emphasis, tone, format
└─────────────────────┘
      │
      ▼
┌─────────────────────┐
│  CV Generation      │  → Produces Markdown from your profile
└─────────────────────┘
      │
      ▼
  outputs/<offer-name>/cv.md  +  plan.md
```

All three steps call Azure OpenAI. Profile data is never invented — the model is instructed to use only what exists in `data/profile.json`.

## Project structure

```
.
├── main_intelligent.py          # CLI entry point
├── requirements.txt
├── pyproject.toml               # Build + pytest config
├── .env.example                 # Copy to .env and fill credentials
│
├── src/
│   ├── __init__.py
│   ├── intelligent_cv_builder.py   # Core: IntelligentCVBuilder class
│   └── pdf_to_markdown.py          # Utility: PDF → Markdown
│
├── scripts/
│   ├── build_profile.py         # Consolidate profile_content/ → profile.json via GPT
│   └── smoke_test_models.py     # Smoke test for Azure deployments
│
├── tests/
│   ├── conftest.py
│   └── test_builder.py          # pytest suite (17 tests, no API calls)
│
├── data/
│   ├── profile.json             # Your profile (gitignored)
│   └── profile.example.json    # Template
│
├── job_offers/                  # Input: one .txt file per offer
└── outputs/                    # Generated CVs (gitignored)
```

## Setup

```bash
# 1. Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate        # Linux/Mac
# .venv\Scripts\activate         # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure credentials
cp .env.example .env
# Edit .env and fill AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY

# 4. Fill your profile
cp data/profile.example.json data/profile.json
# Edit data/profile.json with your actual experience
```

## Usage

```bash
# Check compatibility with a job offer
python main_intelligent.py job_offers/offer.txt --check-compatibility --verbose

# Generate CV (Markdown)
python main_intelligent.py job_offers/offer.txt --verbose

# Generate CV + PDF
python main_intelligent.py job_offers/offer.txt --pdf

# Convert existing Markdown to PDF only
python main_intelligent.py job_offers/offer.txt --pdf-only

# Use the faster nano model
python main_intelligent.py job_offers/offer.txt --model nano

# Interactive mode (paste offer text directly)
python main_intelligent.py --interactive
```

Output files land in `outputs/<offer-filename>/`:
- `cv.md` — the tailored CV in Markdown
- `plan.md` — the job analysis + strategy deduced by the model

## Models

The `--model` flag selects which Azure OpenAI deployment to use. The actual deployment names are read from `.env`:

| Flag            | Env variable                        | Suggested deployment |
|-----------------|-------------------------------------|----------------------|
| `--model mini`  | `AZURE_OPENAI_DEPLOYMENT_DEFAULT`   | `gpt-4o` (default)  |
| `--model nano`  | `AZURE_OPENAI_DEPLOYMENT_FAST`      | `gpt-4o-mini`        |

Set both variables in your `.env` to match your Azure OpenAI resource's deployment names.

## Environment variables

| Variable                           | Description                                     |
|------------------------------------|-------------------------------------------------|
| `AZURE_OPENAI_ENDPOINT`            | Azure OpenAI resource endpoint URL              |
| `AZURE_OPENAI_API_KEY`             | API key                                         |
| `AZURE_OPENAI_API_VERSION`         | API version (default: `2024-08-01-preview`)     |
| `AZURE_OPENAI_DEPLOYMENT_DEFAULT`  | Deployment for `--model mini` (default quality) |
| `AZURE_OPENAI_DEPLOYMENT_FAST`     | Deployment for `--model nano` (faster/cheaper)  |

## Scripts

### Build profile from raw content

If you have raw profile data in `profile_content/` (LinkedIn export, education text, etc.), you can consolidate it automatically:

```bash
python scripts/build_profile.py --verbose
```

This calls GPT to read all `.txt` / `.md` files in `profile_content/` and writes a structured `data/profile.json`.

```
Options:
  --content-dir DIR   Source directory (default: profile_content/)
  --output FILE       Output path     (default: data/profile.json)
  --model mini|nano   GPT deployment  (default: mini)
  --verbose           Show progress
```

### Smoke-test Azure deployments

```bash
python scripts/smoke_test_models.py
```

## Testing

```bash
pip install pytest
pytest tests/ -v
```

All 17 tests run without any Azure credentials — `_chat()` is mocked.

## Key design decisions

- **No hallucination guard**: the system prompt explicitly forbids adding skills or experiences not present in `profile.json`.
- **Language detection**: the model detects the exact language of the offer and generates the CV in the same language.
- **Bold highlighting**: keywords matching the job offer are bolded in the generated CV to pass ATS scanners.
- **Separation of concerns**: strategy deduction is a separate LLM call from CV generation, so each prompt is focused and auditable.
