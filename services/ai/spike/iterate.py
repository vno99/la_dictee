"""Protocole d'iteration : mesure sur des copies jamais vues.

Le moteur retenu (qwen-local) ne s'entraine pas : la boucle consiste a
mesurer le WER sur un jeu de test separe, de facon reproductible.
"""
import json
import random
from pathlib import Path


def split_copies(
    copies: list[Path], ratio: float, seed: int = 0
) -> tuple[list[Path], list[Path]]:
    """Separe les copies en reference et test, sans fuite.
    Exige au moins 2 copies. `seed` rend la separation reproductible."""
    copies = list(copies)
    if len(copies) < 2:
        raise ValueError("il faut au moins 2 copies pour separer reference et test")

    shuffled = copies[:]
    random.Random(seed).shuffle(shuffled)
    n_test = max(1, round(len(shuffled) * ratio))
    n_test = min(n_test, len(shuffled) - 1)
    return shuffled[n_test:], shuffled[:n_test]


def append_log(path: Path, record: dict) -> None:
    """Ajoute une ligne JSON au journal des iterations."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def run_iteration(test_copies: list[Path], iteration: int = 1) -> dict:
    """Mesure le WER retenu sur chaque copie de test et agrege."""
    from eval_htr import evaluate

    wers, n_words = [], 0
    for copy in test_copies:
        reference = copy.with_suffix(".txt").read_text(encoding="utf-8")
        report = evaluate(copy, reference, "qwen-local")
        wers.append(report["wer"])
        n_words += report["n_words"]

    return {
        "wer": sum(wers) / len(wers) if wers else 1.0,
        "n_test_words": n_words,
        "n_test_copies": len(test_copies),
        "iteration": iteration,
    }


def main() -> int:
    import argparse

    ap = argparse.ArgumentParser(description="Protocole d'iteration HTR.")
    ap.add_argument("--copies-dir", required=True, type=Path)
    ap.add_argument("--ratio", type=float, default=0.25)
    args = ap.parse_args()

    images = sorted(
        p for p in args.copies_dir.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"}
    )
    if len(images) < 2:
        print(f"ERREUR: au moins 2 copies requises dans {args.copies_dir} (reçu: {len(images)}).")
        return 2

    _reference, test_copies = split_copies(images, args.ratio)
    print(f"test: {len(test_copies)} copie(s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())