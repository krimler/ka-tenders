"""Services-only filter and classifier for Karnataka KPPP tenders (ADR-0001, ADR-0005)."""

from __future__ import annotations

import re

ALLOWED_CATEGORIES = {"SERVICES", "AUCTION"}

IT_PATTERNS = [
    # Software, AI & Security Services (ADR-0005) — SERVICES only
    (
        "Software & AI Security",
        re.compile(
            r"\b(cyber\s*security|vapt|penetration\s+test(?:ing)?|vulnerability\s+assessment|cert-?in|"
            r"security\s+audit|application\s+security|appsec|ai\s+security|red\s*team(?:ing)?|soc\s+services?|siem|infosec)\b",
            re.I,
        ),
        {"SERVICES"},
    ),
    (
        "AI & IT Consulting",
        re.compile(
            r"\b((?:ai|ml|it|software|digital|cloud|cyber)\s+(?:consulting|consultancy|advisory|dpr|pmu|assessment|roadmap)|"
            r"(?:consulting|consultancy|advisory)\s+(?:services?\s+)?(?:for|in|on)\s+(?:ai|ml|software|e-?governance|digital|it))\b",
            re.I,
        ),
        {"SERVICES"},
    ),
    (
        "Software & AI Build",
        re.compile(
            r"\b(artificial\s+intelligence|machine\s+learning|generative\s+ai|gen\s*ai|llm|chatbot|nlp|computer\s+vision|"
            r"ai\s+(?:platform|model|solution|system|service|services|portal|tool|engine|helpdesk)|"
            r"management software|software\s+(?:management system|development|design|building|engineering|application|portal|solution|system|services)|"
            r"(?:web|mobile)\s+(?:app|application|portal)\s+(?:development|design|building)|e-?governance\s+(?:portal|application|software))\b",
            re.I,
        ),
        {"SERVICES"},
    ),
]
IT_TYPES = {label for label, _, _ in IT_PATTERNS}

TYPE_PATTERNS = IT_PATTERNS + [
    # Hospitality Operations & Leasing (ADR-0001) — SERVICES or AUCTION
    (
        "Hotel / Guest House",
        re.compile(r"\b(hotel|guest\s*house|circuit\s*house|rest\s*house|tourist\s*lodge|lodge|resort|boarding)\b", re.I),
        ALLOWED_CATEGORIES,
    ),
    (
        "Café / Stall",
        re.compile(r"\b(caf[eé]|cafeteria|coffee|tea\s*stall|refreshment|food\s*court|kiosk|snacks?\s*counter|pantry)\b", re.I),
        ALLOWED_CATEGORIES,
    ),
    (
        "Canteen",
        re.compile(r"\b(canteen)\b", re.I),
        ALLOWED_CATEGORIES,
    ),
    (
        "Mess / Catering",
        re.compile(r"\b(mess|catering|dietary|kitchen\s*operation|food\s*service)\b", re.I),
        ALLOWED_CATEGORIES,
    ),
]

SERVICE_VERB_RE = re.compile(
    r"\b(running|operating|operation|operations|operate|management|managing|manage|leasing|lease|licen[cs]e|licen[cs]ing|"
    r"outsourcing|allotment|allotting|conducting|development|developing|building|design|implementation|deployment|"
    r"consulting|consultancy|advisory|audit|auditing|vapt|penetration\s+test(?:ing)?|assessment)\b",
    re.I,
)

# Always excluded even if paired with an IT/service verb (hardware & networking).
HARD_EXCLUDE_RE = re.compile(
    r"\b(hardware|networking|network\s+infrastructure|lan|wan|wi-?fi|fiber\s+optic|fibre\s+optic|"
    r"parking fees?|air tickets?|study tours?|sewage treatment|annual salaries|annual maintenance of|development of (a )?resort|design,? build,? finance|"
    r"construction of|renovation of|supply of|purchase of|supply and implementation|"
    r"structured\s+cabling|cabling|leased\s+line|bandwidth|servers?|racks?|laptops?|desktops?|"
    r"printers?|scanners?|toners?|cartridges?|cctv|ups|cables?|routers?|switches?)\b",
    re.I,
)

# Goods/civil-works phrasing excluded unless paired with an explicit operations/service verb.
SOFT_EXCLUDE_RE = re.compile(
    r"\b(supply\s+of|purchase\s+of|procurement\s+of|installation\s+of|repair\s+of|construction\s+of|renovation\s+of|painting\s+of|"
    r"utensils?|equipment|furniture|groceries|provisions|ration|linens?|cylinders?|refrigerators?|disposables?|cutlery|crockery|"
    r"chimney|shed|compound\s+wall|roofing)\b",
    re.I,
)


SPECIAL_TRACKS = {"AI Training": "training", "Government Workshops": "workshops", "Surveys": "surveys"}
TRACK_BY_TYPE = {label: "it" if label in IT_TYPES else "canteen" for label, _, _ in TYPE_PATTERNS}
TRACK_BY_TYPE.update(SPECIAL_TRACKS)

TRAINING = re.compile(
    r"\b(training|workshops?|capacity[- ]building|skill development|upskilling|faculty development|"
    r"awareness programmes?|boot ?camps?|hands.on courses?)\b|ತರಬೇತಿ|ಕಾರ್ಯಾಗಾರ", re.I)
AI_TOPIC = re.compile(r"\b(ai|ml|gen[- ]?ai|artificial intelligence|machine learning|llms?|"
                      r"prompt engineering|generative ai)\b|ಕೃತಕ ಬುದ್ಧಿಮತ್ತೆ", re.I)
SURVEY = re.compile(r"\b(surveys?|surveying|census|enumeration|household data collection)\b|ಸಮೀಕ್ಷೆ", re.I)
UNRELATED = re.compile(
    r"\b(man ?power|staffing|security guards?|supply|renovation|construction|repairs?|maintenance|"
    r"training institute|training cent(?:re|er)|model training|training (?:of )?(?:an? )?(?:ai |ml )?models?|"
    r"(?:near|at|division(?:al)?|central|mechanical|railway|vehicle) (?:the )?workshop|survey (?:no|number))\b", re.I)


def special_track(title, text):
    if UNRELATED.search(text) or SOFT_EXCLUDE_RE.search(text):
        return None
    if TRAINING.search(text) and AI_TOPIC.search(text):
        return "AI Training"
    if SURVEY.search(title) or SURVEY.search(text) and not TRAINING.search(title):
        return "Surveys"
    if TRAINING.search(text):
        return "Government Workshops"
    return None


def classify_tender(tender: dict) -> str | None:
    """Return tender type if eligible under ADR-0001 or ADR-0005, else None."""
    category = str(tender.get("category", "")).strip().upper()
    if category not in ALLOWED_CATEGORIES:
        return None

    text = f"{tender.get('title', '')} {tender.get('scope', '')}".strip()
    if not text or HARD_EXCLUDE_RE.search(text):
        return None

    if category == "SERVICES":
        special = special_track(tender.get("title") or "", text)
        if special:
            return special

    matched_type = None
    for label, pattern, cats in TYPE_PATTERNS:
        if category in cats and pattern.search(text):
            matched_type = label
            break

    if not matched_type:
        return None

    if SOFT_EXCLUDE_RE.search(text) and not SERVICE_VERB_RE.search(text):
        return None

    return matched_type
