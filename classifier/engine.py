"""
Classification engine: takes the answers about one AI system and returns its
EU AI Act risk tier, the legal reasoning, the obligations, and the matching
ISO/IEC 42001 controls.

The engine follows the order a compliance analyst would use:
    1. Is it an AI system, and is it in scope?          (Art. 2, Art. 3(1))
    2. Is it a prohibited practice?                     (Art. 5)
    3. Is it high-risk?                                 (Art. 6, Annex I, Annex III)
    4. Does it carry transparency duties?               (Art. 50)
    5. Is the organisation a provider of a GPAI model?  (Art. 53, Art. 55)
    6. Baseline duties for everyone in scope            (Art. 4 AI literacy, GDPR)
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict

from . import rules as R


@dataclass
class Obligation:
    article: str
    text: str
    who: str              # "provider", "deployer" or "all"
    applies_from: str     # ISO date

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Assessment:
    tier: str
    priority: str
    reasoning: list[str] = field(default_factory=list)
    obligations: list[Obligation] = field(default_factory=list)       # duties for this organisation
    vendor_checks: list[Obligation] = field(default_factory=list)     # duties of the other party to verify
    iso_controls: list[str] = field(default_factory=list)
    gdpr_notes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    deadline: str | None = None                                       # earliest upcoming key date

    def to_dict(self) -> dict:
        d = asdict(self)
        return d


def _role_covers(role: str, who: str) -> bool:
    """Does the organisation's role ('provider', 'deployer', 'both') carry a duty meant for `who`?"""
    if who == "all" or role == "both":
        return True
    return role == who


def classify(answers: dict) -> Assessment:
    """
    Classify one AI system.

    Expected keys in `answers` (all optional, sensible defaults apply):
        role                    "provider" | "deployer" | "both"
        is_ai_system            bool
        excluded_scope          bool   (military/defence/national security, pure R&D, personal use)
        prohibited              list[str]  keys of rules.PROHIBITED_PRACTICES
        annex_i_product         bool   (safety component of a product under Annex I law)
        annex_iii               list[str]  keys of rules.ANNEX_III
        art6_3_conditions       list[str]  keys of rules.ART_6_3_CONDITIONS
        profiling               bool   (profiles natural persons)
        transparency            list[str]  keys of rules.TRANSPARENCY
        gpai_provider           bool   (develops a general-purpose AI model and places it on the market)
        gpai_systemic           bool   (that model has systemic risk, e.g. > 10^25 FLOPs of training compute)
        personal_data           bool
        public_service          bool   (deployer is a public body or a private body providing public services)
        workplace_use           bool   (used on employees)
        automated_decisions     bool   (makes decisions about people without meaningful human review)
    """
    role = answers.get("role", "deployer")
    prohibited = [p for p in answers.get("prohibited", []) if p in R.PROHIBITED_PRACTICES]
    annex_iii = [a for a in answers.get("annex_iii", []) if a in R.ANNEX_III]
    art6_3 = [c for c in answers.get("art6_3_conditions", []) if c in R.ART_6_3_CONDITIONS]
    transparency = [t for t in answers.get("transparency", []) if t in R.TRANSPARENCY]
    profiling = bool(answers.get("profiling", False))
    personal_data = bool(answers.get("personal_data", False))

    # ------------------------------------------------------------------ 1. scope
    if not answers.get("is_ai_system", True):
        a = Assessment(tier="Out of scope", priority=R.TIER_PRIORITY["Out of scope"])
        a.reasoning.append(
            "Not an AI system under Art. 3(1): it does not infer from its inputs how to generate "
            "outputs such as predictions, content, recommendations or decisions."
        )
        a.warnings.append("Re-check if the system is updated with machine-learning or LLM features.")
        return a

    if answers.get("excluded_scope", False):
        a = Assessment(tier="Out of scope", priority=R.TIER_PRIORITY["Out of scope"])
        a.reasoning.append(
            "Excluded under Art. 2 (exclusively military/defence/national security, scientific research "
            "before market, or purely personal non-professional use)."
        )
        a.warnings.append("The exclusion ends as soon as the system is used for any other purpose.")
        return a

    # ------------------------------------------------------------------ 2. prohibited
    if prohibited:
        a = Assessment(tier="Prohibited", priority=R.TIER_PRIORITY["Prohibited"])
        for key in prohibited:
            p = R.PROHIBITED_PRACTICES[key]
            a.reasoning.append(f"{p['article']}: {p['label']}.")
            a.obligations.append(Obligation(
                article=p["article"],
                text="Do not place on the market, put into service or use this AI practice. Stop use and decommission.",
                who="all",
                applies_from=p["from"],
            ))
        a.deadline = min(R.PROHIBITED_PRACTICES[k]["from"] for k in prohibited)
        a.warnings.append("Fines for prohibited practices reach up to EUR 35 million or 7% of worldwide annual turnover (Art. 99).")
        a.iso_controls = _iso_controls("Prohibited", role, personal_data)
        _add_gdpr(a, personal_data, high_risk=True, profiling=profiling,
                  automated=answers.get("automated_decisions", False))
        return a

    # ------------------------------------------------------------------ 3. high-risk
    reasoning: list[str] = []
    high_risk_dates: list[str] = []

    if answers.get("annex_i_product", False):
        reasoning.append(
            "Art. 6(1): safety component of (or itself) a product covered by EU product-safety law in Annex I "
            "that needs third-party conformity assessment."
        )
        high_risk_dates.append(R.DATES["high_risk_annex_i"])

    annex_iii_high = False
    if annex_iii:
        refs = "; ".join(f"{R.ANNEX_III[k]['ref']} ({R.ANNEX_III[k]['label'].split(':')[0]})" for k in annex_iii)
        if art6_3 and not profiling:
            reasoning.append(
                f"Listed in {refs}, but the Art. 6(3) exception applies: "
                + "; ".join(R.ART_6_3_CONDITIONS[c].lower() for c in art6_3)
                + ". It does not profile people, so it is not high-risk."
            )
        else:
            annex_iii_high = True
            if art6_3 and profiling:
                reasoning.append(
                    f"Art. 6(2) + {refs}. The Art. 6(3) exception cannot be used because the system profiles people."
                )
            else:
                reasoning.append(f"Art. 6(2) + {refs}.")
            high_risk_dates.append(R.DATES["high_risk_annex_iii"])

    is_high_risk = bool(high_risk_dates)

    tier = "High-risk" if is_high_risk else ("Limited risk" if transparency else "Minimal risk")
    a = Assessment(tier=tier, priority=R.TIER_PRIORITY[tier])
    a.reasoning.extend(reasoning)

    if annex_iii and art6_3 and not profiling:
        a.warnings.append(
            "Art. 6(4): the provider must document why the system is not high-risk before placing it on the "
            "market, and still register it in the EU database (Art. 49(2))."
        )

    if is_high_risk:
        start = min(high_risk_dates)
        for art, text in R.HIGH_RISK_PROVIDER_OBLIGATIONS:
            _assign(a, role, Obligation(art, text, "provider", start))
        for art, text in R.HIGH_RISK_DEPLOYER_OBLIGATIONS:
            _assign(a, role, Obligation(art, text, "deployer", start))

        if answers.get("workplace_use", False):
            _assign(a, role, Obligation(
                "Art. 26(7)",
                "Inform workers' representatives (Betriebsrat) and affected workers before using the system at the workplace",
                "deployer", start))

        fria_areas = [k for k in annex_iii if k in R.FRIA_AREAS]
        if annex_iii_high and (answers.get("public_service", False) or fria_areas):
            _assign(a, role, Obligation(
                "Art. 27",
                "Carry out a Fundamental Rights Impact Assessment (FRIA) before first use",
                "deployer", start))

        if "biometrics" in annex_iii:
            a.warnings.append("Remote biometric identification normally needs third-party conformity assessment by a notified body.")

    # ------------------------------------------------------------------ 4. transparency
    for key in transparency:
        t = R.TRANSPARENCY[key]
        a.reasoning.append(f"{t['article']}: {t['label'].lower()}.")
        _assign(a, role, Obligation(t["article"], t["obligation"], t["who"], R.DATES["transparency"]))

    if not is_high_risk and not transparency:
        a.reasoning.append("No prohibited practice, no high-risk use case and no transparency trigger: minimal risk.")

    # ------------------------------------------------------------------ 5. GPAI models
    if answers.get("gpai_provider", False):
        a.reasoning.append("The organisation provides a general-purpose AI model (Art. 53).")
        for art, text in R.GPAI_OBLIGATIONS:
            a.obligations.append(Obligation(art, text, "provider", R.DATES["gpai"]))
        if answers.get("gpai_systemic", False):
            a.reasoning.append("The model is presumed to have systemic risk (Art. 51, e.g. more than 10^25 FLOPs of training compute).")
            for art, text in R.GPAI_SYSTEMIC_OBLIGATIONS:
                a.obligations.append(Obligation(art, text, "provider", R.DATES["gpai"]))
        a.warnings.append("GPAI models placed on the market before 2 Aug 2025 have until 2 Aug 2027 to comply.")

    # ------------------------------------------------------------------ 6. baseline
    a.obligations.append(Obligation(
        "Art. 4",
        "Take measures to support the AI literacy of staff and others who operate or use the system",
        "all", R.DATES["ai_literacy"]))

    _add_gdpr(a, personal_data, high_risk=is_high_risk, profiling=profiling,
              automated=answers.get("automated_decisions", False))

    a.iso_controls = _iso_controls(tier, role, personal_data, has_transparency=bool(transparency))
    a.deadline = _next_deadline(a.obligations)
    return a


# ---------------------------------------------------------------------- helpers
def _assign(a: Assessment, role: str, ob: Obligation) -> None:
    """Put an obligation in the organisation's own list, or in 'check with the other party'."""
    if _role_covers(role, ob.who):
        a.obligations.append(ob)
    else:
        a.vendor_checks.append(ob)


def _add_gdpr(a: Assessment, personal_data: bool, high_risk: bool, profiling: bool, automated: bool) -> None:
    if not personal_data:
        return
    a.gdpr_notes.append("Processes personal data: document the legal basis (Art. 6 GDPR) and add it to the record of processing (Art. 30 GDPR).")
    if high_risk or profiling:
        a.gdpr_notes.append("A Data Protection Impact Assessment is likely required (Art. 35 GDPR). Deployers can reuse the provider's Art. 13 AI Act information (Art. 26(9) AI Act).")
    if automated:
        a.gdpr_notes.append("Decisions with legal or similarly significant effects without human involvement: check Art. 22 GDPR (right to human intervention).")
    a.gdpr_notes.append("Inform data subjects about the AI processing (Art. 13-14 GDPR).")


def _iso_controls(tier: str, role: str, personal_data: bool, has_transparency: bool = False) -> list[str]:
    keys = ["A.2", "A.3", "A.4", "A.6", "A.9"]
    clauses: list[str] = ["6.1.2", "8.2"]
    if tier in ("High-risk", "Prohibited"):
        keys += ["A.5", "A.7", "A.8"]
        clauses += ["6.1.4", "8.4", "9.2"]
    if has_transparency and "A.8" not in keys:
        keys.append("A.8")
    if personal_data and "A.7" not in keys:
        keys.append("A.7")
    if role in ("deployer", "both"):
        keys.append("A.10")
    keys = sorted(set(keys), key=lambda k: int(k.split(".")[1]))
    out = [f"{k} {R.ISO_42001_ANNEX_A[k]}" for k in keys]
    out += [f"Clause {c} {R.ISO_42001_CLAUSES[c]}" for c in clauses]
    return out


def _next_deadline(obligations: list[Obligation]) -> str | None:
    """The latest application date among this system's obligations = the date by which everything must be in place."""
    dates = [o.applies_from for o in obligations]
    return max(dates) if dates else None
