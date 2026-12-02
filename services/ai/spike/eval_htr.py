"""Instrument d'évaluation HTR : WER normalisé et rapport par moteur."""
import unicodedata
from pathlib import Path


def normalize_words(text: str) -> list[str]:
    """Minuscules, sans accents ni ponctuation ; les mots d'une lettre
    (articles élidés : d', l', s') sont écartés."""
    text = text.replace("’", "'").lower()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = "".join(c if (c.isalnum() or c.isspace()) else " " for c in text)
    return [w for w in text.split() if len(w) > 1]


def wer(reference: str, hypothesis: str) -> float:
    """Distance d'édition sur les mots, normalisée par la longueur de la
    référence. Retourne 1.0 si la référence est vide."""
    ref, hyp = normalize_words(reference), normalize_words(hypothesis)
    if not ref:
        return 1.0
    prev = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, start=1):
        cur = [i]
        for j, h in enumerate(hyp, start=1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (r != h)))
        prev = cur
    return prev[-1] / len(ref)


def evaluate(image: Path, reference: str, engine: str, model_id: str) -> dict:
    """Transcrit `image` et mesure l'écart avec `reference`."""
    from run_spike import run_htr

    recognized, confidence = run_htr(Path(image), engine, model_id)
    return {
        "engine": engine,
        "wer": wer(reference, recognized),
        "n_words": len(normalize_words(reference)),
        "confidence": confidence,
        "lines": recognized.splitlines(),
    }