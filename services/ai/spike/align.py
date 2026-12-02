"""Alignement strict entre texte de reference et texte reconnu."""
import difflib

from eval_htr import normalize_words


def align(reference: str, recognized: str) -> list[dict]:
    """Aligne les mots de la reference sur ceux de la reconnaissance.
    Un mot n'est `valide` que sur correspondance exacte ; tout doute est
    `faute` (substitution) ou `illisible` (mot absent)."""
    ref, hyp = normalize_words(reference), normalize_words(recognized)
    verdicts = [{"word": w, "status": "illisible", "confidence": 0.0} for w in ref]

    matcher = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
    for tag, i1, i2, _j1, _j2 in matcher.get_opcodes():
        if tag == "equal":
            for k in range(i1, i2):
                verdicts[k] = {"word": ref[k], "status": "valide", "confidence": 1.0}
        elif tag == "replace":
            for k in range(i1, i2):
                verdicts[k] = {"word": ref[k], "status": "faute", "confidence": 0.0}
    return verdicts


def score(verdicts: list[dict]) -> int:
    """Note sur 20 : une faute par mot non valide, plancher 0."""
    faults = sum(1 for v in verdicts if v["status"] != "valide")
    return max(0, 20 - faults)