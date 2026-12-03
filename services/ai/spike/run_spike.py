"""Spike HTR/TTS (jetable) — verdict go/no-go.

Usage:
    python spike/run_spike.py [--engine qwen-local]

Place une image de copie manuscrite et un fichier .txt de référence dans
spike/inputs/ (ou via SPIKE_INPUTS_DIR). Produit spike/REPORT.md.

Moteur retenu : Qwen3-VL-8B Q4_K_M via llama-cpp-python, sans serveur.
"""
import argparse
import os
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
DEFAULT_INPUTS = BASE / "inputs"
REPORT = BASE / "REPORT.md"
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}


def inputs_dir() -> Path:
    return Path(os.environ.get("SPIKE_INPUTS_DIR", DEFAULT_INPUTS))


def collect(indir: Path):
    if not indir.is_dir():
        return [], []
    imgs = [p for p in indir.iterdir() if p.suffix.lower() in IMAGE_EXT]
    refs = [p for p in indir.iterdir() if p.suffix.lower() == ".txt"]
    return sorted(imgs), sorted(refs)


def guard(imgs, refs, indir) -> int:
    print("ERREUR: le spike a besoin d'une image de copie ET d'un .txt de référence.")
    print(f"  Dossier attendu: {indir}")
    print(f"  Reçus: {len(imgs)} image(s), {len(refs)} référence(s).")
    print("  Formats image acceptés: " + ", ".join(sorted(IMAGE_EXT)))
    return 2


def run_htr(image_path: Path, engine: str = "qwen-local", model_id: str = ""):
    """Transcrit une image -> (texte, confiance 0..1).

    La confiance vaut 0.0 pour qwen-local : llama.cpp n'expose pas de score
    calibre. Le gate « fausses validations » se verifie donc a la main.
    """
    if engine != "qwen-local":
        raise SystemExit(f"moteur HTR inconnu: {engine}")

    import base64
    import io

    import llama_cpp.llama_chat_format as chat_format
    from huggingface_hub import hf_hub_download
    from llama_cpp import Llama
    from PIL import Image

    repo = "Qwen/Qwen3-VL-8B-Instruct-GGUF"
    model_path = hf_hub_download(repo, "Qwen3VL-8B-Instruct-Q4_K_M.gguf")
    mmproj_path = hf_hub_download(repo, "mmproj-Qwen3VL-8B-Instruct-F16.gguf")

    handler_cls = (
        getattr(chat_format, "Qwen3VLHandler", None)
        or getattr(chat_format, "MTMDChatHandler", None)
        or getattr(chat_format, "Qwen25VLChatHandler")
    )
    handler = handler_cls(clip_model_path=mmproj_path, verbose=False)
    llm = Llama(
        model_path=model_path,
        chat_handler=handler,
        n_gpu_layers=-1,
        n_ctx=4096,
        verbose=False,
    )

    # L'encodeur vision sature la memoire sur une photo pleine resolution :
    # on ramene le grand cote a 1540 px.
    image = Image.open(image_path).convert("RGB")
    image.thumbnail((1540, 1540), Image.LANCZOS)
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=92)
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")

    completion = llm.create_chat_completion(
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": "Transcris fidèlement le texte manuscrit de cette image, ligne par ligne, sans rien ajouter.",
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{encoded}"},
                    },
                ],
            }
        ],
        max_tokens=1024,
    )
    return completion["choices"][0]["message"]["content"].strip(), 0.0


def run_tts(text: str, out_wav: Path) -> bool:
    """Synthèse TTS (Piper). Renvoie True si un WAV est produit."""
    try:
        from piper.voice import PiperVoice

        voice = PiperVoice.load()
        with open(out_wav, "wb") as f:
            voice.synthesize(text, f)
        return out_wav.exists() and out_wav.stat().st_size > 0
    except Exception as exc:  # spike: on rapporte, on ne plante pas
        print(f"TTS indisponible: {exc}")
        return False


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="qwen-local", choices=["qwen-local"])
    args = ap.parse_args()

    indir = inputs_dir()
    imgs, refs = collect(indir)
    if not imgs or not refs:
        return guard(imgs, refs, indir)

    ref_text = refs[0].read_text(encoding="utf-8")
    recognized, conf = run_htr(imgs[0], args.engine)
    tts_ok = run_tts(ref_text, BASE / "reference.wav")

    report = [
        "# Rapport du spike HTR/TTS",
        "",
        f"- Moteur HTR: {args.engine}",
        f"- Image: `{imgs[0].name}`",
        f"- Référence: `{refs[0].name}`",
        f"- Confiance HTR: {conf:.3f} (0.0 = non calibrée)",
        f"- TTS (Piper) a produit un WAV: {tts_ok}",
        "",
        "## Texte de référence",
        "```",
        ref_text.strip(),
        "```",
        "",
        "## Texte reconnu",
        "```",
        recognized.strip(),
        "```",
        "",
        "## Verdict go/no-go",
        "À remplir: le texte reconnu est-il assez fidèle pour une correction",
        "pédagogiquement utile (mots corrects reconnus, mots illisibles absents",
        "et non inventés) ?",
    ]
    REPORT.write_text("\n".join(report) + "\n", encoding="utf-8")
    print(f"Rapport écrit: {REPORT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())