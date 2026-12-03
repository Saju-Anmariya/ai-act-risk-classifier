"""
Rule catalogue for the EU AI Act risk classifier.

Everything the engine needs to know about the law lives in this file, so the
rules can be reviewed (and updated) without touching any logic.

Legal basis:
- Regulation (EU) 2024/1689 (AI Act)
- as amended by Regulation (EU) 2026/1744 ("Digital Omnibus on AI"),
  published in the Official Journal on 24 July 2026, in force 27 July 2026.

This is a simplified, educational model of the law - not legal advice.
"""

# ---------------------------------------------------------------------------
# Key application dates (after the Digital Omnibus on AI)
# ---------------------------------------------------------------------------
DATES = {
    "prohibitions": "2025-02-02",
    "prohibition_intimate_deepfakes": "2026-12-02",
    "ai_literacy": "2025-02-02",
    "gpai": "2025-08-02",
    "transparency": "2026-08-02",
    "transparency_marking_legacy": "2026-12-02",
    "high_risk_annex_iii": "2027-12-02",
    "high_risk_annex_i": "2028-08-02",
}

# ---------------------------------------------------------------------------
# Article 5 - prohibited AI practices
# ---------------------------------------------------------------------------
PROHIBITED_PRACTICES = {
    "manipulation": {
        "label": "Uses subliminal, manipulative or deceptive techniques that distort behaviour and cause significant harm",
        "article": "Art. 5(1)(a)",
        "from": DATES["prohibitions"],
    },
    "exploit_vulnerability": {
        "label": "Exploits vulnerabilities due to age, disability or social/economic situation, causing significant harm",
        "article": "Art. 5(1)(b)",
        "from": DATES["prohibitions"],
    },
    "social_scoring": {
        "label": "Social scoring that leads to unjustified or disproportionate detrimental treatment",
        "article": "Art. 5(1)(c)",
        "from": DATES["prohibitions"],
    },
    "crime_prediction": {
        "label": "Predicts the risk of a person committing a crime based solely on profiling or personality traits",
        "article": "Art. 5(1)(d)",
        "from": DATES["prohibitions"],
    },
    "face_scraping": {
        "label": "Builds facial recognition databases through untargeted scraping of images from the internet or CCTV",
        "article": "Art. 5(1)(e)",
        "from": DATES["prohibitions"],
    },
    "emotion_work_education": {
        "label": "Infers emotions of people at the workplace or in education (except for medical or safety reasons)",
        "article": "Art. 5(1)(f)",
        "from": DATES["prohibitions"],
    },
    "biometric_categorisation_sensitive": {
        "label": "Biometric categorisation to infer race, political opinions, trade union membership, religion or sexual orientation",
        "article": "Art. 5(1)(g)",
        "from": DATES["prohibitions"],
    },
    "realtime_rbi_law_enforcement": {
        "label": "Real-time remote biometric identification in public spaces for law enforcement (outside the narrow exceptions)",
        "article": "Art. 5(1)(h)",
        "from": DATES["prohibitions"],
    },
    "intimate_deepfakes_csam": {
        "label": "Generates non-consensual intimate images of real people or child sexual abuse material ('nudifier' apps)",
        "article": "Art. 5 (added by the Digital Omnibus on AI)",
        "from": DATES["prohibition_intimate_deepfakes"],
    },
}

# ---------------------------------------------------------------------------
# Annex III - high-risk use cases (Art. 6(2))
# ---------------------------------------------------------------------------
ANNEX_III = {
    "biometrics": {
        "label": "Biometrics: remote biometric identification, biometric categorisation, or emotion recognition",
        "ref": "Annex III, point 1",
    },
    "critical_infrastructure": {
        "label": "Critical infrastructure: safety component in digital infrastructure, road traffic, water, gas, heating or electricity",
        "ref": "Annex III, point 2",
    },
    "education": {
        "label": "Education: admission, grading/evaluating learning outcomes, assigning education level, or proctoring exams",
        "ref": "Annex III, point 3",
    },
    "employment": {
        "label": "Employment: recruiting, filtering CVs, evaluating candidates, promotion/termination, task allocation, or performance monitoring",
        "ref": "Annex III, point 4",
    },
    "public_benefits": {
        "label": "Essential public services: deciding eligibility for public benefits or services",
        "ref": "Annex III, point 5(a)",
    },
    "credit_scoring": {
        "label": "Creditworthiness assessment or credit scoring of people (not fraud detection)",
        "ref": "Annex III, point 5(b)",
    },
    "insurance_pricing": {
        "label": "Risk assessment and pricing for life or health insurance",
        "ref": "Annex III, point 5(c)",
    },
    "emergency_triage": {
        "label": "Evaluating emergency calls, dispatching emergency services, or emergency patient triage",
        "ref": "Annex III, point 5(d)",
    },
    "law_enforcement": {
        "label": "Law enforcement (e.g. evaluating evidence, risk of victimisation, profiling in investigations)",
        "ref": "Annex III, point 6",
    },
    "migration": {
        "label": "Migration, asylum and border control",
        "ref": "Annex III, point 7",
    },
    "justice_democracy": {
        "label": "Administration of justice, or influencing elections and voting behaviour",
        "ref": "Annex III, point 8",
    },
}

# Annex III areas that trigger a Fundamental Rights Impact Assessment (Art. 27)
# for every deployer, not only public bodies.
FRIA_AREAS = {"credit_scoring", "insurance_pricing"}

# ---------------------------------------------------------------------------
# Art. 6(3) - an Annex III system is NOT high-risk if it only does one of these
# (and does not profile people)
# ---------------------------------------------------------------------------
ART_6_3_CONDITIONS = {
    "narrow_procedural": "Performs only a narrow procedural task (e.g. sorting documents into categories)",
    "improves_human_work": "Only improves the result of an activity a human has already completed",
    "pattern_detection": "Detects decision patterns or deviations, without replacing or influencing the human assessment",
    "preparatory": "Performs only a preparatory task for an assessment that a human then makes",
}

# ---------------------------------------------------------------------------
# Art. 50 - transparency obligations ("limited risk")
# ---------------------------------------------------------------------------
TRANSPARENCY = {
    "interacts_with_people": {
        "label": "Interacts directly with people (e.g. a chatbot or voice assistant)",
        "obligation": "Design the system so people are told they are interacting with an AI system, unless this is obvious",
        "article": "Art. 50(1)",
        "who": "provider",
    },
    "synthetic_content": {
        "label": "Generates synthetic audio, images, video or text",
        "obligation": "Mark outputs in a machine-readable format so they can be detected as AI-generated (systems already on the market before 2 Aug 2026: by 2 Dec 2026)",
        "article": "Art. 50(2)",
        "who": "provider",
    },
    "emotion_or_biometric_categorisation": {
        "label": "Uses emotion recognition or biometric categorisation (where allowed)",
        "obligation": "Inform the people exposed to the system, and process personal data in line with the GDPR",
        "article": "Art. 50(3)",
        "who": "deployer",
    },
    "deepfakes": {
        "label": "Creates deepfakes (realistic image, audio or video of real people, places or events)",
        "obligation": "Disclose that the content has been artificially generated or manipulated",
        "article": "Art. 50(4)",
        "who": "deployer",
    },
    "public_interest_text": {
        "label": "Publishes AI-generated text to inform the public on matters of public interest",
        "obligation": "Disclose that the text is AI-generated, unless a human reviewed it and holds editorial responsibility",
        "article": "Art. 50(4)",
        "who": "deployer",
    },
}

# ---------------------------------------------------------------------------
# High-risk obligations
# ---------------------------------------------------------------------------
HIGH_RISK_PROVIDER_OBLIGATIONS = [
    ("Art. 9", "Set up a risk management system that runs across the whole life cycle"),
    ("Art. 10", "Data governance: training, validation and test data must be relevant, representative and checked for bias"),
    ("Art. 11", "Write and keep technical documentation (Annex IV)"),
    ("Art. 12", "Enable automatic logging of events (record-keeping)"),
    ("Art. 13", "Provide clear instructions for use to deployers"),
    ("Art. 14", "Design for effective human oversight"),
    ("Art. 15", "Ensure accuracy, robustness and cybersecurity"),
    ("Art. 17", "Run a quality management system"),
    ("Art. 43", "Complete the conformity assessment before placing on the market"),
    ("Art. 47-48", "Draw up the EU declaration of conformity and affix the CE marking"),
    ("Art. 49", "Register the system in the EU database"),
    ("Art. 72", "Post-market monitoring"),
    ("Art. 73", "Report serious incidents to the market surveillance authority"),
]

HIGH_RISK_DEPLOYER_OBLIGATIONS = [
    ("Art. 26(1)", "Use the system according to the provider's instructions for use"),
    ("Art. 26(2)", "Assign human oversight to people with the necessary competence, training and authority"),
    ("Art. 26(4)", "Make sure input data under your control is relevant and representative"),
    ("Art. 26(5)", "Monitor operation; inform the provider and authority and suspend use if a risk or serious incident occurs"),
    ("Art. 26(6)", "Keep the automatically generated logs for at least six months"),
    ("Art. 26(11)", "Inform people that they are subject to decisions made or supported by the high-risk system"),
    ("Art. 86", "Be ready to explain individual decisions to affected people (right to explanation)"),
]

GPAI_OBLIGATIONS = [
    ("Art. 53(1)(a)", "Draw up and maintain technical documentation of the model"),
    ("Art. 53(1)(b)", "Give information and documentation to downstream providers who build on the model"),
    ("Art. 53(1)(c)", "Put in place a policy to comply with EU copyright law"),
    ("Art. 53(1)(d)", "Publish a sufficiently detailed summary of the training content"),
]

GPAI_SYSTEMIC_OBLIGATIONS = [
    ("Art. 55(1)(a)", "Evaluate the model, including adversarial testing (red-teaming)"),
    ("Art. 55(1)(b)", "Assess and mitigate possible systemic risks at EU level"),
    ("Art. 55(1)(c)", "Track, document and report serious incidents to the AI Office"),
    ("Art. 55(1)(d)", "Ensure an adequate level of cybersecurity for the model and its infrastructure"),
]

# ---------------------------------------------------------------------------
# ISO/IEC 42001:2023 - Annex A control objectives (reference controls)
# ---------------------------------------------------------------------------
ISO_42001_ANNEX_A = {
    "A.2": "Policies related to AI",
    "A.3": "Internal organization (roles and responsibilities)",
    "A.4": "Resources for AI systems",
    "A.5": "Assessing impacts of AI systems",
    "A.6": "AI system life cycle",
    "A.7": "Data for AI systems",
    "A.8": "Information for interested parties of AI systems",
    "A.9": "Use of AI systems",
    "A.10": "Third-party and customer relationships",
}

ISO_42001_CLAUSES = {
    "6.1.2": "AI risk assessment",
    "6.1.4": "AI system impact assessment",
    "8.2": "Performing AI risk assessments",
    "8.4": "Performing AI system impact assessments",
    "9.2": "Internal audit",
}

# Priority used for sorting the register and the dashboard
TIER_ORDER = ["Prohibited", "High-risk", "Limited risk", "Minimal risk", "Out of scope"]
TIER_PRIORITY = {
    "Prohibited": "Critical - stop use",
    "High-risk": "High",
    "Limited risk": "Medium",
    "Minimal risk": "Low",
    "Out of scope": "None",
}
