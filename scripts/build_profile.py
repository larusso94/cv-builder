#!/usr/bin/env python3
"""
build_profile.py — Construye data/profile.json a partir de profile_content/

Lee todos los archivos de profile_content/ y usa GPT para consolidarlos
en el schema estructurado que espera IntelligentCVBuilder.

Uso:
    python scripts/build_profile.py
    python scripts/build_profile.py --output data/profile.json --verbose
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Profile JSON schema (used as the generation target in the prompt)
# ---------------------------------------------------------------------------

PROFILE_SCHEMA = {
    "personal_info": {
        "name": "string",
        "email": "string",
        "phone": "string",
        "location": "string",
        "linkedin": "string (URL)",
        "github": "string (URL or empty)",
        "kaggle": "string (URL or empty)",
        "website": "string (URL or empty)",
    },
    "professional_summary": {
        "default": "2-3 sentence default summary",
        "variations": {
            "technical": "Technically focused summary",
            "management": "Leadership/management focused summary",
            "consulting": "Consulting/client-facing summary",
        },
    },
    "psychological_profile": {
        "work_style": {
            "cognitive_approach": "string",
            "decision_making": "string",
            "learning_style": "string",
            "execution_preference": "string",
        },
        "core_motivators": {
            "primary": ["motivation 1"],
            "secondary": ["motivation 2"],
            "demotivators": ["demotivator 1"],
        },
        "strengths": {
            "technical": ["strength 1"],
            "professional": ["strength 2"],
            "personal": ["strength 3"],
        },
        "growth_areas": {
            "operational": ["area 1"],
            "interpersonal": ["area 2"],
            "strategic": ["area 3"],
        },
    },
    "experience": [
        {
            "company": "Company name",
            "title": "Job title",
            "start_date": "YYYY-MM",
            "end_date": "YYYY-MM or present",
            "location": "City, Country",
            "work_mode": "hybrid/remote/onsite",
            "description": "2-3 sentence summary",
            "achievements": ["Quantified achievement 1"],
            "keywords": ["tech1", "framework2"],
        }
    ],
    "education": [
        {
            "institution": "University name",
            "degree": "Degree title",
            "field": "Field of study",
            "start_year": 2018,
            "end_year": 2022,
            "location": "City, Country",
        }
    ],
    "certifications": [
        {
            "name": "Certification name",
            "issuer": "Issuing body",
            "date": "YYYY-MM",
            "expiry": "YYYY-MM or null",
            "credential_id": "ID or empty",
            "url": "URL or empty",
        }
    ],
    "skills": {
        "languages": ["Python", "SQL"],
        "frameworks": ["PyTorch", "LangChain"],
        "tools": ["Docker", "Kubernetes", "MLflow"],
        "platforms": ["Azure", "GCP", "AWS"],
        "soft_skills": ["Leadership", "Communication"],
    },
    "projects": [
        {
            "name": "Project name",
            "description": "What it does and why it matters",
            "tech_stack": ["tech1"],
            "outcome": "Impact or result",
            "url": "URL or empty",
        }
    ],
}


# ---------------------------------------------------------------------------
# Source file loading
# ---------------------------------------------------------------------------

def load_profile_content(content_dir: Path) -> dict[str, str]:
    """Read all text files in profile_content/ and return {filename: content}."""
    sources: dict[str, str] = {}
    for path in sorted(content_dir.iterdir()):
        if path.suffix in (".txt", ".md") and path.name != "README.md":
            logger.info("Loading: %s", path.name)
            sources[path.name] = path.read_text(encoding="utf-8")
    return sources


# ---------------------------------------------------------------------------
# GPT call
# ---------------------------------------------------------------------------

def build_profile_with_gpt(
    sources: dict[str, str],
    client: AzureOpenAI,
    deployment_name: str,
) -> dict:
    """Call GPT with all source files and return the parsed profile dict."""

    combined = "\n\n".join(
        f"=== {name} ===\n{content}" for name, content in sources.items()
    )

    system = """You are an expert technical recruiter and profile architect.
Your task is to consolidate raw professional profile data into a structured JSON.
Be precise, avoid hallucination — only use information explicitly present in the sources.
Write in the same language the source material uses (prefer English for the JSON values).
"""

    user = f"""Consolidate the following raw profile content into a structured JSON that matches the schema exactly.

RAW PROFILE CONTENT:
{combined}

TARGET SCHEMA (follow this structure exactly):
{json.dumps(PROFILE_SCHEMA, indent=2, ensure_ascii=False)}

RULES:
1. Only use information explicitly present in the sources.
2. Do not invent achievements, skills, or dates not mentioned.
3. For psychological_profile, infer from the tone and content of the sources.
4. For experience, extract all positions mentioned across all source files.
5. Keep descriptions concise but information-dense.
6. Return ONLY valid JSON, no markdown fences, no commentary.

JSON:"""

    response = client.chat.completions.create(
        model=deployment_name,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )

    raw = response.choices[0].message.content.strip()
    # Strip fences if present
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.MULTILINE)
    raw = re.sub(r"\s*```$", "", raw.strip(), flags=re.MULTILINE)
    return json.loads(raw.strip())


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(
        description="Build data/profile.json from profile_content/ using GPT"
    )
    parser.add_argument(
        "--content-dir",
        default="profile_content",
        help="Directory with raw profile text files (default: profile_content/)",
    )
    parser.add_argument(
        "--output",
        default="data/profile.json",
        help="Output path for the generated profile (default: data/profile.json)",
    )
    parser.add_argument(
        "--model",
        choices=["nano", "mini"],
        default="mini",
        help="GPT deployment to use (default: mini)",
    )
    parser.add_argument("--verbose", "-v", action="store_true")
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(message)s",
    )

    # Validate env
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    api_version = os.getenv("AZURE_OPENAI_API_VERSION", "2024-08-01-preview")
    if not endpoint or not api_key:
        logger.error("❌ Set AZURE_OPENAI_ENDPOINT and AZURE_OPENAI_API_KEY in .env")
        sys.exit(1)

    content_dir = Path(args.content_dir)
    if not content_dir.exists():
        logger.error("❌ Content directory not found: %s", content_dir)
        sys.exit(1)

    output_path = Path(args.output)
    deployment = f"gpt-5-{args.model}-deployment"

    logger.info("📂 Loading profile content from %s ...", content_dir)
    sources = load_profile_content(content_dir)
    if not sources:
        logger.error("❌ No .txt/.md files found in %s", content_dir)
        sys.exit(1)
    logger.info("   %d files loaded", len(sources))

    logger.info("🤖 Calling %s to consolidate profile ...", deployment)
    client = AzureOpenAI(
        azure_endpoint=endpoint,
        api_key=api_key,
        api_version=api_version,
    )

    try:
        profile = build_profile_with_gpt(sources, client, deployment)
    except Exception as e:
        logger.error("❌ GPT call failed: %s", e)
        sys.exit(1)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(profile, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    logger.info("✓ Profile written to %s  (%d bytes)", output_path, output_path.stat().st_size)


if __name__ == "__main__":
    main()
