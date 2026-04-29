"""
Tests for IntelligentCVBuilder — pure/unit-testable methods only.
All LLM calls are mocked; no real API credentials required.
"""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

# ---------------------------------------------------------------------------
# Helpers to build a minimal builder without touching the filesystem or API
# ---------------------------------------------------------------------------

MINIMAL_PROFILE = {
    "personal_info": {"name": "Jane Doe", "email": "jane@example.com"},
    "professional_summary": {"default": "MLOps engineer."},
    "experience": [{"company": "Acme", "title": "ML Engineer", "dates": "2023-2025"}],
    "skills": {"languages": ["Python"], "tools": ["Docker", "Kubernetes"]},
    "projects": [],
    "education": [],
    "certifications": [],
}

MINIMAL_JOB_ANALYSIS = {
    "role": "MLOps Engineer",
    "seniority": "senior",
    "company": {"name": "TechCorp", "type": "enterprise", "size": "large", "industry": "tech"},
    "required_skills": ["Python", "Kubernetes", "Docker"],
    "nice_to_have_skills": ["Terraform"],
    "responsibilities": ["Build ML pipelines"],
    "key_requirements": [],
    "culture_hints": [],
    "red_flags": [],
    "language": "en",
    "detected_keywords": ["Kubernetes", "Python", "Docker"],
    "location": "Barcelona",
    "work_mode": "hybrid",
}


def make_builder(tmp_path: Path) -> "IntelligentCVBuilder":  # noqa: F821
    """Return a builder backed by a temp profile — no real API calls."""
    from src.intelligent_cv_builder import IntelligentCVBuilder

    profile_file = tmp_path / "profile.json"
    profile_file.write_text(json.dumps(MINIMAL_PROFILE), encoding="utf-8")

    with patch("src.intelligent_cv_builder.AzureOpenAI"):
        builder = IntelligentCVBuilder(
            profile_path=str(profile_file),
            azure_endpoint="https://fake.openai.azure.com/",
            api_key="fake-key",
        )
    return builder


# ---------------------------------------------------------------------------
# _parse_json
# ---------------------------------------------------------------------------

class TestParseJson:
    from src.intelligent_cv_builder import IntelligentCVBuilder as _B

    def test_plain_json(self):
        from src.intelligent_cv_builder import IntelligentCVBuilder
        result = IntelligentCVBuilder._parse_json('{"a": 1, "b": "hello"}')
        assert result == {"a": 1, "b": "hello"}

    def test_json_fenced_with_json_tag(self):
        from src.intelligent_cv_builder import IntelligentCVBuilder
        text = '```json\n{"key": "value"}\n```'
        assert IntelligentCVBuilder._parse_json(text) == {"key": "value"}

    def test_json_fenced_without_tag(self):
        from src.intelligent_cv_builder import IntelligentCVBuilder
        text = '```\n{"x": 42}\n```'
        assert IntelligentCVBuilder._parse_json(text) == {"x": 42}

    def test_malformed_raises(self):
        from src.intelligent_cv_builder import IntelligentCVBuilder
        with pytest.raises(json.JSONDecodeError):
            IntelligentCVBuilder._parse_json("not json at all")

    def test_empty_string_raises(self):
        from src.intelligent_cv_builder import IntelligentCVBuilder
        with pytest.raises((json.JSONDecodeError, ValueError)):
            IntelligentCVBuilder._parse_json("")


# ---------------------------------------------------------------------------
# _default_compatibility
# ---------------------------------------------------------------------------

class TestDefaultCompatibility:
    def test_has_required_keys(self):
        from src.intelligent_cv_builder import IntelligentCVBuilder
        result = IntelligentCVBuilder._default_compatibility()
        for key in ("overall_score", "skill_match", "experience_match",
                    "culture_fit", "strengths", "gaps", "recommendation", "reasoning"):
            assert key in result

    def test_score_is_int(self):
        from src.intelligent_cv_builder import IntelligentCVBuilder
        result = IntelligentCVBuilder._default_compatibility()
        assert isinstance(result["overall_score"], int)

    def test_recommendation_is_string(self):
        from src.intelligent_cv_builder import IntelligentCVBuilder
        result = IntelligentCVBuilder._default_compatibility()
        assert isinstance(result["recommendation"], str)


# ---------------------------------------------------------------------------
# _format_plan
# ---------------------------------------------------------------------------

class TestFormatPlan:
    def test_contains_all_sections(self, tmp_path):
        from src.intelligent_cv_builder import CVStrategy
        builder = make_builder(tmp_path)
        strategy = CVStrategy(
            target_role="ml_engineer",
            emphasis_areas=["technical"],
            tone="technical",
            priority_experiences=["Acme"],
            priority_skills=["Python", "Docker"],
            summary_variant="technical",
            include_projects=True,
            include_psychological_hints=False,
            format_style="detailed",
            language="en",
            reasoning="Strong technical match.",
        )
        plan = builder._format_plan(MINIMAL_JOB_ANALYSIS, strategy)

        assert "# CV Generation Plan" in plan
        assert "## 📊 Job Analysis" in plan
        assert "## 🎯 CV Strategy" in plan
        assert "MLOps Engineer" in plan
        assert "ml_engineer" in plan
        assert "Strong technical match." in plan

    def test_contains_required_skills(self, tmp_path):
        from src.intelligent_cv_builder import CVStrategy
        builder = make_builder(tmp_path)
        strategy = CVStrategy(
            target_role="ml_engineer",
            emphasis_areas=[],
            tone="technical",
            priority_experiences=[],
            priority_skills=[],
            summary_variant="default",
            include_projects=False,
            include_psychological_hints=False,
            format_style="compact",
            language="en",
            reasoning="default",
        )
        plan = builder._format_plan(MINIMAL_JOB_ANALYSIS, strategy)
        for skill in MINIMAL_JOB_ANALYSIS["required_skills"]:
            assert skill in plan

    def test_has_generated_timestamp(self, tmp_path):
        from src.intelligent_cv_builder import CVStrategy
        builder = make_builder(tmp_path)
        strategy = CVStrategy(
            target_role="x", emphasis_areas=[], tone="technical",
            priority_experiences=[], priority_skills=[], summary_variant="default",
            include_projects=False, include_psychological_hints=False,
            format_style="compact", language="en", reasoning="x",
        )
        plan = builder._format_plan(MINIMAL_JOB_ANALYSIS, strategy)
        year = str(datetime.now().year)
        assert year in plan


# ---------------------------------------------------------------------------
# _analyze_job_offer — fallback on LLM error
# ---------------------------------------------------------------------------

class TestAnalyzeJobOfferFallback:
    def test_returns_fallback_on_chat_error(self, tmp_path):
        builder = make_builder(tmp_path)
        builder._chat = MagicMock(side_effect=Exception("API down"))

        result = builder._analyze_job_offer("Some job offer text")

        assert result["role"] == "Unknown"
        assert "required_skills" in result
        assert "language" in result


# ---------------------------------------------------------------------------
# _deduce_strategy — fallback on LLM error
# ---------------------------------------------------------------------------

class TestDeduceStrategyFallback:
    def test_returns_fallback_on_chat_error(self, tmp_path):
        builder = make_builder(tmp_path)
        builder._chat = MagicMock(side_effect=Exception("timeout"))

        strategy = builder._deduce_strategy(MINIMAL_JOB_ANALYSIS)

        assert strategy.target_role == "software_engineer"
        assert isinstance(strategy.emphasis_areas, list)
        assert strategy.language == "en"  # inherits from job_analysis


# ---------------------------------------------------------------------------
# get_compatibility_score — fallback on LLM error
# ---------------------------------------------------------------------------

class TestCompatibilityFallback:
    def test_returns_default_on_error(self, tmp_path):
        builder = make_builder(tmp_path)
        builder._chat = MagicMock(side_effect=Exception("network error"))

        result = builder.get_compatibility_score("Some job offer")

        assert result["overall_score"] == 50
        assert result["recommendation"] == "consider"


# ---------------------------------------------------------------------------
# build_intelligent_cv — integration with mocked LLM
# ---------------------------------------------------------------------------

FAKE_JOB_ANALYSIS_JSON = json.dumps(MINIMAL_JOB_ANALYSIS)

FAKE_STRATEGY_JSON = json.dumps({
    "target_role": "ml_engineer",
    "emphasis_areas": ["technical"],
    "tone": "technical",
    "priority_experiences": ["Acme"],
    "priority_skills": ["Python"],
    "summary_variant": "technical",
    "include_projects": True,
    "include_psychological_hints": False,
    "format_style": "detailed",
    "language": "en",
    "reasoning": "Good match.",
})

FAKE_CV_MARKDOWN = "# Jane Doe\n\nMLOps Engineer\n\n## Experience\n\n- Acme: ML Engineer"


class TestBuildIntelligentCV:
    def test_creates_output_files(self, tmp_path):
        builder = make_builder(tmp_path)

        # Mock _chat to return different values per call
        builder._chat = MagicMock(side_effect=[
            FAKE_JOB_ANALYSIS_JSON,
            FAKE_STRATEGY_JSON,
            FAKE_CV_MARKDOWN,
        ])

        output_dir = tmp_path / "outputs" / "test_offer"
        result = builder.build_intelligent_cv("A job offer text", output_dir)

        assert (output_dir / "cv.md").exists()
        assert (output_dir / "plan.md").exists()
        assert result["cv_markdown"] == FAKE_CV_MARKDOWN

    def test_cv_file_content(self, tmp_path):
        builder = make_builder(tmp_path)
        builder._chat = MagicMock(side_effect=[
            FAKE_JOB_ANALYSIS_JSON,
            FAKE_STRATEGY_JSON,
            FAKE_CV_MARKDOWN,
        ])
        output_dir = tmp_path / "out"
        result = builder.build_intelligent_cv("offer", output_dir)

        written = (output_dir / "cv.md").read_text(encoding="utf-8")
        assert "Jane Doe" in written

    def test_plan_file_has_sections(self, tmp_path):
        builder = make_builder(tmp_path)
        builder._chat = MagicMock(side_effect=[
            FAKE_JOB_ANALYSIS_JSON,
            FAKE_STRATEGY_JSON,
            FAKE_CV_MARKDOWN,
        ])
        output_dir = tmp_path / "out2"
        builder.build_intelligent_cv("offer", output_dir)

        plan = (output_dir / "plan.md").read_text(encoding="utf-8")
        assert "## 📊 Job Analysis" in plan
        assert "## 🎯 CV Strategy" in plan
