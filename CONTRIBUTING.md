# Contributing

Thanks for your interest in improving Resume Optimizer.

## Key principles

- Keep gap analysis prompts declarative and provider-agnostic. A prompt that works well on `gemma3:4b` should degrade gracefully on weaker models, not break.
- Validate changes with a few real resumes across both providers and at least two experience levels (entry-level and senior).
- Add or adjust smoke tests that call each stage with minimal inputs before opening a PR.

## Setup

```
$ git clone https://github.com/yourusername/resume-optimizer
$ cd resume-optimizer
$ python -m venv .venv && source .venv/bin/activate
$ pip install -r requirements.txt
$ cp .env.example .env  # set LLM_PROVIDER and DEFAULT_MODEL
```

## Running tests

```
$ python -m pytest tests/ -v
```

Smoke tests run without a real PDF or live LLM — they use minimal stubs and are fast. Integration tests require `LLM_PROVIDER` and `DEFAULT_MODEL` set in your environment and will call the model.

## Changing prompts

All scoring logic lives in `prompts/templates/`. The gap analysis templates follow a consistent contract:

- Accept `resume` (a `ResumeData` object) and optionally `jd_text`
- Return JSON matching the schema in `models.py`
- Score on a 0–25 scale per category

If you change a template's output schema, update the corresponding Pydantic model in `models.py` and the parsing logic in `score_gap.py`.

## Adding a new LLM provider

1. Add a provider class to `models.py` with a `.chat(system, user) -> LLMResponse` method.
2. Register it in `llm_utils.get_provider()` with a new `LLM_PROVIDER` string.
3. Add it to the Provider details section of `README.md`.
4. Add a smoke test in `tests/test_smoke.py`.

## Pull request checklist

- [ ] Smoke tests pass (`pytest tests/`)
- [ ] Tested against at least one real resume with Ollama
- [ ] No PDF files or `.env` committed
- [ ] README updated if behavior or setup changed
