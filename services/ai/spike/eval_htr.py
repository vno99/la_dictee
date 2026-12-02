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


def _raw_words(text: str) -> list[str]:
    """Mots sans ponctuation ni majuscules, mais avec les accents."""
    text = text.replace("’", "'").lower()
    text = "".join(c if (c.isalnum() or c.isspace()) else " " for c in text)
    return [w for w in text.split() if len(w) > 1]


def accent_errors(reference: str, hypothesis: str) -> int:
    """Nombre de mots ou seule la difference d'accent separe la reference de
    la reconnaissance (mesure distincte du WER normalise)."""
    ref_raw, hyp_raw = _raw_words(reference), _raw_words(hypothesis)
    if len(ref_raw) != len(hyp_raw):
        return 0
    ref_norm, hyp_norm = normalize_words(reference), normalize_words(hypothesis)
    return sum(
        1
        for a, b, na, nb in zip(ref_raw, hyp_raw, ref_norm, hyp_norm)
        if na == nb and a != b
    )


def evaluate(image: Path, reference: str, engine: str, model_id: str) -> dict:
    """Transcrit `image` et mesure l'écart avec `reference`."""
    from run_spike import run_htr

    recognized, confidence = run_htr(Path(image), engine, model_id)
    return {
        "engine": engine,
        "wer": wer(reference, recognized),
        "accent_errors": accent_errors(reference, recognized),
        "n_words": len(normalize_words(reference)),
        "confidence": confidence,
        "lines": recognized.splitlines(),
    }


def main() -> int:
    import argparse
    import json
    import sys

    # Console Windows en cp1252 : la sortie HTR peut contenir des caractères
    # hors Latin-1.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    ap = argparse.ArgumentParser(description="Mesure le WER normalise d'un moteur HTR.")
    ap.add_argument("--image", required=True, type=Path)
    ap.add_argument("--reference", required=True, type=Path)
    ap.add_argument(
        "--engine",
        default="paddle",
        choices=["paddle", "trocr", "deepseek", "lighton", "qwen", "qwen-local"],
    )
    ap.add_argument("--model", default=None)
    args = ap.parse_args()

    default_model = {
        "deepseek": "deepseek-ai/DeepSeek-OCR",
        "lighton": "lightonai/LightOnOCR-3-1B",
        "qwen": "qwen3-vl:8b-instruct-q4_K_M",
    }.get(args.engine, "dj0w/trocr-french-handwriting-v5")
    report = evaluate(
        args.image,
        args.reference.read_text(encoding="utf-8"),
        args.engine,
        args.model or default_model,
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())