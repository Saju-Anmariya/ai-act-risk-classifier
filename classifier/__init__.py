"""EU AI Act risk classifier - rules, engine and reports."""
from .engine import classify, Assessment, Obligation

__all__ = ["classify", "Assessment", "Obligation"]
