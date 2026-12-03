"""Unit tests for the classification engine: one test per legal rule."""

import json
from pathlib import Path

import pytest

from classifier import classify
from classifier.report import register_report, register_table


def base(**overrides):
    answers = {"role": "deployer", "is_ai_system": True}
    answers.update(overrides)
    return answers


def articles(items):
    return {o.article for o in items}


# --- Scope -----------------------------------------------------------------
def test_rule_based_software_is_out_of_scope():
    a = classify(base(is_ai_system=False))
    assert a.tier == "Out of scope"
    assert a.obligations == []


def test_military_use_is_excluded():
    assert classify(base(excluded_scope=True)).tier == "Out of scope"


# --- Prohibited ------------------------------------------------------------
def test_emotion_recognition_at_work_is_prohibited():
    a = classify(base(prohibited=["emotion_work_education"], annex_iii=["biometrics"]))
    assert a.tier == "Prohibited"
    assert a.deadline == "2025-02-02"


def test_prohibition_beats_high_risk():
    a = classify(base(prohibited=["social_scoring"], annex_iii=["employment"]))
    assert a.tier == "Prohibited"


def test_new_omnibus_prohibition_date():
    a = classify(base(prohibited=["intimate_deepfakes_csam"]))
    assert a.deadline == "2026-12-02"


# --- High-risk ---------------------------------------------------------------
def test_cv_screening_is_high_risk_annex_iii():
    a = classify(base(annex_iii=["employment"], profiling=True, personal_data=True))
    assert a.tier == "High-risk"
    assert a.deadline == "2027-12-02"
    assert "Art. 26(2)" in articles(a.obligations)          # deployer: human oversight
    assert "Art. 9" in articles(a.vendor_checks)            # provider duty -> check with vendor
    assert any("Art. 35 GDPR" in n for n in a.gdpr_notes)


def test_annex_i_product_uses_2028_date():
    a = classify(base(role="provider", annex_i_product=True))
    assert a.tier == "High-risk"
    assert a.deadline == "2028-08-02"


def test_art_6_3_exception_without_profiling():
    a = classify(base(role="provider", annex_iii=["employment"], art6_3_conditions=["narrow_procedural"]))
    assert a.tier == "Minimal risk"
    assert any("Art. 6(4)" in w for w in a.warnings)


def test_art_6_3_exception_blocked_by_profiling():
    a = classify(base(annex_iii=["employment"], art6_3_conditions=["preparatory"], profiling=True))
    assert a.tier == "High-risk"


def test_credit_scoring_triggers_fria_for_private_deployer():
    a = classify(base(annex_iii=["credit_scoring"]))
    assert "Art. 27" in articles(a.obligations)


def test_workplace_use_requires_informing_workers():
    a = classify(base(annex_iii=["employment"], workplace_use=True))
    assert "Art. 26(7)" in articles(a.obligations)


def test_provider_gets_provider_duties_only():
    a = classify(base(role="provider", annex_iii=["education"]))
    assert "Art. 43" in articles(a.obligations)
    assert "Art. 26(1)" in articles(a.vendor_checks)


def test_both_roles_get_everything():
    a = classify(base(role="both", annex_iii=["education"]))
    assert a.vendor_checks == []
    assert {"Art. 9", "Art. 26(1)"} <= articles(a.obligations)


# --- Transparency ------------------------------------------------------------
def test_chatbot_is_limited_risk():
    a = classify(base(role="provider", transparency=["interacts_with_people"]))
    assert a.tier == "Limited risk"
    assert "Art. 50(1)" in articles(a.obligations)
    assert a.deadline == "2026-08-02"


def test_deployer_of_copilot_checks_vendor_for_provider_duties():
    a = classify(base(transparency=["interacts_with_people", "synthetic_content"]))
    assert {"Art. 50(1)", "Art. 50(2)"} <= articles(a.vendor_checks)


# --- GPAI, baseline ----------------------------------------------------------
def test_gpai_systemic_risk_obligations():
    a = classify(base(role="provider", gpai_provider=True, gpai_systemic=True))
    assert {"Art. 53(1)(a)", "Art. 55(1)(a)"} <= articles(a.obligations)


@pytest.mark.parametrize("answers", [base(), base(transparency=["deepfakes"]), base(annex_iii=["migration"])])
def test_every_in_scope_system_gets_ai_literacy(answers):
    assert "Art. 4" in articles(classify(answers).obligations)


def test_iso_controls_include_third_party_for_deployers():
    a = classify(base())
    assert any(c.startswith("A.10") for c in a.iso_controls)


# --- Sample register ---------------------------------------------------------
def test_sample_register_classifies_as_expected():
    data = json.loads((Path(__file__).parents[1] / "data" / "sample_register.json").read_text())
    tiers = {r["AI system"]: r["Risk tier"] for r in register_table(data)}
    assert tiers["MoodSense Office Camera"] == "Prohibited"
    assert tiers["TalentRank CV Screening"] == "High-risk"
    assert tiers["Microsoft 365 Copilot"] == "Limited risk"
    assert tiers["Application Document Sorter"] == "Minimal risk"
    assert tiers["Travel Expense Rules Macro"] == "Out of scope"
    assert "# AI System Register" in register_report(data)
