import logging

from models import CategoryGap, KeywordGaps, OptimizationReport, ResumeData
from llm_utils import get_provider, parse_json_response
from prompt import render

logger = logging.getLogger(__name__)


class ScoreGapAnalyzer:
    def __init__(self, resume: ResumeData, jd_text: str | None = None):
        self.resume = resume
        self.jd_text = jd_text
        self.provider = get_provider()

    def _score_category(self, template: str) -> CategoryGap:
        system = render("system_message.jinja")
        prompt = render(
            template,
            resume=self.resume,
            jd_text=self.jd_text or "",
        )
        resp = self.provider.chat(system=system, user=prompt)
        try:
            data = parse_json_response(resp.content)
            return CategoryGap(
                score=int(data.get("score", 0)),
                present_signals=data.get("present_signals", []),
                missing_signals=data.get("missing_signals", []),
                actions=data.get("actions", []),
            )
        except Exception as e:
            logger.warning(
                "Failed to parse LLM response for template '%s': %s — scoring as 0",
                template,
                e,
            )
            logger.debug("Raw response was: %s", resp.content)
            return CategoryGap(score=0)

    def _score_keywords(self) -> KeywordGaps:
        system = render("system_message.jinja")
        prompt = render(
            "gap_analysis_keywords.jinja",
            resume=self.resume,
            jd_text=self.jd_text or "",
        )
        resp = self.provider.chat(system=system, user=prompt)
        try:
            data = parse_json_response(resp.content)
            return KeywordGaps(
                present=data.get("present", []),
                missing=data.get("missing", []),
            )
        except Exception as e:
            logger.warning("Failed to parse keyword gap response: %s", e)
            logger.debug("Raw response was: %s", resp.content)
            return KeywordGaps()

    def _score_meta(
        self,
        open_source: CategoryGap,
        self_projects: CategoryGap,
        production: CategoryGap,
        technical_skills: CategoryGap,
    ) -> dict:
        system = render("system_message.jinja")
        prompt = render(
            "gap_analysis_meta.jinja",
            resume=self.resume,
            jd_text=self.jd_text or "",
            open_source=open_source,
            self_projects=self_projects,
            production=production,
            technical_skills=technical_skills,
            total=open_source.score
            + self_projects.score
            + production.score
            + technical_skills.score,
        )
        resp = self.provider.chat(system=system, user=prompt)
        try:
            return parse_json_response(resp.content)
        except Exception as e:
            logger.warning("Failed to parse meta response: %s", e)
            logger.debug("Raw response was: %s", resp.content)
            return {}

    def analyze(self) -> OptimizationReport:
        logger.info("Scoring: open_source")
        print("  → open_source")
        open_source = self._score_category("gap_analysis_open_source.jinja")

        logger.info("Scoring: self_projects")
        print("  → self_projects")
        self_projects = self._score_category("gap_analysis_self_projects.jinja")

        logger.info("Scoring: production")
        print("  → production")
        production = self._score_category("gap_analysis_production.jinja")

        logger.info("Scoring: technical_skills")
        print("  → technical_skills")
        technical_skills = self._score_category("gap_analysis_technical_skills.jinja")

        logger.info("Scoring: keywords")
        print("  → keywords")
        keyword_gaps = self._score_keywords()

        logger.info("Scoring: meta")
        print("  → meta (verdict, bonuses, deductions, github)")
        meta = self._score_meta(open_source, self_projects, production, technical_skills)

        total = open_source.score + self_projects.score + production.score + technical_skills.score

        return OptimizationReport(
            overall_score=total,
            verdict=meta.get("verdict", ""),
            summary=meta.get("summary", ""),
            open_source=open_source,
            self_projects=self_projects,
            production=production,
            technical_skills=technical_skills,
            keyword_gaps=keyword_gaps,
            jd_gaps=meta.get("jd_gaps", []),
            bonus_opportunities=meta.get("bonus_opportunities", []),
            deduction_risks=meta.get("deduction_risks", []),
            github_checklist=meta.get("github_checklist", []),
        )
