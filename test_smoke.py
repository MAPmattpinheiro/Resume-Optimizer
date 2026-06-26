"""
Smoke tests — run without a live LLM or real PDF.
Tests each module in isolation using stubs and minimal inputs.
"""

import json
import pytest
from pathlib import Path
from unittest.mock import MagicMock, patch

from models import (
    ResumeData,
    WorkEntry,
    ProjectEntry,
    CategoryGap,
    KeywordGaps,
    OptimizationReport,
    LLMResponse,
)
from llm_utils import clean_json_response, parse_json_response
from report import ReportPrinter, _bar

# ── Fixtures ──────────────────────────────────────────────────────────────────


@pytest.fixture
def sample_resume():
    return ResumeData(
        name="Jane Smith",
        email="jane@example.com",
        github="github.com/janesmith",
        linkedin="linkedin.com/in/janesmith",
        summary="Senior engineer with 5 years experience.",
        skills=["Python", "FastAPI", "PostgreSQL", "Docker", "AWS"],
        work=[
            WorkEntry(
                company="Acme Corp",
                title="Senior Software Engineer",
                start_date="2021-01",
                end_date="Present",
                highlights=[
                    "Built REST APIs serving 50k daily users",
                    "Led migration to microservices",
                ],
            )
        ],
        projects=[
            ProjectEntry(
                name="Finance Tracker",
                description="Budgeting app with React + Node.js",
                url="github.com/janesmith/finance-tracker",
                highlights=["45 GitHub stars", "deployed on Heroku"],
                keywords=["React", "Node.js", "MongoDB"],
            )
        ],
        raw_text="Jane Smith\nSenior Software Engineer\nPython, FastAPI...",
    )


@pytest.fixture
def sample_report(sample_resume):
    return OptimizationReport(
        overall_score=58,
        verdict="Moderate — strong production signals, weak open source",
        summary="Good production experience but no open source contributions visible.",
        open_source=CategoryGap(
            score=8,
            present_signals=["GitHub URL present"],
            missing_signals=["No PRs to external repos", "No star counts mentioned"],
            actions=["Add GitHub URL to resume header", "List repos with star counts"],
        ),
        self_projects=CategoryGap(
            score=15,
            present_signals=["Finance Tracker project listed", "GitHub URL included"],
            missing_signals=["No deployment evidence beyond Heroku mention"],
            actions=["Add live URL or deployment metrics to each project"],
        ),
        production=CategoryGap(
            score=20,
            present_signals=["50k daily users mentioned", "Microservices migration"],
            missing_signals=["No latency/uptime metrics", "No on-call mention"],
            actions=["Add p99 latency or uptime SLA to API bullet"],
        ),
        technical_skills=CategoryGap(
            score=15,
            present_signals=["Python, FastAPI, Docker, AWS listed"],
            missing_signals=["No Kubernetes", "No system design vocabulary"],
            actions=["Add distributed systems or system design language to work bullets"],
        ),
        keyword_gaps=KeywordGaps(
            present=["Python", "FastAPI", "Docker", "AWS", "PostgreSQL"],
            missing=["Kubernetes", "Kafka", "distributed systems", "observability"],
        ),
        jd_gaps=["JD requires Kubernetes experience — not mentioned anywhere"],
        bonus_opportunities=["Add LeetCode profile if active"],
        deduction_risks=["'Familiar with Kubernetes' claimed but not demonstrated"],
        github_checklist=["Pin top 6 repos", "Add README to all pinned repos"],
    )


# ── llm_utils ─────────────────────────────────────────────────────────────────


class TestCleanJsonResponse:
    def test_strips_markdown_fences(self):
        raw = '```json\n{"score": 10}\n```'
        assert clean_json_response(raw) == '{"score": 10}'

    def test_strips_plain_fences(self):
        raw = '```\n{"score": 10}\n```'
        assert clean_json_response(raw) == '{"score": 10}'

    def test_passthrough_clean_json(self):
        raw = '{"score": 10}'
        assert clean_json_response(raw) == '{"score": 10}'

    def test_strips_whitespace(self):
        raw = '  \n  {"score": 10}  \n  '
        assert clean_json_response(raw) == '{"score": 10}'


class TestParseJsonResponse:
    def test_parses_clean_json(self):
        result = parse_json_response('{"score": 12, "actions": ["do this"]}')
        assert result["score"] == 12
        assert result["actions"] == ["do this"]

    def test_parses_fenced_json(self):
        raw = '```json\n{"score": 5}\n```'
        result = parse_json_response(raw)
        assert result["score"] == 5

    def test_raises_on_invalid(self):
        with pytest.raises(Exception):
            parse_json_response("this is not json at all")


# ── models ────────────────────────────────────────────────────────────────────


class TestModels:
    def test_resume_data_defaults(self):
        r = ResumeData()
        assert r.name == ""
        assert r.skills == []
        assert r.work == []

    def test_category_gap_score_bounds(self):
        with pytest.raises(Exception):
            CategoryGap(score=26)  # exceeds max
        with pytest.raises(Exception):
            CategoryGap(score=-1)  # below min

    def test_optimization_report_score_bounds(self):
        with pytest.raises(Exception):
            OptimizationReport(
                overall_score=101,
                open_source=CategoryGap(score=0),
                self_projects=CategoryGap(score=0),
                production=CategoryGap(score=0),
                technical_skills=CategoryGap(score=0),
            )

    def test_optimization_report_serializes(self, sample_report):
        data = sample_report.model_dump()
        assert data["overall_score"] == 58
        assert data["open_source"]["score"] == 8
        assert isinstance(data["keyword_gaps"]["missing"], list)


# ── report ────────────────────────────────────────────────────────────────────


class TestBar:
    def test_full_score(self):
        assert _bar(25, 25) == "█" * 10

    def test_zero_score(self):
        assert _bar(0, 25) == "░" * 10

    def test_half_score(self):
        result = _bar(12, 25)
        assert "█" in result
        assert "░" in result
        assert len(result) == 10


class TestReportPrinter:
    def test_prints_without_error(self, sample_report, capsys):
        printer = ReportPrinter(sample_report)
        printer.print()
        captured = capsys.readouterr()
        assert "58" in captured.out
        assert "Moderate" in captured.out
        assert "open_source" in captured.out
        assert "Kubernetes" in captured.out

    def test_prints_jd_gaps(self, sample_report, capsys):
        printer = ReportPrinter(sample_report)
        printer.print()
        captured = capsys.readouterr()
        assert "Kubernetes" in captured.out

    def test_prints_github_checklist(self, sample_report, capsys):
        printer = ReportPrinter(sample_report)
        printer.print()
        captured = capsys.readouterr()
        assert "Pin top 6 repos" in captured.out


# ── score_gap (mocked LLM) ───────────────────────────────────────────────────


class TestScoreGapAnalyzer:
    def _make_mock_provider(self, response_json: dict) -> MagicMock:
        provider = MagicMock()
        provider.chat.return_value = LLMResponse(
            content=json.dumps(response_json),
            model="mock",
            provider="mock",
        )
        return provider

    def test_analyze_returns_report(self, sample_resume):
        from score_gap import ScoreGapAnalyzer

        category_response = {
            "score": 15,
            "present_signals": ["something present"],
            "missing_signals": ["something missing"],
            "actions": ["do this thing"],
        }
        keyword_response = {
            "present": ["Python", "Docker"],
            "missing": ["Kubernetes"],
        }
        meta_response = {
            "verdict": "Test verdict",
            "summary": "Test summary",
            "jd_gaps": [],
            "bonus_opportunities": ["Add LeetCode"],
            "deduction_risks": [],
            "github_checklist": ["Pin repos"],
        }

        call_count = 0
        responses = [category_response] * 4 + [keyword_response, meta_response]

        mock_provider = MagicMock()

        def side_effect(system, user):
            nonlocal call_count
            resp = responses[min(call_count, len(responses) - 1)]
            call_count += 1
            return LLMResponse(content=json.dumps(resp), model="mock", provider="mock")

        mock_provider.chat.side_effect = side_effect

        with patch("score_gap.get_provider", return_value=mock_provider):
            analyzer = ScoreGapAnalyzer(sample_resume)
            report = analyzer.analyze()

        assert isinstance(report, OptimizationReport)
        assert report.overall_score == 60  # 4 x 15
        assert report.verdict == "Test verdict"
        assert report.open_source.score == 15

    def test_bad_llm_response_logs_warning_and_scores_zero(self, sample_resume, caplog):
        """A malformed LLM response should log a warning and return score=0, not crash."""
        import logging
        from score_gap import ScoreGapAnalyzer

        mock_provider = MagicMock()
        mock_provider.chat.return_value = LLMResponse(
            content="this is not json", model="mock", provider="mock"
        )

        with patch("score_gap.get_provider", return_value=mock_provider):
            analyzer = ScoreGapAnalyzer(sample_resume)
            with caplog.at_level(logging.WARNING, logger="score_gap"):
                result = analyzer._score_category("gap_analysis_open_source.jinja")

        assert result.score == 0
        assert any("Failed to parse" in r.message for r in caplog.records)


# ── pymupdf_rag error handling ────────────────────────────────────────────────


class TestPdfToMarkdown:
    def test_missing_file_raises(self, tmp_path):
        from pymupdf_rag import pdf_to_markdown

        fake = tmp_path / "nonexistent.pdf"
        with pytest.raises((ValueError, Exception)):
            pdf_to_markdown(fake)

    def test_corrupt_file_raises_value_error(self, tmp_path):
        from pymupdf_rag import pdf_to_markdown

        bad = tmp_path / "bad.pdf"
        bad.write_bytes(b"this is not a pdf")
        with pytest.raises((ValueError, Exception)):
            pdf_to_markdown(bad)


# ── optimize.py --from-cache ──────────────────────────────────────────────────


class TestFromCache:
    def test_load_resume_from_cache_round_trips(self, tmp_path, sample_resume):
        """_load_resume_from_cache should reconstruct ResumeData from JSON."""
        from optimize import _load_resume_from_cache

        cache_file = tmp_path / "resumecache_test.json"
        cache_file.write_text(json.dumps(sample_resume.model_dump()))

        loaded = _load_resume_from_cache(cache_file)
        assert loaded.name == sample_resume.name
        assert loaded.skills == sample_resume.skills
        assert len(loaded.work) == len(sample_resume.work)
        assert loaded.projects[0].name == sample_resume.projects[0].name
        assert loaded.projects[0].url == sample_resume.projects[0].url
