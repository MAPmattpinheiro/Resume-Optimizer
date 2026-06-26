from __future__ import annotations
from typing import Any
from pydantic import BaseModel, Field

# ── Resume data schemas ───────────────────────────────────────────────────────


class WorkEntry(BaseModel):
    company: str = ""
    title: str = ""
    start_date: str = ""
    end_date: str = ""
    highlights: list[str] = Field(default_factory=list)


class ProjectEntry(BaseModel):
    name: str = ""
    description: str = ""
    url: str = ""
    highlights: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)


class EducationEntry(BaseModel):
    institution: str = ""
    area: str = ""
    study_type: str = ""
    end_date: str = ""


class AwardEntry(BaseModel):
    title: str = ""
    awarder: str = ""
    summary: str = ""


class ResumeData(BaseModel):
    name: str = ""
    email: str = ""
    github: str = ""
    linkedin: str = ""
    summary: str = ""
    work: list[WorkEntry] = Field(default_factory=list)
    projects: list[ProjectEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    awards: list[AwardEntry] = Field(default_factory=list)
    raw_text: str = ""


# ── Gap analysis output schemas ───────────────────────────────────────────────


class CategoryGap(BaseModel):
    score: int = Field(ge=0, le=25)
    present_signals: list[str] = Field(default_factory=list)
    missing_signals: list[str] = Field(default_factory=list)
    actions: list[str] = Field(default_factory=list)


class KeywordGaps(BaseModel):
    present: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)


class OptimizationReport(BaseModel):
    overall_score: int = Field(ge=0, le=100)
    verdict: str = ""
    summary: str = ""
    open_source: CategoryGap
    self_projects: CategoryGap
    production: CategoryGap
    technical_skills: CategoryGap
    keyword_gaps: KeywordGaps = Field(default_factory=KeywordGaps)
    jd_gaps: list[str] = Field(default_factory=list)
    bonus_opportunities: list[str] = Field(default_factory=list)
    deduction_risks: list[str] = Field(default_factory=list)
    github_checklist: list[str] = Field(default_factory=list)

    def model_dump(self, **kwargs) -> dict[str, Any]:
        return super().model_dump(**kwargs)


# ── LLM provider interfaces ───────────────────────────────────────────────────


class LLMResponse(BaseModel):
    content: str
    model: str = ""
    provider: str = ""


class OllamaProvider:
    def __init__(self, model: str):
        import ollama

        self.model = model
        self._client = ollama

    def chat(self, system: str, user: str) -> LLMResponse:
        response = self._client.chat(
            model=self.model,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        )
        return LLMResponse(
            content=response.message.content,
            model=self.model,
            provider="ollama",
        )


class GeminiProvider:
    def __init__(self, model: str, api_key: str):
        import google.generativeai as genai

        genai.configure(api_key=api_key)
        self._genai = genai
        self.model = model

    def chat(self, system: str, user: str) -> LLMResponse:
        model = self._genai.GenerativeModel(
            model_name=self.model,
            system_instruction=system,
        )
        response = model.generate_content(user)
        return LLMResponse(
            content=response.text,
            model=self.model,
            provider="gemini",
        )
