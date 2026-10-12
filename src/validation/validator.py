"""
validator.py - Runs an injected list of checks against an injected connection
(issue #11). This is the Pipes-and-Filters validation stage: it has no idea
how the movies table was populated, only how to read it.
"""

import sqlite3

from src.validation.checks import ValidationCheck
from src.validation.report import ValidationReport


class DatasetValidator:
    def __init__(self, connection: sqlite3.Connection, checks: list[ValidationCheck]):
        self._connection = connection
        self._checks = checks

    def run(self) -> ValidationReport:
        results = [check.run(self._connection) for check in self._checks]
        return ValidationReport(results=results)
