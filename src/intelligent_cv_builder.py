"""
Intelligent CV Builder — Azure OpenAI
======================================
Analiza ofertas laborales y construye CVs adaptativos en tres pasos:
  1. Análisis de la oferta (GPT)
  2. Deducción de estrategia (GPT)
  3. Generación del CV personalizado (GPT)
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from openai import AzureOpenAI

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# PDF styling constants
# ---------------------------------------------------------------------------

_CV_PDF_CSS = """
@page { size: A4; margin: 1.5cm 2cm; }

body {
    font-family: 'DejaVu Sans', 'Segoe UI', Arial, sans-serif;
    font-size: 10pt;
    line-height: 1.5;
    color: #2c3e50;
}

.disclaimer {
    font-size: 7.5pt;
    color: #7f8c8d;
    font-style: italic;
    text-align: center;
    margin: 0.8em 0 1.2em 0;
    padding: 0.5em 1em;
    background-color: #f8f9fa;
    border-left: 3px solid #95a5a6;
    border-right: 3px solid #95a5a6;
}

h1 {
    font-size: 22pt;
    font-weight: 700;
    margin: 0 0 0.3em 0;
    color: #1a1a1a;
    border-bottom: 3px solid #3498db;
    padding-bottom: 0.3em;
}
h1 + p { font-size: 9pt; color: #7f8c8d; margin: 0.2em 0 0.5em 0; }

h2 {
    font-size: 14pt;
    font-weight: 700;
    margin-top: 1.2em;
    margin-bottom: 0.5em;
    color: #2c3e50;
    background-color: #ecf0f1;
    padding: 0.3em 0.5em;
    border-left: 4px solid #3498db;
}

h3 {
    font-size: 11pt;
    font-weight: 700;
    margin-top: 0.8em;
    margin-bottom: 0.3em;
    color: #34495e;
}

strong { font-weight: 700; color: #e74c3c; }

code {
    background-color: #f8f9fa;
    padding: 2px 5px;
    border-radius: 3px;
    font-family: 'Courier New', monospace;
    font-size: 9pt;
    color: #c7254e;
    border: 1px solid #ececec;
}

ul, ol { margin: 0.3em 0 0.5em 1.2em; padding-left: 0.5em; }
li { margin-bottom: 0.3em; line-height: 1.4; }

a { color: #3498db; text-decoration: none; font-weight: 500; }
p { margin: 0.4em 0; text-align: justify; }

pre {
    background-color: #f8f9fa;
    padding: 0.5em;
    border-left: 3px solid #3498db;
    border-radius: 3px;
    font-size: 9pt;
}

table { width: 100%; border-collapse: collapse; margin: 0.5em 0; font-size: 9pt; }
th, td { padding: 0.3em 0.5em; border: 1px solid #ddd; text-align: left; }
th { background-color: #ecf0f1; font-weight: 700; }

blockquote {
    border-left: 4px solid #95a5a6;
    padding-left: 1em;
    margin-left: 0;
    font-style: italic;
    color: #7f8c8d;
}
"""

_CV_DISCLAIMER_HTML = (
    '<div class="disclaimer">'
    "<em>This CV has been AI-generated using a custom CV builder programmed by the candidate. "
    "It filters and highlights relevant experience based on specific job requirements. "
    "All information is sourced from verified professional background and achievements.</em>"
    "</div>"
)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class CVStrategy:
    """CV strategy automatically deduced from the job offer analysis."""

    target_role: str            # "technical_lead" | "platform_engineer" | ...
    emphasis_areas: List[str]   # ["platform_engineering", "client_facing"]
    tone: str                   # "technical" | "consulting" | "leadership"
    priority_experiences: List[str]
    priority_skills: List[str]
    summary_variant: str        # "technical" | "management" | "consulting" | "default"
    include_projects: bool
    include_psychological_hints: bool
    format_style: str           # "detailed" | "compact" | "achievements_focused"
    language: str               # "es" | "en" | "ca"
    reasoning: str


# ---------------------------------------------------------------------------
# Builder
# ---------------------------------------------------------------------------

class IntelligentCVBuilder:
    """
    Azure OpenAI-powered CV builder.

    Pipeline:
        job_offer_text
          → _analyze_job_offer()   # extracts structured offer data
          → _deduce_strategy()     # chooses emphasis, tone and format
          → _generate_cv()         # produces the final Markdown
    """

    def __init__(
        self,
        profile_path: str,
        azure_endpoint: str,
        api_key: str,
        deployment_name: str = "gpt-4o",
        api_version: str = "2024-08-01-preview",
    ) -> None:
        self.profile = self._load_profile(profile_path)
        self.client = AzureOpenAI(
            azure_endpoint=azure_endpoint,
            api_key=api_key,
            api_version=api_version,
        )
        self.deployment_name = deployment_name

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def build_intelligent_cv(
        self,
        job_offer_text: str,
        output_dir: Path,
        verbose: bool = False,  # kept for backward compat; configure logging level externally
    ) -> Dict[str, Any]:
        """
        Run the full pipeline and persist results in *output_dir*.

        Returns:
            dict: job_analysis, strategy, cv_markdown, output_path
        """
        self._banner("INTELLIGENT CV BUILDER")

        logger.info("📊 Analysing job offer...")
        job_analysis = self._analyze_job_offer(job_offer_text)
        logger.info(
            "✓ Analysis: role=%s company=%s skills=%d",
            job_analysis.get("role", "N/A"),
            job_analysis.get("company", {}).get("name", "N/A"),
            len(job_analysis.get("required_skills", [])),
        )

        logger.info("🎯 Deducing strategy...")
        strategy = self._deduce_strategy(job_analysis)

        logger.info("📝 Generating CV (%s)...", strategy.language)
        cv_markdown = self._generate_cv(job_analysis, strategy)

        output_dir.mkdir(parents=True, exist_ok=True)
        cv_path = output_dir / "cv.md"
        cv_path.write_text(cv_markdown, encoding="utf-8")

        plan_path = output_dir / "plan.md"
        plan_path.write_text(self._format_plan(job_analysis, strategy), encoding="utf-8")

        logger.info("✓ CV   → %s", cv_path)
        logger.info("✓ Plan → %s", plan_path)

        return {
            "job_analysis": job_analysis,
            "strategy": strategy,
            "cv_markdown": cv_markdown,
            "output_path": cv_path,
        }

    def get_compatibility_score(
        self,
        job_offer_text: str,
        verbose: bool = False,  # kept for backward compat
    ) -> Dict[str, Any]:
        """
        Compute the fit score between the profile and a job offer.

        Returns:
            dict: overall_score, skill_match, experience_match,
                  culture_fit, strengths, gaps, recommendation, reasoning
        """
        system = (
            "You are an expert at assessing candidate-to-job compatibility in tech. "
            "Analyse the match between a candidate profile and a job offer."
        )
        user = f"""Assess the compatibility between:

JOB OFFER:
{job_offer_text}

CANDIDATE PROFILE:
{json.dumps(self.profile, indent=2, ensure_ascii=False)}

Return JSON (no markdown fences):
{{
  "overall_score": 85,
  "skill_match": {{
    "matching_skills": ["python", "kubernetes"],
    "missing_critical": [],
    "missing_nice_to_have": [],
    "score": 80
  }},
  "experience_match": {{
    "relevant_experiences": [],
    "years_match": true,
    "seniority_match": true,
    "score": 85
  }},
  "culture_fit": {{
    "match_indicators": [],
    "potential_concerns": [],
    "score": 80
  }},
  "strengths": [],
  "gaps": [],
  "recommendation": "apply",
  "reasoning": "2-3 sentences"
}}

JSON:"""

        try:
            result = self._parse_json(self._chat(system, user))
        except Exception as e:
            logger.warning("Error analysing compatibility: %s", e)
            result = self._default_compatibility()

        if verbose:
            self._print_compatibility(result)

        return result

    def markdown_to_pdf(
        self,
        markdown_path: str,
        pdf_path: Optional[str] = None,
        verbose: bool = False,  # kept for backward compat
    ) -> str:
        """Convert a Markdown file to PDF using WeasyPrint."""
        try:
            import markdown as md_lib
            from weasyprint import CSS, HTML
        except ImportError as exc:
            raise RuntimeError(
                "Missing dependencies. Install with: pip install markdown weasyprint"
            ) from exc

        src = Path(markdown_path)
        if not src.exists():
            raise FileNotFoundError(f"File not found: {src}")

        dst = Path(pdf_path) if pdf_path else src.with_suffix(".pdf")

        raw_html = md_lib.markdown(
            src.read_text(encoding="utf-8"),
            extensions=["extra", "codehilite"],
        )

        # Inject disclaimer right after the first </h1>
        if "<h1>" in raw_html:
            before, after = raw_html.split("</h1>", 1)
            raw_html = f"{before}</h1>{_CV_DISCLAIMER_HTML}{after}"

        HTML(string=raw_html).write_pdf(str(dst), stylesheets=[CSS(string=_CV_PDF_CSS)])
        logger.info("PDF written: %s", dst)
        return str(dst)

    # ------------------------------------------------------------------
    # Private — LLM helpers
    # ------------------------------------------------------------------

    def _chat(self, system_prompt: str, user_prompt: str) -> str:
        """Call the model and return the stripped response text."""
        response = self.client.chat.completions.create(
            model=self.deployment_name,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content.strip()

    @staticmethod
    def _parse_json(text: str) -> Dict[str, Any]:
        """Strip markdown fences from *text* and parse as JSON."""
        cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.MULTILINE)
        cleaned = re.sub(r"\s*```$", "", cleaned.strip(), flags=re.MULTILINE)
        return json.loads(cleaned.strip())

    # ------------------------------------------------------------------
    # Private — pipeline steps
    # ------------------------------------------------------------------

    def _load_profile(self, path: str) -> Dict[str, Any]:
        with open(path, encoding="utf-8") as f:
            return json.load(f)

    def _analyze_job_offer(self, job_offer_text: str) -> Dict[str, Any]:
        system = (
            "You are an expert tech job offer analyser. "
            "Extract structured information from the offer as JSON."
        )
        user = f"""Analyse this job offer:

{job_offer_text}

Return pure JSON (no markdown fences):
{{
  "role": "job title",
  "seniority": "junior/mid/senior/lead/staff",
  "company": {{"name": "", "type": "startup/consulting/enterprise/research", "size": "small/medium/large", "industry": ""}},
  "required_skills": [],
  "nice_to_have_skills": [],
  "responsibilities": [],
  "key_requirements": [],
  "culture_hints": [],
  "red_flags": [],
  "language": "es/en/ca",
  "detected_keywords": [],
  "location": "",
  "work_mode": "remote/hybrid/onsite"
}}

Detect the exact language of the offer and extract 10-15 key technical keywords.

JSON:"""

        try:
            return self._parse_json(self._chat(system, user))
        except Exception as e:
            logger.warning("Error analysing offer: %s", e)
            return {
                "role": "Unknown",
                "seniority": "mid",
                "company": {},
                "required_skills": [],
                "language": "en",
            }

    def _deduce_strategy(
        self,
        job_analysis: Dict[str, Any],
    ) -> CVStrategy:
        system = (
            "You are an expert in tech CV strategy. "
            "Given a job offer analysis and candidate profile, deduce the best tailoring strategy."
        )
        user = f"""Based on:

JOB OFFER ANALYSIS:
{json.dumps(job_analysis, indent=2, ensure_ascii=False)}

CANDIDATE PROFILE SUMMARY:
- Experiences: {len(self.profile.get('experience', []))}
- Projects: {len(self.profile.get('projects', []))}

Return JSON (no markdown fences):
{{
  "target_role": "technical_lead/platform_engineer/ml_consultant/etc",
  "emphasis_areas": [],
  "tone": "technical/consulting/leadership",
  "priority_experiences": [],
  "priority_skills": [],
  "summary_variant": "technical/management/consulting/default",
  "include_projects": true,
  "include_psychological_hints": false,
  "format_style": "detailed/compact/achievements_focused",
  "language": "es/en/ca",
  "reasoning": "2-3 sentences"
}}

JSON:"""

        try:
            data = self._parse_json(self._chat(system, user))
            logger.info(
                "✓ Strategy: target=%s tone=%s reasoning=%s",
                data.get("target_role"),
                data.get("tone"),
                data.get("reasoning"),
            )
            return CVStrategy(**data)
        except Exception as e:
            logger.warning("Error deducing strategy: %s", e)
            return CVStrategy(
                target_role="software_engineer",
                emphasis_areas=["technical"],
                tone="technical",
                priority_experiences=[],
                priority_skills=job_analysis.get("required_skills", [])[:10],
                summary_variant="default",
                include_projects=True,
                include_psychological_hints=False,
                format_style="balanced",
                language=job_analysis.get("language", "en"),
                reasoning="Default strategy (deduction error)",
            )

    def _generate_cv(
        self,
        job_analysis: Dict[str, Any],
        strategy: CVStrategy,
    ) -> str:
        lang = strategy.language.upper()
        keywords = ", ".join(job_analysis.get("detected_keywords", [])[:15])

        system = f"""You are an expert tech CV writer for a {lang}-language CV.
Generate a Markdown CV optimised for the offer, using only the provided profile JSON.

CRITICAL RULES — NO HALLUCINATION:
1. Use ONLY information that exists in the profile JSON.
2. Do NOT invent experiences, projects, skills or achievements.
3. Do NOT add technologies not mentioned in the profile.
4. Do NOT exaggerate numbers or metrics.
5. You may rephrase and highlight existing experience, but never fabricate it.
6. If a required skill is not in the profile, do not mention it."""

        user = f"""Generate a professional CV in {lang} using:

STRATEGY:
{json.dumps(strategy.__dict__, indent=2, ensure_ascii=False)}

JOB OFFER ANALYSIS:
{json.dumps(job_analysis, indent=2, ensure_ascii=False)}

FULL PROFILE:
{json.dumps(self.profile, indent=2, ensure_ascii=False)}

INSTRUCTIONS:
- Format: clean Markdown, no code blocks
- Structure: Header → Summary → Skills → Experience → Projects (if include_projects) → Education → Certifications
- Language: {lang}, consistent with the offer
- Length: 7000-8000 characters
- Style: {strategy.tone}, {strategy.format_style}
- Emphasis: {', '.join(strategy.emphasis_areas)}
- Prioritise experiences: {', '.join(strategy.priority_experiences[:3])}
- Top skills: {', '.join(strategy.priority_skills[:10])}

BOLD HIGHLIGHTING:
- Summary: bold **technical keywords** present in the profile: {keywords}
- Experience: **quantifiable achievements** and **technologies matching the offer**
- Skills: **bold** those matching the requirements

Output only Markdown (no code block wrappers):"""

        try:
            cv = self._chat(system, user)
            # Strip markdown fences in case the model wraps the output
            cv = re.sub(r"^```(?:markdown)?\s*", "", cv.strip(), flags=re.MULTILINE)
            cv = re.sub(r"\s*```$", "", cv.strip(), flags=re.MULTILINE)
            logger.info("✓ CV generated: %d characters", len(cv))
            return cv.strip()
        except Exception as e:
            logger.warning("Error generating CV: %s", e)
            return f"# Error generating CV\n\n{e}"

    # ------------------------------------------------------------------
    # Private — formatting & display helpers
    # ------------------------------------------------------------------

    def _format_plan(self, job_analysis: Dict[str, Any], strategy: CVStrategy) -> str:
        lines = [
            "# CV Generation Plan",
            "",
            f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "## 📊 Job Analysis",
            "",
            f"**Role:** {job_analysis.get('role', 'N/A')}",
            f"**Seniority:** {job_analysis.get('seniority', 'N/A')}",
            f"**Company:** {job_analysis.get('company', {}).get('name', 'N/A')}",
            f"**Type:** {job_analysis.get('company', {}).get('type', 'N/A')}",
            f"**Language:** {job_analysis.get('language', 'N/A')}",
            "",
            "**Required Skills:**",
        ]
        lines += [f"- {s}" for s in job_analysis.get("required_skills", [])]
        lines += ["", "**Key Responsibilities:**"]
        lines += [f"- {r}" for r in job_analysis.get("responsibilities", [])]
        lines += [
            "",
            "## 🎯 CV Strategy",
            "",
            f"**Target Role:** {strategy.target_role}",
            f"**Tone:** {strategy.tone}",
            f"**Format Style:** {strategy.format_style}",
            f"**Language:** {strategy.language}",
            "",
            "**Emphasis Areas:**",
        ]
        lines += [f"- {a}" for a in strategy.emphasis_areas]
        lines += ["", "**Priority Experiences:**"]
        lines += [f"- {e}" for e in strategy.priority_experiences]
        lines += ["", "**Priority Skills:**"]
        lines += [f"- {s}" for s in strategy.priority_skills[:15]]
        lines += ["", f"**Reasoning:** {strategy.reasoning}"]
        return "\n".join(lines)

    def _print_compatibility(self, c: Dict[str, Any]) -> None:
        sm = c.get("skill_match", {})
        em = c.get("experience_match", {})
        cf = c.get("culture_fit", {})
        print(
            f"\n{'='*60}\nCOMPATIBILITY REPORT\n{'='*60}\n"
            f"🎯 Overall score: {c.get('overall_score', 0)}/100\n"
            f"\n💻 Skills Match:      {sm.get('score', 0)}/100"
            f"   ✅ Matching: {len(sm.get('matching_skills', []))}"
            f"   ❌ Missing Critical: {len(sm.get('missing_critical', []))}"
            f"\n💼 Experience Match:  {em.get('score', 0)}/100"
            f"   Relevant: {', '.join(em.get('relevant_experiences', [])[:3])}"
            f"\n🎨 Culture Fit:       {cf.get('score', 0)}/100"
        )
        for label, key in [("💪 Strengths", "strengths"), ("⚠️  Gaps", "gaps")]:
            items = c.get(key, [])
            if items:
                print(f"\n{label}:")
                for item in items[:3]:
                    print(f"   • {item}")
        print(
            f"\n📋 Recommendation: {c.get('recommendation', '').upper()}"
            f"\n   {c.get('reasoning', '')}"
            f"\n{'='*60}\n"
        )

    @staticmethod
    def _default_compatibility() -> Dict[str, Any]:
        return {
            "overall_score": 50,
            "skill_match": {"score": 50, "matching_skills": [], "missing_critical": [], "missing_nice_to_have": []},
            "experience_match": {"score": 50, "relevant_experiences": [], "years_match": False, "seniority_match": False},
            "culture_fit": {"score": 50, "match_indicators": [], "potential_concerns": []},
            "strengths": [],
            "gaps": [],
            "recommendation": "consider",
            "reasoning": "Automatic analysis failed",
        }

    @staticmethod
    def _banner(title: str) -> None:
        sep = "=" * 60
        logger.info("\n%s\n%s\n%s", sep, title, sep) if title else logger.info(sep)
