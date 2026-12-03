# ⚖️ AI System Register & EU AI Act Risk Classifier

A small governance tool for companies that use AI. It keeps an **inventory of AI systems**, classifies each
one under the **EU AI Act**, lists the **obligations and deadlines** that follow from the result, and maps
them to **ISO/IEC 42001** controls and **GDPR** checks.

Built with Python and Streamlit. The rules follow Regulation (EU) 2024/1689 as amended by the
**Digital Omnibus on AI, Regulation (EU) 2026/1744** (in force since 27 July 2026).

> **Why this project?** The first step of any AI governance programme is knowing which AI systems a company
> uses and how risky they are. Every other step depends on that answer: impact assessments, policies,
> training and vendor contracts. This tool turns the legal text into a guided questionnaire that people
> outside the legal team can answer.

---

## Features

- **Guided assessment:** about 15 plain-language questions. The risk tier updates live as you answer.
- **Five outcomes:** Prohibited · High-risk · Limited risk · Minimal risk · Out of scope.
- **Reasoning with article references:** every result explains *why*, for example "Art. 6(2) + Annex III, point 4 (Employment)".
- **Role-aware obligations:**
  - Duties for your role (provider or deployer) go under *Our obligations*.
  - Duties of the other party go under *Check with the vendor/provider*, ready to use in contract reviews.
- **Up-to-date deadlines:** uses the post-Omnibus dates, for example 2 Dec 2027 for Annex III high-risk systems.
- **Covers the special cases:**
  - Art. 6(3) exception, which never applies when the system profiles people
  - Fundamental Rights Impact Assessment trigger (Art. 27)
  - Informing workers before workplace use (Art. 26(7))
  - General-purpose AI model duties (Art. 53 and 55)
  - The new Omnibus ban on non-consensual intimate deepfakes
- **ISO/IEC 42001 mapping:** lists the Annex A controls and clauses to apply for each system.
- **GDPR flags:** legal basis, DPIA (Art. 35), automated decisions (Art. 22).
- **Dashboard:** systems per risk tier, upcoming deadlines, and a filterable register.
- **Export:** full Markdown report, CSV table, JSON (re-importable).
- **21 unit tests**, one or more per legal rule.

## Quick start (macOS / Linux)

```bash
git clone https://github.com/<your-username>/ai-act-risk-classifier.git
cd ai-act-risk-classifier
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

The app opens at http://localhost:8501 with a **sample register** of 8 systems for the fictional
*Muster IT GmbH*: Microsoft 365 Copilot, a CV-screening tool, a customer chatbot, an emotion-recognition
camera and more.

Run the tests:

```bash
python -m pytest -q
```

## Sample results

| AI system | Our role | Risk tier | Why |
|---|---|---|---|
| MoodSense Office Camera | deployer | **Prohibited** | Emotion recognition at the workplace, Art. 5(1)(f) |
| TalentRank CV Screening | deployer | **High-risk** | Annex III point 4, employment; profiles candidates |
| Microsoft 365 Copilot | deployer | **Limited risk** | Art. 50: chat interface and generated content. Provider duties go to the vendor checklist |
| Customer Support Chatbot | provider | **Limited risk** | Art. 50(1): must tell users they are talking to AI |
| Application Document Sorter | provider | **Minimal risk** | Annex III area, but the Art. 6(3) "narrow procedural task" exception applies. Must be documented and registered |
| Machine Failure Predictor | provider | **Minimal risk** | No Annex III use, no personal data |
| Travel Expense Rules Macro | provider | **Out of scope** | Fixed if-then rules: not an AI system under Art. 3(1) |

See the full generated report in [`docs/sample_report.md`](docs/sample_report.md).

## Policy and training pack

The register is one part of an AI governance setup. This repo also includes:

- [AI Usage Policy – Microsoft 365 Copilot](docs/AI-Usage-Policy-Copilot.pdf): approved tools, data classes, rules and roles. Each rule cites the EU AI Act or GDPR article it comes from.
- [Using Copilot Safely – employee training](docs/Copilot-Training.pdf): a 10-slide AI literacy training (EU AI Act Art. 4), with speaker notes.

The policy tells staff to submit every new AI tool to the AI system register, which is the classifier in this repo.

## How the classification works

```
               ┌──────────────────────────┐
               │ AI system? In scope?     │──no──▶ Out of scope
               │ Art. 2, Art. 3(1)        │
               └────────────┬─────────────┘
                            ▼
               ┌──────────────────────────┐
               │ Prohibited practice?     │──yes─▶ PROHIBITED (stop use)
               │ Art. 5                   │
               └────────────┬─────────────┘
                            ▼
               ┌──────────────────────────┐
               │ Annex I product, or      │──yes─▶ HIGH-RISK
               │ Annex III use case?      │        (unless Art. 6(3) applies
               │ Art. 6(1), 6(2)          │         and there is no profiling)
               └────────────┬─────────────┘
                            ▼
               ┌──────────────────────────┐
               │ Talks to people or makes │──yes─▶ LIMITED RISK
               │ synthetic content?       │        (transparency duties)
               │ Art. 50                  │
               └────────────┬─────────────┘
                            ▼
                       MINIMAL RISK

  For every system in scope, the tool also adds:
  Art. 4 AI literacy · GDPR checks · ISO/IEC 42001 controls · GPAI duties if relevant
```

### Key dates used

| Obligation | Applies from |
|---|---|
| Prohibited practices, AI literacy | 2 Feb 2025 |
| General-purpose AI model obligations | 2 Aug 2025 |
| Transparency obligations (Art. 50) | 2 Aug 2026 |
| Ban on non-consensual intimate deepfakes / CSAM; content marking for systems already on the market | 2 Dec 2026 |
| High-risk systems, Annex III | 2 Dec 2027 |
| High-risk systems, Annex I products | 2 Aug 2028 |

## Project structure

```
ai-act-risk-classifier/
├── app.py                    # Streamlit user interface
├── classifier/
│   ├── rules.py              # All legal content: articles, Annex III areas, obligations, dates, ISO 42001
│   ├── engine.py             # Classification logic (pure Python, no UI)
│   └── report.py             # Markdown report and table export
├── data/sample_register.json # Example inventory (8 systems)
├── docs/sample_report.md     # Generated example report
└── tests/test_engine.py      # 21 unit tests
```

The legal rules (`rules.py`) are kept separate from the logic (`engine.py`). When the law changes again,
only one file needs to be updated, and the change can be reviewed by someone who does not read Python.

## Limitations

- This is a **screening tool**, not a legal opinion. Borderline cases need legal review. Examples:
  whether something counts as an "AI system", or whether the Art. 6(3) exception really applies.
- Annex III areas are summarised. The full legal wording has more detail and some exceptions.
- Sector-specific rules (finance, medical devices, machinery) are only covered through the Annex I question.
- Data is stored locally in `data/register.json`. There are no user accounts and no audit trail.

## Roadmap

- [ ] AI system impact assessment module based on ISO/IEC 42005
- [ ] AI Act ↔ ISO/IEC 42001 ↔ GDPR crosswalk with gap analysis
- [ ] Review reminders and change history per system
- [ ] German user interface

## Legal basis

- [Regulation (EU) 2024/1689, Artificial Intelligence Act](https://eur-lex.europa.eu/eli/reg/2024/1689/oj)
- Regulation (EU) 2026/1744, Digital Omnibus on AI (OJ, 24 July 2026)
- ISO/IEC 42001:2023, Artificial intelligence management system
- Regulation (EU) 2016/679, GDPR

---

*Disclaimer: Educational project. It is not legal advice.*
