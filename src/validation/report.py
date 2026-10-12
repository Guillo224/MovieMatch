"""
report.py - The validation result value object and its two renderings
(console text, JSON file) (issue #11).
"""

import json
from dataclasses import asdict, dataclass
from pathlib import Path

from src.validation.checks import CheckResult


@dataclass
class ValidationReport:
    results: list[CheckResult]

    @property
    def all_passed(self) -> bool:
        return all(result.passed for result in self.results)


def render_console(report: ValidationReport) -> str:
    lines = ["Dataset Validation Report"]
    for result in report.results:
        status = "PASS" if result.passed else "FAIL"
        lines.append(f"[{status}] {result.name}: {result.details}")
    lines.append(f"Overall: {'PASS' if report.all_passed else 'FAIL'}")
    return "\n".join(lines)


def write_json(report: ValidationReport, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "overall_passed": report.all_passed,
        "checks": [asdict(result) for result in report.results],
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
