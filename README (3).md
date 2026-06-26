# Resume Optimizer

**Counter-agent to [interviewstreet/hiring-agent](https://github.com/interviewstreet/hiring-agent).** Analyzes your resume against the HackerRank AI scoring rubric and tells you exactly what to add, rewrite, or strengthen to score higher — before the hiring agent ever sees it.

[![Python](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://www.python.org/downloads/release/python-3110/)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Code style: Black](https://img.shields.io/badge/code%20style-Black-000000.svg)](https://github.com/psf/black)

---

## Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Installation and Setup](#installation-and-setup)
  - [Prerequisites](#prerequisites)
  - [Quick setup with pip](#quick-setup-with-pip)
  - [Ollama models](#ollama-models)
- [Configuration](#configuration)
- [How it works](#how-it-works)
- [CLI usage](#cli-usage)
- [Output](#output)
- [Directory layout](#directory-layout)
- [Provider details](#provider-details)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

The HackerRank hiring agent scores resumes on four categories — `open_source`, `self_projects`, `production`, and `technical_skills` — plus bonus points and deductions. It also pulls GitHub signals separately. Most candidates don't know what it's looking for until after they're rejected.

Resume Optimizer reverse-engineers that rubric. It parses your resume PDF, scores it against the same criteria the hiring agent uses, identifies missing keywords, flags deduction risks, and generates a prioritized action list for each scoring category. You can run fully local with Ollama or use Google Gemini.

---

## Architecture

| **Flow** | **Key modules** |
|---|---|
| `pymupdf_rag.py` converts resume PDF to Markdown text. `optimizer.py` calls the LLM per scoring category using Jinja templates under `prompts/templates`. `score_gap.py` compares resume signals against the hiring agent's rubric and produces a structured gap report. `report.py` formats and prints the optimization report with category scores, missing signals, rewrite actions, and bonus opportunities. | `models.py` Pydantic schemas and LLM provider interfaces. `llm_utils.py` Provider initialization and response cleanup. `prompts/` All Jinja templates for gap analysis and scoring. |

---

## Installation and Setup

### Prerequisites

- **Python 3.11+**

  The repository pins `.python-version` to 3.11.13.

- **One LLM backend** (either of them)
  - **Ollama** for local models — install from the [official site](https://ollama.com/), then run `ollama serve`.
  - **Google Gemini** — get an API key from [here](https://aistudio.google.com/api-keys).

### Quick setup with pip

```
$ git clone https://github.com/yourusername/resume-optimizer
$ cd resume-optimizer

$ python -m venv .venv
# Linux or macOS
$ source .venv/bin/activate
# Windows
# .venv\Scripts\activate

$ pip install -r requirements.txt

# For development and testing
$ pip install -r requirements-dev.txt
```

### Ollama Models

Pull the model you want to use:

```
$ ollama pull gemma3:4b
```

For better results on longer resumes:

```
# Higher system configuration
$ ollama pull gemma3:12b

# Lower system configuration
$ ollama pull gemma3:1b
```

---

## Configuration

Copy the template and set your environment variables:

```
$ cp .env.example .env
```

**Environment variables**

| Variable | Values | Description |
|---|---|---|
| `LLM_PROVIDER` | `ollama` or `gemini` | Chooses provider. Defaults to Ollama. |
| `DEFAULT_MODEL` | e.g. `gemma3:4b` or `gemini-2.5-pro` | Model name passed to the provider. |
| `GEMINI_API_KEY` | string | Required when `LLM_PROVIDER=gemini`. |

Provider mapping lives in `prompt.py` and `models.py`. The `config.py` file has a single flag:

```python
# config.py
DEVELOPMENT_MODE = True  # enables caching and JSON export
```

---

## How it works

**1) PDF extraction**

- `pymupdf_rag.py` reads the resume PDF using PyMuPDF and converts pages to Markdown-like text.
- Handles headings, bullet points, links, and basic formatting.

**2) Section parsing**

- `prompts/templates/*.jinja` define extraction instructions for each resume section: Basics, Work, Education, Skills, Projects, Awards.
- `optimizer.PDFHandler` calls the LLM per section and assembles a structured `ResumeData` object.

**3) Gap scoring**

- `score_gap.py` runs the resume data against the hiring agent's four scoring categories:
  - `open_source` — PRs merged, contributor history, GitHub stars
  - `self_projects` — Personal projects, deployment evidence, problem-solving scope
  - `production` — Scale signals, real users, measurable business impact
  - `technical_skills` — Language depth, framework breadth, system design vocabulary
- Each category scores 0–25 (100 total), matching the hiring agent's rubric exactly.

**4) Optimization report**

- `report.py` prints a structured report with:
  - Per-category score estimate and evidence gap
  - Missing keywords to add
  - Prioritized rewrite actions per section
  - Bonus point opportunities (publications, competitive programming, OSS maintainer roles)
  - Deduction risks (vague buzzwords with no supporting evidence)
  - GitHub profile checklist (the hiring agent scores GitHub separately)

**5) Output and export**

- Prints a readable report to stdout.
- When `DEVELOPMENT_MODE=True`, writes `resume_analysis.json` with full structured output and caches intermediate data under `cache/`.

---

## CLI usage

### Analyze a resume

Provide a path to a resume PDF:

```
$ python optimize.py /path/to/resume.pdf
```

### Analyze against a specific job description

Pass a job description text file to get JD-specific keyword gap analysis:

```
$ python optimize.py /path/to/resume.pdf --jd /path/to/job_description.txt
```

### Export full JSON report

```
$ python optimize.py /path/to/resume.pdf --output report.json
```

### Skip re-extraction with cached results

PDF extraction makes 6 LLM calls. On subsequent runs, load from cache to skip straight to scoring:

```
$ python optimize.py /path/to/resume.pdf --from-cache
```

The cache is written to `cache/resumecache_<basename>.json` on first run when `DEVELOPMENT_MODE=True`. Useful when iterating on prompt templates without re-parsing the PDF each time.

### Enable debug logging

```
$ python optimize.py /path/to/resume.pdf --verbose
```

Prints `WARNING`-level parse failures by default. `--verbose` / `-v` upgrades to `DEBUG` and shows raw LLM responses for any failed parse.

What happens:

1. The PDF is extracted and cached to `cache/resumecache_<basename>.json` in development mode.
2. Each scoring category is evaluated independently via the LLM.
3. The optimizer prints the full report and writes `resume_analysis.json` in development mode.

---

## Output

```
── Resume Optimizer Report ──────────────────────────────────────

  Overall Score Estimate:   58 / 100
  Verdict: Moderate — strong technical skills, weak open source signals

  open_source        ████░░░░░░  12 / 25
  self_projects      ██████░░░░  15 / 25
  production         ████████░░  20 / 25
  technical_skills   ████████░░  19 / 25 (bonus: +2 for system design language)

── Keyword Gaps ─────────────────────────────────────────────────

  Present:  Python, React, PostgreSQL, Docker, AWS, CI/CD
  Missing:  distributed systems, Kubernetes, Kafka, observability,
            infrastructure as code, microservices, high availability

── Open Source — Actions ────────────────────────────────────────

  01  Add GitHub profile URL to resume header
  02  List specific repos with star counts, e.g. "github.com/you/project (★ 120)"
  03  Mention any PRs merged to external repos by name and repo
  04  Add an open source section if you have ≥ 1 meaningful contribution

── Self Projects — Actions ──────────────────────────────────────

  01  Each project needs: what it does, who uses it, and a GitHub/live URL
  02  Add deployment evidence: "deployed on AWS Lambda, ~500 req/day"
  03  Replace "built a budgeting app" with the actual problem it solved

[... continues per category ...]

── Bonus Opportunities ──────────────────────────────────────────

  01  Competitive programming: add LeetCode/Codeforces handle if you have one
  02  Publications: list any blog posts or technical writing with URLs

── Deduction Risks ──────────────────────────────────────────────

  01  "Familiar with Kubernetes" — not demonstrated anywhere; remove or prove it
  02  "Strong communication skills" — non-technical filler, remove

── GitHub Checklist ─────────────────────────────────────────────

  01  Pin your 6 best repos on your GitHub profile
  02  Add README files to all pinned repos — the agent reads them
  03  Make sure commit history is public (not all private)
  04  Add a bio and location to your profile
```

---

## Directory layout

```
.
├── .env.example
├── .python-version
├── .gitignore
├── .github/
│   └── workflows/
│       └── ci.yml
├── AGENTS.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
├── config.py
├── optimizer.py
├── score_gap.py
├── report.py
├── llm_utils.py
├── models.py
├── prompt.py
├── pymupdf_rag.py
├── requirements.txt
├── requirements-dev.txt
├── optimize.py
└── prompts/
    └── templates/
        ├── system_message.jinja
        ├── basics.jinja
        ├── work.jinja
        ├── education.jinja
        ├── skills.jinja
        ├── projects.jinja
        ├── awards.jinja
        ├── gap_analysis_open_source.jinja
        ├── gap_analysis_self_projects.jinja
        ├── gap_analysis_production.jinja
        ├── gap_analysis_technical_skills.jinja
        ├── gap_analysis_keywords.jinja
        └── gap_analysis_meta.jinja
```

---

## Provider details

### Ollama

- Set `LLM_PROVIDER=ollama`
- Set `DEFAULT_MODEL` to any pulled model, e.g. `gemma3:4b`
- The provider wrapper in `models.OllamaProvider` calls `ollama.chat`

### Gemini

- Set `LLM_PROVIDER=gemini`
- Set `DEFAULT_MODEL` to a supported Gemini model, e.g. `gemini-2.0-flash`
- Provide `GEMINI_API_KEY`
- The wrapper in `models.GeminiProvider` adapts responses to a unified format

---

## How this relates to hiring-agent

This project is intentionally built as a companion to [interviewstreet/hiring-agent](https://github.com/interviewstreet/hiring-agent). The scoring rubric, section structure, and LLM provider interface mirror that repo so the two can be run side by side:

```
# Score a resume (hiring-agent)
$ python score.py resume.pdf

# Optimize it (this repo), then re-score
$ python optimize.py resume.pdf
$ python score.py resume.pdf
```

The gap analysis templates in `prompts/templates/gap_analysis_*.jinja` are written against the same criteria defined in hiring-agent's `resume_evaluation_criteria.jinja`.

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for full guidelines and [AGENTS.md](AGENTS.md) for AI agent contributors.

Key principles:

- Keep gap analysis prompts declarative and provider-agnostic.
- Validate changes with a few real resumes across different providers and experience levels.
- Add or adjust smoke tests that call each stage with minimal inputs.

---

## License

[MIT](LICENSE) © 2025
