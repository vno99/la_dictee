"""Alignement strict entre texte de reference et texte reconnu."""
import difflib
import unicodedata

from eval_htr import normalize_words


def _raw_words(text: str) -> list[str]:
    """Mots sans ponctuation ni majuscules, mais avec les accents."""
    text = text.replace("’", "'").lower()
    text = "".join(c if (c.isalnum() or c.isspace()) else " " for c in text)
    return [w for w in text.split() if len(w) > 1]


def align(reference: str, recognized: str) -> list[dict]:
    """Aligne les mots de la reference sur ceux de la reconnaissance.
    Un mot n'est `valide` que si la correspondance est exacte, a la meme
    position et sans difference d'accent. Tout doute est `faute`
    (substitution, accent) ou `illisible` (mot absent)."""
    ref, hyp = normalize_words(reference), normalize_words(recognized)
    ref_raw, hyp_raw = _raw_words(reference), _raw_words(recognized)
    verdicts = [{"word": w, "status": "illisible", "confidence": 0.0} for w in ref]

    matcher = difflib.SequenceMatcher(a=ref, b=hyp, autojunk=False)
    for tag, i1, i2, j1, _j2 in matcher.get_opcodes():
        if tag != "equal":
            continue
        for offset in range(i2 - i1):
            i, j = i1 + offset, j1 + offset
            # Meme position exigee : sans cela un mot apparu plus loin dans la
            # copie serait valide a tort.
            if i != j:
                verdicts[i] = {"word": ref[i], "status": "faute", "confidence": 0.0}
                continue
            same_raw = ref_raw[i] == hyp_raw[j]
            verdicts[i] = {
                "word": ref[i],
                "status": "valide" if same_raw else "faute",
                "confidence": 1.0 if same_raw else 0.0,
            }
    return verdicts


def score(verdicts: list[dict]) -> int:
    """Note sur 20 : une faute par mot non valide, plancher 0."""
    faults = sum(1 for v in verdicts if v["status"] != "valide")
    return max(0, 20 - faults)