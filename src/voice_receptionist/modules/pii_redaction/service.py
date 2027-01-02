import re
from collections.abc import Callable
from .schemas import RedactionResult

_PATTERNS = {
    "EMAIL": re.compile(r"(?i)\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b"),
    "PHONE": re.compile(r"(?<!\w)(?:\+91[ -]?[6-9](?:[ -]?\d){9}|(?<!\d)[6-9]\d{9})(?!\w)"),
    "ID": re.compile(r"(?i)\b(?:patient|medical|national|aadhaar)\s*(?:id|number|no\.?)\s*[:#-]?\s*[A-Z0-9-]{5,}\b"),
    "ADDRESS": re.compile(r"(?i)\b\d{1,5}\s+[\w .'-]{2,50}\s(?:street|st|road|rd|lane|ln|avenue|ave)\b")}


class LocalSpacyNER:
    """Optional local spaCy NER adapter install en_core_web_sm for PERSON/GPE/LOC coverage."""

    def __init__(self, model="en_core_web_sm"):
        try:
            import spacy
            self.nlp = spacy.load(model)
        except (ImportError, OSError):
            self.nlp = None

    def __call__(self, value):
        if self.nlp is None: return []
        doc = self.nlp(value)
        spans = []
        for entity in doc.ents:
            kind = {"PERSON": "PERSON", "GPE": "ADDRESS", "LOC": "ADDRESS", "FAC": "ADDRESS"}.get(entity.label_)
            if kind: spans.append((entity.start_char, entity.end_char, kind))
        return spans


class PIIRedactor:
    def __init__(self, ner: Callable | None = None):
        self.ner = ner

    def redact(self, value: str) -> RedactionResult:
        spans = []
        for kind, pattern in _PATTERNS.items(): spans.extend(
            (m.start(), m.end(), kind) for m in pattern.finditer(value))
        if self.ner: spans.extend(self.ner(value))
        accepted = []
        end = -1
        for a, b, k in sorted(set(spans), key=lambda x: (x[0], -(x[1] - x[0]))):
            if a >= end: accepted.append((a, b, k))
            end = b
        placeholders = {}
        out = value
        for i, (a, b, k) in reversed(list(enumerate(accepted, 1))):
            token = f"[{k}_{i}]"
            placeholders[token] = value[a:b]
            out = out[:a] + token + out[b:]
        return RedactionResult(text=out, placeholders=placeholders, detected_types=sorted({x[2] for x in accepted}))
