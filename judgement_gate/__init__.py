"""Judgement Gate: commit your own take before the AI answers, then track who was right."""
from .ledger import commit, record_ai, resolve, stats
from .trigger import check, strip_take

__all__ = ["check", "strip_take", "commit", "record_ai", "resolve", "stats"]
