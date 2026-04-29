# job_offers/

Drop job offer files here — one `.txt` file per position.

## Convention

Name files descriptively so the output directory gets a clear name:

```
job_offers/
├── acme_mlops_engineer.txt
├── stripe_platform_lead.txt
└── deepmind_research_engineer.txt
```

Output will be saved to `outputs/<filename>/cv.md`.

## Format

Plain text is fine. Paste the full offer — the model handles any structure (bullet points, paragraphs, mixed languages).

```bash
# Run the builder
python main_intelligent.py job_offers/acme_mlops_engineer.txt --verbose
```

PDF files (e.g. downloaded offers) are gitignored. Convert them first:

```bash
python src/pdf_to_markdown.py job_offers/offer.pdf
# Produces job_offers/offer.md
```
## What's tracked in git

Personal job applications are gitignored by default — only `example_*.txt` files
are committed. `example_mlops_engineer.txt` is included as a working demo.

```
.gitignore rules:
  job_offers/*.txt     ← ignored (your real offers)
  job_offers/*.pdf     ← ignored
  !job_offers/example_*.txt  ← tracked (demo files only)
```