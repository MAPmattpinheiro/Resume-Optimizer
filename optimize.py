import argparse
import json
import logging
import sys
from pathlib import Path

from config import DEVELOPMENT_MODE
from optimizer import PDFHandler
from report import ReportPrinter
from score_gap import ScoreGapAnalyzer
from models import ResumeData

logger = logging.getLogger(__name__)


def _load_resume_from_cache(cache_path: Path) -> ResumeData:
    logger.info("Loading cached extraction from %s", cache_path)
    data = json.loads(cache_path.read_text(encoding="utf-8"))
    return ResumeData(**data)


def main():
    parser = argparse.ArgumentParser(
        description="Resume Optimizer — counter-agent to interviewstreet/hiring-agent"
    )
    parser.add_argument("resume", type=Path, help="Path to resume PDF")
    parser.add_argument("--jd", type=Path, default=None, help="Path to job description text file")
    parser.add_argument("--output", type=Path, default=None, help="Export full JSON report to file")
    parser.add_argument(
        "--from-cache",
        action="store_true",
        help="Skip PDF extraction and load from cache/resumecache_<name>.json instead",
    )
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable debug logging",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s  %(name)s  %(message)s",
    )

    if not args.resume.exists():
        print(f"Error: resume file not found: {args.resume}", file=sys.stderr)
        sys.exit(1)

    jd_text = None
    if args.jd:
        if not args.jd.exists():
            print(f"Error: JD file not found: {args.jd}", file=sys.stderr)
            sys.exit(1)
        jd_text = args.jd.read_text(encoding="utf-8")

    cache_path = Path("cache") / f"resumecache_{args.resume.stem}.json"

    if args.from_cache:
        if not cache_path.exists():
            print(
                f"Error: no cache found at '{cache_path}'. "
                "Run without --from-cache first to generate it.",
                file=sys.stderr,
            )
            sys.exit(1)
        print(f"Loading cached extraction: {cache_path}")
        resume_data = _load_resume_from_cache(cache_path)
    else:
        print("Extracting resume...")
        try:
            handler = PDFHandler(args.resume)
            resume_data = handler.extract()
        except ValueError as e:
            print(f"Error: {e}", file=sys.stderr)
            sys.exit(1)

        if DEVELOPMENT_MODE:
            cache_path.parent.mkdir(exist_ok=True)
            cache_path.write_text(json.dumps(resume_data.model_dump(), indent=2))
            logger.info("Cached extraction to %s", cache_path)

    print("Scoring against HackerRank rubric...")
    analyzer = ScoreGapAnalyzer(resume_data, jd_text=jd_text)
    report = analyzer.analyze()

    printer = ReportPrinter(report)
    printer.print()

    output_path = args.output or (Path("resume_analysis.json") if DEVELOPMENT_MODE else None)
    if output_path:
        output_path.write_text(json.dumps(report.model_dump(), indent=2))
        print(f"\nFull report written to: {output_path}")


if __name__ == "__main__":
    main()
