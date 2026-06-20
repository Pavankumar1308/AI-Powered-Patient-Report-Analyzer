"""
analyzer.py
-----------
Core NLP / NER engine for the AI-Powered Patient Report Analyzer.

Two extraction strategies are combined for robustness:

1. spaCy NER (if the 'en_core_web_sm' model is available) — extracts
   generic entities (dates, quantities, organizations, persons) which
   helps contextualize the report.

2. A domain-specific regex + rule-based clinical NER layer — this is the
   primary engine, since general-purpose NER models are not trained on
   lab report vocabulary (e.g. "Hemoglobin: 10.2 g/dL"). This layer
   recognizes common lab parameters, extracts their numeric values and
   units, and compares them against standard reference ranges to flag
   abnormalities (High / Low / Critical).

This hybrid approach keeps the project lightweight (works even without
spaCy installed) while still demonstrating real NLP/NER concepts.
"""

import re

# Try to load spaCy; fall back gracefully if not installed/model missing.
try:
    import spacy
    try:
        _NLP = spacy.load("en_core_web_sm")
        SPACY_AVAILABLE = True
    except OSError:
        _NLP = None
        SPACY_AVAILABLE = False
except ImportError:
    _NLP = None
    SPACY_AVAILABLE = False


# ---------------------------------------------------------------------------
# Reference ranges for common lab parameters (adult, general reference).
# Format: parameter_name: (min, max, unit, critical_low, critical_high)
# ---------------------------------------------------------------------------
REFERENCE_RANGES = {
    "hemoglobin":       (13.0, 17.0, "g/dL", 7.0, 20.0),
    "hb":               (13.0, 17.0, "g/dL", 7.0, 20.0),
    "wbc":              (4000, 11000, "cells/uL", 2000, 30000),
    "white blood cell": (4000, 11000, "cells/uL", 2000, 30000),
    "rbc":              (4.5, 5.9, "million/uL", 2.5, 7.5),
    "platelet":         (150000, 450000, "/uL", 50000, 1000000),
    "platelets":        (150000, 450000, "/uL", 50000, 1000000),
    "glucose":          (70, 99, "mg/dL", 40, 400),
    "fasting glucose":  (70, 99, "mg/dL", 40, 400),
    "cholesterol":      (0, 200, "mg/dL", 0, 300),
    "ldl":              (0, 100, "mg/dL", 0, 190),
    "hdl":              (40, 60, "mg/dL", 20, 100),
    "triglycerides":    (0, 150, "mg/dL", 0, 500),
    "creatinine":       (0.6, 1.3, "mg/dL", 0.2, 5.0),
    "urea":             (7, 20, "mg/dL", 2, 100),
    "blood urea nitrogen": (7, 20, "mg/dL", 2, 100),
    "bilirubin":        (0.1, 1.2, "mg/dL", 0.0, 10.0),
    "sgot":             (5, 40, "U/L", 0, 200),
    "sgpt":             (7, 56, "U/L", 0, 300),
    "alt":              (7, 56, "U/L", 0, 300),
    "ast":              (5, 40, "U/L", 0, 200),
    "tsh":              (0.4, 4.0, "mIU/L", 0.05, 50),
    "blood pressure":   (90, 120, "mmHg", 60, 180),
    "bp":               (90, 120, "mmHg", 60, 180),
    "heart rate":       (60, 100, "bpm", 40, 150),
    "pulse":            (60, 100, "bpm", 40, 150),
    "spo2":             (95, 100, "%", 85, 100),
    "oxygen saturation": (95, 100, "%", 85, 100),
    "bmi":              (18.5, 24.9, "kg/m2", 15, 40),
    "sodium":           (135, 145, "mEq/L", 120, 160),
    "potassium":        (3.5, 5.1, "mEq/L", 2.5, 6.5),
}

# Keywords that often indicate clinically significant findings in free text.
CRITICAL_KEYWORDS = [
    "malignant", "carcinoma", "tumor", "tumour", "metastasis", "fracture",
    "hemorrhage", "haemorrhage", "infarction", "sepsis", "positive",
    "abnormal", "elevated", "deficiency", "anemia", "anaemia", "infection",
    "inflammation", "lesion", "cyst", "nodule",
]


class ReportAnalyzer:
    """Analyzes raw patient report text and extracts structured insights."""

    def __init__(self):
        self.reference_ranges = REFERENCE_RANGES
        self.critical_keywords = CRITICAL_KEYWORDS

    # ------------------------------------------------------------------
    # Public entry point
    # ------------------------------------------------------------------
    def analyze(self, text: str) -> dict:
        text_clean = text.strip()

        lab_entities = self._extract_lab_values(text_clean)
        keyword_hits = self._extract_keywords(text_clean)
        generic_entities = self._extract_generic_entities(text_clean)
        summary = self._generate_summary(lab_entities, keyword_hits)

        return {
            "lab_values": lab_entities,
            "keyword_findings": keyword_hits,
            "generic_entities": generic_entities,
            "summary": summary,
            "spacy_used": SPACY_AVAILABLE,
        }

    # ------------------------------------------------------------------
    # 1. Domain-specific NER: lab parameter + value + unit extraction
    # ------------------------------------------------------------------
    def _extract_lab_values(self, text: str) -> list:
        results = []
        lowered = text.lower()

        # Build a regex covering all known parameter names.
        # Pattern: <parameter name> [:|-|is|=] <number> [unit]
        param_pattern = "|".join(sorted(self.reference_ranges.keys(),
                                         key=len, reverse=True))
        pattern = re.compile(
            rf"({param_pattern})\s*[:\-=]?\s*([\d]+\.?[\d]*)",
            re.IGNORECASE,
        )

        seen = set()
        for match in pattern.finditer(lowered):
            param_raw = match.group(1).strip()
            value_raw = match.group(2).strip()

            if not value_raw:
                continue

            try:
                value = float(value_raw)
            except ValueError:
                continue

            key = (param_raw, value)
            if key in seen:
                continue
            seen.add(key)

            low, high, unit, crit_low, crit_high = self.reference_ranges[param_raw]
            status = self._classify_value(value, low, high, crit_low, crit_high)

            results.append({
                "parameter": param_raw.title(),
                "value": value,
                "unit": unit,
                "normal_range": f"{low} - {high} {unit}",
                "status": status,
            })

        return results

    @staticmethod
    def _classify_value(value, low, high, crit_low, crit_high) -> str:
        if value <= crit_low or value >= crit_high:
            return "Critical"
        if value < low:
            return "Low"
        if value > high:
            return "High"
        return "Normal"

    # ------------------------------------------------------------------
    # 2. Keyword extraction for clinically significant terms
    # ------------------------------------------------------------------
    def _extract_keywords(self, text: str) -> list:
        lowered = text.lower()
        found = []
        for kw in self.critical_keywords:
            if re.search(rf"\b{re.escape(kw)}\b", lowered):
                found.append(kw)
        return sorted(set(found))

    # ------------------------------------------------------------------
    # 3. Generic NER via spaCy (dates, quantities, persons) - optional
    # ------------------------------------------------------------------
    def _extract_generic_entities(self, text: str) -> list:
        if not SPACY_AVAILABLE or not text:
            return []

        doc = _NLP(text)
        entities = []
        for ent in doc.ents:
            if ent.label_ in ("DATE", "PERSON", "ORG", "QUANTITY", "CARDINAL", "GPE"):
                entities.append({"text": ent.text, "label": ent.label_})
        return entities

    # ------------------------------------------------------------------
    # 4. Preliminary plain-language insight summary
    # ------------------------------------------------------------------
    def _generate_summary(self, lab_entities: list, keyword_hits: list) -> str:
        abnormal = [e for e in lab_entities if e["status"] != "Normal"]
        critical = [e for e in lab_entities if e["status"] == "Critical"]

        if not lab_entities and not keyword_hits:
            return ("No recognizable lab parameters or clinical keywords were "
                    "found in this report. Please verify the input text.")

        parts = []
        if critical:
            names = ", ".join(e["parameter"] for e in critical)
            parts.append(f"⚠ Critical values detected for: {names}. "
                         f"Immediate medical attention is recommended.")
        elif abnormal:
            names = ", ".join(e["parameter"] for e in abnormal)
            parts.append(f"Some values fall outside the normal range: {names}.")
        else:
            parts.append("All detected lab values are within normal reference ranges.")

        if keyword_hits:
            parts.append(f"Notable clinical terms mentioned: {', '.join(keyword_hits)}.")

        parts.append("This is a preliminary, AI-generated insight and is not a "
                      "substitute for professional medical diagnosis.")

        return " ".join(parts)
