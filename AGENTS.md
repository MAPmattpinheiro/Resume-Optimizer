# AGENTS.md

Guidelines for AI agents contributing to this repository.

## What this repo does

Resume Optimizer is a counter-agent to [interviewstreet/hiring-agent](https://github.com/interviewstreet/hiring-agent). It parses resume PDFs, scores them against the HackerRank hiring rubric across four categories (open_source, self_projects, production, technical_skills), and produces a prioritized optimization report.

## Directory map

```
optimize.py                  CLI entrypoint
optimizer.py                 PDF extraction — calls LLM per resume section
score_gap.py                 Gap scoring — calls LLM per rubric category
report.py                    Terminal output formatter
models.py                    Pydantic schemas + LLM provider classes
llm_utils.py                 Provider initialization, JSON cleanup
pymupdf_rag.py               PDF → Markdown via PyMuPDF
prompt.py                    Jinja template renderer
config.py                    DEVELOPMENT_MODE flag
prompts/templates/           All Jinja prompt templates
tests/                       Smoke and integration tests
```

## Rules for agents

- **Never commit `.env` or PDF files.** The `.gitignore` excludes both. Do not override it.
- **JSON-only responses from LLMs.** All templates instruct the model to return JSON only. Do not add prose responses to templates.
- **Schema changes require model updates.** If you change a template's output fields, update the matching Pydantic model in `models.py` and the parsing logic in `score_gap.py`.
- **Run smoke tests before finalizing.** `pytest tests/test_smoke.py` must pass without a live LLM.
- **Provider-agnostic prompts.** Templates must not reference a specific model by name or rely on model-specific behavior.
- **Do not hardcode scoring weights.** The 0–25 scale per category comes from the hiring-agent rubric. Do not change it without updating the README and the meta template.

## Safe files to modify

- `prompts/templates/*.jinja` — prompt logic and scoring criteria
- `report.py` — output formatting only, no scoring logic
- `config.py` — development flags

## Files that require care

- `models.py` — schema changes break parsing across multiple modules
- `score_gap.py` — orchestrates all LLM calls; change order carefully
- `optimizer.py` — extraction pipeline; section names must match template names
