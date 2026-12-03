"""Turn assessments into a Markdown report and a flat table (for CSV export)."""

from __future__ import annotations

from datetime import date

from .engine import classify
from . import rules as R

DISCLAIMER = (
    "_Simplified screening based on Regulation (EU) 2024/1689 as amended by Regulation (EU) 2026/1744 "
    "(Digital Omnibus on AI). It is not legal advice; confirm results with legal counsel._"
)


def system_report(system: dict) -> str:
    """Markdown report for one AI system in the register."""
    a = classify(system["answers"])
    lines = [
        f"## {system['name']}",
        "",
        f"| Field | Value |",
        f"|---|---|",
        f"| Business owner | {system.get('owner', '-')} |",
        f"| Vendor / provider | {system.get('vendor', '-')} |",
        f"| Our role | {system['answers'].get('role', 'deployer')} |",
        f"| **Risk tier** | **{a.tier}** |",
        f"| Priority | {a.priority} |",
        f"| Fully compliant by | {a.deadline or '-'} |",
        "",
        f"**Purpose:** {system.get('description', '-')}",
        "",
        "### Why this tier",
    ]
    lines += [f"- {r}" for r in a.reasoning]

    if a.obligations:
        lines += ["", "### Our obligations", "", "| Article | What to do | Applies from |", "|---|---|---|"]
        lines += [f"| {o.article} | {o.text} | {o.applies_from} |" for o in a.obligations]

    if a.vendor_checks:
        lines += ["", "### Check with the provider/vendor", "",
                  "These duties belong to the other party. Ask for evidence (contract clause, documentation).", "",
                  "| Article | Their duty |", "|---|---|"]
        lines += [f"| {o.article} | {o.text} |" for o in a.vendor_checks]

    if a.gdpr_notes:
        lines += ["", "### GDPR"]
        lines += [f"- {n}" for n in a.gdpr_notes]

    if a.iso_controls:
        lines += ["", "### ISO/IEC 42001 controls to apply"]
        lines += [f"- {c}" for c in a.iso_controls]

    if a.warnings:
        lines += ["", "### Notes"]
        lines += [f"- {w}" for w in a.warnings]

    return "\n".join(lines)


def register_report(register: list[dict], organisation: str = "Our organisation") -> str:
    """Full Markdown report: summary table plus one section per system."""
    rows = sorted(register_table(register), key=lambda r: R.TIER_ORDER.index(r["Risk tier"]))
    counts = {t: sum(1 for r in rows if r["Risk tier"] == t) for t in R.TIER_ORDER}

    lines = [
        f"# AI System Register - {organisation}",
        "",
        f"Generated on {date.today().isoformat()}.",
        "",
        DISCLAIMER,
        "",
        "## Summary",
        "",
        " | ".join(f"**{t}:** {n}" for t, n in counts.items()),
        "",
        "| AI system | Owner | Role | Risk tier | Priority | Fully compliant by |",
        "|---|---|---|---|---|---|",
    ]
    lines += [
        f"| {r['AI system']} | {r['Owner']} | {r['Role']} | {r['Risk tier']} | {r['Priority']} | {r['Fully compliant by']} |"
        for r in rows
    ]
    order = {r["AI system"]: i for i, r in enumerate(rows)}
    for s in sorted(register, key=lambda s: order.get(s["name"], 0)):
        lines += ["", "---", "", system_report(s)]
    return "\n".join(lines) + "\n"


def register_table(register: list[dict]) -> list[dict]:
    """One flat row per system (for the dashboard table and CSV export)."""
    rows = []
    for s in register:
        a = classify(s["answers"])
        rows.append({
            "AI system": s["name"],
            "Owner": s.get("owner", ""),
            "Vendor": s.get("vendor", ""),
            "Role": s["answers"].get("role", "deployer"),
            "Risk tier": a.tier,
            "Priority": a.priority,
            "Fully compliant by": a.deadline or "",
            "Our obligations": len(a.obligations),
            "Vendor checks": len(a.vendor_checks),
            "Personal data": "Yes" if s["answers"].get("personal_data") else "No",
        })
    return rows
