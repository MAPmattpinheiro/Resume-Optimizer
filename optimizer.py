import logging
from pathlib import Path

from models import AwardEntry, EducationEntry, ProjectEntry, ResumeData, WorkEntry
from pymupdf_rag import pdf_to_markdown
from llm_utils import get_provider, parse_json_response
from prompt import render

logger = logging.getLogger(__name__)


class PDFHandler:
    def __init__(self, path: Path):
        self.path = path
        self.provider = get_provider()

    def extract(self) -> ResumeData:
        raw = pdf_to_markdown(self.path)
        system = render("system_message.jinja")

        sections = {
            "basics": render("basics.jinja", resume_text=raw),
            "work": render("work.jinja", resume_text=raw),
            "education": render("education.jinja", resume_text=raw),
            "skills": render("skills.jinja", resume_text=raw),
            "projects": render("projects.jinja", resume_text=raw),
            "awards": render("awards.jinja", resume_text=raw),
        }

        parsed: dict = {}
        for section, prompt in sections.items():
            logger.debug("Extracting section: %s", section)
            resp = self.provider.chat(system=system, user=prompt)
            try:
                parsed[section] = parse_json_response(resp.content)
            except Exception as e:
                logger.warning(
                    "Failed to parse '%s' section — using empty defaults: %s",
                    section,
                    e,
                )
                logger.debug("Raw response was: %s", resp.content)
                parsed[section] = {}

        b = parsed.get("basics", {})
        work_raw = parsed.get("work", {}).get("work", [])
        proj_raw = parsed.get("projects", {}).get("projects", [])
        edu_raw = parsed.get("education", {}).get("education", [])
        award_raw = parsed.get("awards", {}).get("awards", [])

        return ResumeData(
            name=b.get("name", ""),
            email=b.get("email", ""),
            github=b.get("github", ""),
            linkedin=b.get("linkedin", ""),
            summary=b.get("summary", ""),
            work=[WorkEntry(**w) for w in work_raw if isinstance(w, dict)],
            projects=[ProjectEntry(**p) for p in proj_raw if isinstance(p, dict)],
            education=[EducationEntry(**e) for e in edu_raw if isinstance(e, dict)],
            skills=parsed.get("skills", {}).get("skills", []),
            awards=[AwardEntry(**a) for a in award_raw if isinstance(a, dict)],
            raw_text=raw,
        )
