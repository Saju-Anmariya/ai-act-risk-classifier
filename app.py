"""
AI System Register & EU AI Act Risk Classifier
Run with:  streamlit run app.py
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

from classifier import classify
from classifier import rules as R
from classifier.report import DISCLAIMER, register_report, register_table, system_report

BASE = Path(__file__).parent
REGISTER_PATH = BASE / "data" / "register.json"
SAMPLE_PATH = BASE / "data" / "sample_register.json"

PAGES = ["Dashboard", "Assess an AI system", "AI system register", "Reports & export", "How it works"]

TIER_COLOURS = {
    "Prohibited": "#b42318",
    "High-risk": "#d9480f",
    "Limited risk": "#c99700",
    "Minimal risk": "#2b8a3e",
    "Out of scope": "#868e96",
}

# Default values of the assessment form (keys are Streamlit widget keys)
FORM_DEFAULTS = {
    "f_name": "", "f_owner": "", "f_vendor": "", "f_description": "",
    "f_role": "deployer", "f_is_ai_system": True, "f_excluded_scope": False,
    "f_prohibited": [], "f_annex_i_product": False, "f_annex_iii": [],
    "f_art6_3_conditions": [], "f_profiling": False, "f_transparency": [],
    "f_gpai_provider": False, "f_gpai_systemic": False, "f_personal_data": False,
    "f_public_service": False, "f_workplace_use": False, "f_automated_decisions": False,
}
ANSWER_KEYS = [k[2:] for k in FORM_DEFAULTS if k not in ("f_name", "f_owner", "f_vendor", "f_description")]

st.set_page_config(page_title="AI Act Risk Classifier", page_icon="⚖️", layout="wide")


# --------------------------------------------------------------------------- storage
def load_register() -> list[dict]:
    path = REGISTER_PATH if REGISTER_PATH.exists() else SAMPLE_PATH
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []


def save_register(register: list[dict]) -> None:
    REGISTER_PATH.parent.mkdir(parents=True, exist_ok=True)
    REGISTER_PATH.write_text(json.dumps(register, indent=2, ensure_ascii=False), encoding="utf-8")


if "register" not in st.session_state:
    st.session_state.register = load_register()
for key, value in FORM_DEFAULTS.items():
    st.session_state.setdefault(key, value)
st.session_state.setdefault("page", PAGES[0])
st.session_state.setdefault("editing", None)


# --------------------------------------------------------------------------- callbacks
def start_edit(name: str) -> None:
    """Load a system from the register into the form and jump to the assessment page."""
    system = next(s for s in st.session_state.register if s["name"] == name)
    st.session_state.f_name = system["name"]
    st.session_state.f_owner = system.get("owner", "")
    st.session_state.f_vendor = system.get("vendor", "")
    st.session_state.f_description = system.get("description", "")
    for k in ANSWER_KEYS:
        st.session_state[f"f_{k}"] = system["answers"].get(k, FORM_DEFAULTS[f"f_{k}"])
    st.session_state.editing = name
    st.session_state.page = "Assess an AI system"


def reset_form() -> None:
    for key, value in FORM_DEFAULTS.items():
        st.session_state[key] = value
    st.session_state.editing = None


def delete_system(name: str) -> None:
    st.session_state.register = [s for s in st.session_state.register if s["name"] != name]
    save_register(st.session_state.register)


def tier_badge(tier: str) -> str:
    colour = TIER_COLOURS.get(tier, "#868e96")
    return (f"<span style='background:{colour};color:white;padding:4px 12px;border-radius:12px;"
            f"font-weight:600'>{tier}</span>")


# --------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.title("⚖️ AI Act Classifier")
    st.radio("Navigate", PAGES, key="page")
    st.divider()
    st.caption(f"{len(st.session_state.register)} AI systems in the register")
    st.caption("Based on Regulation (EU) 2024/1689, as amended by the Digital Omnibus on AI (EU) 2026/1744.")

page = st.session_state.page
register = st.session_state.register


# =========================================================================== Dashboard
if page == "Dashboard":
    st.title("AI governance dashboard")
    st.caption("Inventory of AI systems, risk tiers under the EU AI Act, and what is due when.")

    if not register:
        st.info("The register is empty. Add a system on **Assess an AI system** or load the sample data under **Reports & export**.")
    else:
        df = pd.DataFrame(register_table(register))
        cols = st.columns(len(R.TIER_ORDER))
        for col, tier in zip(cols, R.TIER_ORDER):
            col.metric(tier, int((df["Risk tier"] == tier).sum()))

        left, right = st.columns([1, 1])
        with left:
            st.subheader("Systems per risk tier")
            counts = df["Risk tier"].value_counts().reindex(R.TIER_ORDER, fill_value=0)
            st.bar_chart(counts, color="#d9480f", horizontal=True)
        with right:
            st.subheader("Upcoming deadlines")
            due = df[df["Fully compliant by"] != ""].sort_values("Fully compliant by")
            st.dataframe(due[["AI system", "Risk tier", "Fully compliant by"]], hide_index=True)

        st.subheader("Register overview")
        tiers = st.multiselect("Filter by risk tier", R.TIER_ORDER, default=R.TIER_ORDER)
        view = df[df["Risk tier"].isin(tiers)].copy()
        view["_order"] = view["Risk tier"].map(R.TIER_ORDER.index)
        view = view.sort_values("_order").drop(columns="_order")
        st.dataframe(view, hide_index=True)

        if (df["Risk tier"] == "Prohibited").any():
            st.error("At least one system uses a **prohibited practice** (Art. 5). It must be stopped.")


# =========================================================================== Assess
elif page == "Assess an AI system":
    st.title("Assess an AI system")
    if st.session_state.editing:
        st.info(f"Editing **{st.session_state.editing}**. Saving will overwrite it.")

    form_col, result_col = st.columns([3, 2], gap="large")

    with form_col:
        st.subheader("1 · Basic information")
        st.text_input("Name of the AI system", key="f_name", placeholder="e.g. Microsoft 365 Copilot")
        c1, c2 = st.columns(2)
        c1.text_input("Business owner", key="f_owner", placeholder="e.g. HR Recruiting")
        c2.text_input("Vendor / provider", key="f_vendor", placeholder="e.g. Microsoft, or Built in-house")
        st.text_area("What is it used for?", key="f_description", height=80)
        st.radio(
            "Our role (Art. 3)", ["deployer", "provider", "both"], key="f_role", horizontal=True,
            help="Provider = we develop it or put it on the market under our name. Deployer = we use a system someone else built.",
        )

        st.subheader("2 · Scope")
        st.toggle(
            "It is an AI system (it infers from inputs how to produce predictions, content, recommendations or decisions)",
            key="f_is_ai_system",
            help="Fixed if-then rules written entirely by people are not AI systems under Art. 3(1).",
        )
        st.toggle("Used only for military/defence/national security, pre-market research, or personal use (Art. 2)",
                  key="f_excluded_scope")

        st.subheader("3 · Prohibited practices (Art. 5)")
        st.multiselect("Does the system do any of the following?", list(R.PROHIBITED_PRACTICES),
                       format_func=lambda k: R.PROHIBITED_PRACTICES[k]["label"], key="f_prohibited")

        st.subheader("4 · High-risk (Art. 6)")
        st.toggle("It is a safety component of a product under EU product-safety law (Annex I: machinery, medical devices, toys, lifts, vehicles ...)",
                  key="f_annex_i_product")
        st.multiselect("Is it used in any of these areas? (Annex III)", list(R.ANNEX_III),
                       format_func=lambda k: R.ANNEX_III[k]["label"], key="f_annex_iii")
        if st.session_state.f_annex_iii:
            st.toggle("It profiles people (automated evaluation of personal aspects such as performance, behaviour, reliability)",
                      key="f_profiling")
            st.multiselect("Does it ONLY do one of these? (Art. 6(3) exception)", list(R.ART_6_3_CONDITIONS),
                           format_func=lambda k: R.ART_6_3_CONDITIONS[k], key="f_art6_3_conditions")
            c1, c2 = st.columns(2)
            c1.toggle("We are a public body or provide public services", key="f_public_service")
            c2.toggle("Used on our own employees", key="f_workplace_use")

        st.subheader("5 · Transparency (Art. 50)")
        st.multiselect("Does the system ...", list(R.TRANSPARENCY),
                       format_func=lambda k: R.TRANSPARENCY[k]["label"], key="f_transparency")

        st.subheader("6 · General-purpose AI models")
        st.toggle("We develop a general-purpose AI model (e.g. our own LLM) and make it available to others",
                  key="f_gpai_provider")
        if st.session_state.f_gpai_provider:
            st.toggle("The model has systemic risk (e.g. trained with more than 10^25 FLOPs)", key="f_gpai_systemic")

        st.subheader("7 · Data protection")
        c1, c2 = st.columns(2)
        c1.toggle("Processes personal data", key="f_personal_data")
        c2.toggle("Makes decisions about people without human review", key="f_automated_decisions")

    answers = {k: st.session_state[f"f_{k}"] for k in ANSWER_KEYS}
    result = classify(answers)

    with result_col:
        st.subheader("Result")
        st.markdown(tier_badge(result.tier), unsafe_allow_html=True)
        st.write("")
        st.markdown(f"**Priority:** {result.priority}  \n**Fully compliant by:** {result.deadline or '-'}")

        st.markdown("**Why**")
        for r in result.reasoning:
            st.markdown(f"- {r}")

        if result.obligations:
            with st.expander(f"Our obligations ({len(result.obligations)})", expanded=True):
                for o in result.obligations:
                    st.markdown(f"- **{o.article}** {o.text} _(from {o.applies_from})_")
        if result.vendor_checks:
            with st.expander(f"Check with the vendor/provider ({len(result.vendor_checks)})"):
                for o in result.vendor_checks:
                    st.markdown(f"- **{o.article}** {o.text}")
        if result.gdpr_notes:
            with st.expander("GDPR"):
                for n in result.gdpr_notes:
                    st.markdown(f"- {n}")
        if result.iso_controls:
            with st.expander("ISO/IEC 42001 controls"):
                for c in result.iso_controls:
                    st.markdown(f"- {c}")
        for w in result.warnings:
            st.warning(w)

        st.divider()
        name = st.session_state.f_name.strip()
        b1, b2 = st.columns(2)
        if b1.button("💾 Save to register", type="primary", disabled=not name):
            entry = {
                "name": name,
                "owner": st.session_state.f_owner.strip(),
                "vendor": st.session_state.f_vendor.strip(),
                "description": st.session_state.f_description.strip(),
                "answers": answers,
            }
            old = st.session_state.editing or name
            st.session_state.register = [s for s in register if s["name"] not in (old, name)] + [entry]
            save_register(st.session_state.register)
            st.session_state.editing = name
            st.success(f"Saved **{name}** as {result.tier}.")
        b2.button("Clear form", on_click=reset_form)
        if not name:
            st.caption("Enter a name to save.")


# =========================================================================== Register
elif page == "AI system register":
    st.title("AI system register")
    if not register:
        st.info("No systems yet.")
    else:
        names = [s["name"] for s in register]
        selected = st.selectbox("Choose an AI system", names)
        c1, c2, _ = st.columns([1, 1, 4])
        c1.button("✏️ Edit", on_click=start_edit, args=(selected,))
        c2.button("🗑️ Delete", on_click=delete_system, args=(selected,))
        system = next(s for s in register if s["name"] == selected)
        st.markdown(tier_badge(classify(system["answers"]).tier), unsafe_allow_html=True)
        st.markdown(system_report(system))


# =========================================================================== Reports
elif page == "Reports & export":
    st.title("Reports & export")
    org = st.text_input("Organisation name for the report", value="Muster IT GmbH")

    if register:
        st.download_button("📄 Download full report (Markdown)", register_report(register, org),
                           file_name="ai_system_register_report.md", mime="text/markdown")
        st.download_button("📊 Download register table (CSV)",
                           pd.DataFrame(register_table(register)).to_csv(index=False).encode("utf-8"),
                           file_name="ai_system_register.csv", mime="text/csv")
        st.download_button("🗂️ Download register data (JSON)",
                           json.dumps(register, indent=2, ensure_ascii=False),
                           file_name="ai_system_register.json", mime="application/json")
        with st.expander("Preview report"):
            st.markdown(register_report(register, org))

    st.divider()
    st.subheader("Import")
    uploaded = st.file_uploader("Load a register (JSON exported from this app)", type="json")
    if uploaded is not None and st.button("Import and replace current register"):
        try:
            data = json.loads(uploaded.read())
            assert isinstance(data, list) and all("name" in s and "answers" in s for s in data)
            st.session_state.register = data
            save_register(data)
            st.success(f"Imported {len(data)} systems.")
        except (json.JSONDecodeError, AssertionError):
            st.error("This file is not a valid register export.")

    if st.button("Reset to sample data"):
        st.session_state.register = json.loads(SAMPLE_PATH.read_text(encoding="utf-8"))
        save_register(st.session_state.register)
        st.success("Sample register loaded.")


# =========================================================================== Method
elif page == "How it works":
    st.title("How the classification works")
    st.markdown(
        """
The engine asks the questions a compliance analyst would ask, in this order:

| Step | Question | Legal basis | Result if yes |
|---|---|---|---|
| 1 | Is it an AI system, and in scope? | Art. 2, Art. 3(1) | otherwise **Out of scope** |
| 2 | Does it use a prohibited practice? | Art. 5 | **Prohibited** - stop use |
| 3 | Is it a safety component of an Annex I product, or used in an Annex III area? | Art. 6(1), 6(2) | **High-risk** - unless the Art. 6(3) exception applies and it does not profile people |
| 4 | Does it interact with people or generate content? | Art. 50 | **Limited risk** - transparency duties |
| 5 | Do we provide a general-purpose AI model? | Art. 53, 55 | extra model-level duties |
| 6 | Everyone in scope | Art. 4, GDPR | AI literacy measures, data protection checks |

Obligations are split by **role**: duties for our role go to *Our obligations*; duties of the other
party (for example the vendor, when we are only a deployer) go to *Check with the vendor/provider*,
so they can be covered in the contract.

Each result is mapped to **ISO/IEC 42001** Annex A controls, so the register can feed an AI management system.

### Key dates (after the Digital Omnibus on AI)
"""
    )
    st.table(pd.DataFrame([
        ("Prohibited practices, AI literacy", "2 Feb 2025"),
        ("General-purpose AI model obligations", "2 Aug 2025"),
        ("Transparency obligations (Art. 50)", "2 Aug 2026"),
        ("New ban on intimate deepfakes / CSAM; content marking for systems already on the market", "2 Dec 2026"),
        ("High-risk systems in Annex III", "2 Dec 2027"),
        ("High-risk systems in Annex I products", "2 Aug 2028"),
    ], columns=["Obligation", "Applies from"]))
    st.caption(DISCLAIMER)
