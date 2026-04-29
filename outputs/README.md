# outputs/

Auto-generated CVs land here. **This directory is gitignored** — files are never committed.

## Structure

Each run creates a subdirectory named after the job offer file:

```
outputs/
├── acme_mlops_engineer/
│   ├── cv.md       ← Tailored CV in Markdown
│   ├── cv.pdf      ← PDF version (if --pdf was used)
│   ├── plan.md     ← Job analysis + strategy report
│   └── plan.pdf    ← PDF version of the plan
└── .gitkeep        ← Keeps the folder tracked in git
```

## Regenerating

```bash
# Regenerate CV from existing offer
python main_intelligent.py job_offers/acme_mlops_engineer.txt

# Convert existing Markdown files to PDF without regenerating
python main_intelligent.py job_offers/acme_mlops_engineer.txt --pdf-only
```
