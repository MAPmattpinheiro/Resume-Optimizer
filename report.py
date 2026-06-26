from models import OptimizationReport


def _bar(score: int, max_score: int = 25, width: int = 10) -> str:
    filled = round((score / max_score) * width)
    return "█" * filled + "░" * (width - filled)


class ReportPrinter:
    def __init__(self, report: OptimizationReport):
        self.r = report

    def _section(self, title: str):
        print(f"\n── {title} {'─' * max(0, 52 - len(title))}")

    def print(self):
        r = self.r
        print("\n── Resume Optimizer Report ──────────────────────────────────────")
        print(f"\n  Overall Score Estimate:   {r.overall_score} / 100")
        print(f"  Verdict: {r.verdict}")
        if r.summary:
            print(f"\n  {r.summary}")

        print()
        cats = [
            ("open_source", "open_source     ", r.open_source),
            ("self_projects", "self_projects   ", r.self_projects),
            ("production", "production      ", r.production),
            ("technical_skills", "technical_skills", r.technical_skills),
        ]
        for _, label, cat in cats:
            print(f"  {label}  {_bar(cat.score)}  {cat.score} / 25")

        if r.keyword_gaps.present or r.keyword_gaps.missing:
            self._section("Keyword Gaps")
            if r.keyword_gaps.present:
                present = ", ".join(r.keyword_gaps.present[:8])
                print(f"\n  Present:  {present}")
            if r.keyword_gaps.missing:
                missing = ", ".join(r.keyword_gaps.missing[:8])
                print(f"  Missing:  {missing}")

        for _, label, cat in cats:
            if cat.actions:
                self._section(f"{label.strip()} — Actions")
                for i, action in enumerate(cat.actions, 1):
                    print(f"\n  {str(i).zfill(2)}  {action}")

        if r.jd_gaps:
            self._section("JD Gap Analysis")
            for i, gap in enumerate(r.jd_gaps, 1):
                print(f"\n  {str(i).zfill(2)}  {gap}")

        if r.bonus_opportunities:
            self._section("Bonus Opportunities")
            for i, b in enumerate(r.bonus_opportunities, 1):
                print(f"\n  {str(i).zfill(2)}  {b}")

        if r.deduction_risks:
            self._section("Deduction Risks")
            for i, d in enumerate(r.deduction_risks, 1):
                print(f"\n  {str(i).zfill(2)}  {d}")

        if r.github_checklist:
            self._section("GitHub Checklist")
            for i, g in enumerate(r.github_checklist, 1):
                print(f"\n  {str(i).zfill(2)}  {g}")

        print("\n" + "─" * 65)
