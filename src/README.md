# src/

Core library for the Intelligent CV Builder.

## Modules

### `pdf_to_markdown.py`

CLI utility to extract text from PDF files and save as Markdown. Useful for processing PDF job offers.

```bash
# Convert a single PDF
python src/pdf_to_markdown.py job_offers/offer.pdf

# Convert all PDFs in a directory
python src/pdf_to_markdown.py job_offers/
```

---

### `intelligent_cv_builder.py`

Contains:
- `CVStrategy` — dataclass holding the deduced CV strategy
- `IntelligentCVBuilder` — main class

**Public methods:**

| Method | Description |
|---|---|
| `build_intelligent_cv(job_offer_text, output_dir, verbose)` | Full pipeline → saves `cv.md` + `plan.md` |
| `get_compatibility_score(job_offer_text, verbose)` | Returns fit score dict without generating a CV |
| `markdown_to_pdf(markdown_path, pdf_path, verbose)` | Converts Markdown to PDF via WeasyPrint |

**Private helpers:**

| Method | Description |
|---|---|
| `_chat(system, user)` | Single LLM call, returns stripped response text |
| `_parse_json(text)` | Strips markdown fences and parses JSON |
| `_analyze_job_offer(text)` | Step 1: extracts offer structure |
| `_deduce_strategy(analysis)` | Step 2: chooses tone, emphasis, format |
| `_generate_cv(analysis, strategy)` | Step 3: produces Markdown |

## Usage as a library

```python
from src import IntelligentCVBuilder
from pathlib import Path

builder = IntelligentCVBuilder(
    profile_path="data/profile.json",
    azure_endpoint="https://...",
    api_key="...",
)

result = builder.build_intelligent_cv(
    job_offer_text=open("job_offers/offer.txt").read(),
    output_dir=Path("outputs/my_offer"),
    verbose=True,
)
print(result["output_path"])
```
