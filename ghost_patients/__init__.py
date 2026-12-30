"""Check a table of people for signs that it was generated, not measured."""

from .report import inspect, text_report, verdict
from .source import QUESTIONS, risk

__all__ = ["QUESTIONS", "inspect", "risk", "text_report", "verdict"]
