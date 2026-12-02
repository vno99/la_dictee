"""Spike HTR/TTS (jetable) — verdict go/no-go.

Usage:
    python spike/run_spike.py [--engine paddle|trocr]

Place une image de copie manuscrite et un fichier .txt de référence dans
spike/inputs/ (ou via SPIKE_INPUTS_DIR). Produit spike/REPORT.md.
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


def run_htr(image_path: Path, engine: str, model_id: str):
    """Transcrit une image -> (texte, confiance 0..1). Imports tardifs (GPU)."""
    if engine == "paddle":
        import numpy as np
        from paddleocr import PaddleOCR

        from preprocess import segment_lines

        # enable_mkldnn=False : contourne le bug oneDNN/PIR de paddlepaddle sur
        # Windows CPU (ConvertPirAttribute2RuntimeAttribute not support).
        ocr = PaddleOCR(lang="fr", enable_mkldnn=False)
        # On transcrit les crops de lignes issus du prétraitement, pas la page
        # entière : la segmentation par boîtes PaddleOCR fusionne des colonnes.
        lines, scores = [], []
        for crop in segment_lines(image_path):
            # RGB explicite : le préprocesseur UVDoc attend 3 canaux.
            for page in ocr.predict(np.array(crop.convert("RGB"))) or []:
                # Clés au pluriel (rec_texts/rec_scores) selon la version.
                texts = page.get("rec_texts") or page.get("rec_text") or []
                page_scores = page.get("rec_scores") or page.get("rec_score") or []
                lines.extend(texts)
                scores.extend(float(s) for s in page_scores)
        text = "\n".join(lines)
        conf = sum(scores) / len(scores) if scores else 0.0
        return text, conf

    if engine == "trocr":
        return run_htr_trocr(image_path, model_id)

    if engine == "deepseek":
        return run_htr_deepseek(image_path, model_id)

    if engine == "lighton":
        return run_htr_lighton(image_path, model_id)

    if engine == "qwen":
        return run_htr_qwen(image_path, model_id)

    if engine == "qwen-local":
        return run_htr_qwen_local(image_path)

    raise SystemExit(f"moteur HTR inconnu: {engine}")


def run_htr_qwen_local(image_path: Path):
    """Qwen3-VL-8B Q4_K_M via llama-cpp-python, sans serveur.
    Le GGUF et le mmproj sont telecharges dans le cache HuggingFace."""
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

    # L'encodeur vision de llama.cpp sature la memoire sur une photo pleine
    # resolution (3128x1937) : on ramene le grand cote a 1540 px.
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


def run_htr_qwen(image_path: Path, model_id: str):
    """Qwen3-VL via Ollama (API /api/generate). Pas de confiance -> 0.0."""
    import base64
    import json
    import os
    import urllib.request

    host = os.environ.get("OLLAMA_HOST", "http://localhost:11434").rstrip("/")
    payload = json.dumps(
        {
            "model": model_id,
            "prompt": "Transcris fidèlement le texte manuscrit de cette image, ligne par ligne, sans rien ajouter.",
            "images": [base64.b64encode(Path(image_path).read_bytes()).decode("ascii")],
            "stream": False,
        }
    ).encode("utf-8")

    request = urllib.request.Request(
        f"{host}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=600) as response:
        body = json.loads(response.read().decode("utf-8"))
    return body.get("response", "").strip(), 0.0


def run_htr_lighton(image_path: Path, model_id: str):
    """LightOnOCR-3 : VLM pleine page, prompt vide = transcription seule.
    Pas de confiance calibree -> 0.0."""
    import torch
    from PIL import Image
    from transformers import AutoModelForImageTextToText, LightOnOcrProcessor

    processor = LightOnOcrProcessor.from_pretrained(model_id)
    model = (
        AutoModelForImageTextToText.from_pretrained(model_id, dtype=torch.bfloat16)
        .to("cuda")
        .eval()
    )

    image = Image.open(image_path).convert("RGB")
    conversation = [
        {
            "role": "user",
            "content": [{"type": "image", "image": image}],
        }
    ]
    inputs = processor.apply_chat_template(
        conversation,
        add_generation_prompt=True,
        tokenize=True,
        return_dict=True,
        return_tensors="pt",
    ).to("cuda")

    with torch.no_grad():
        output_ids = model.generate(**inputs, max_new_tokens=1024)
    generated = output_ids[0, inputs["input_ids"].shape[1]:]
    return processor.decode(generated, skip_special_tokens=True), 0.0


def run_htr_deepseek(image_path: Path, model_id: str):
    """DeepSeek-OCR : VLM pleine page. Pas de crops, pas de confiance
    calibree (le modele n'en expose pas) -> 0.0."""
    import torch
    from transformers import AutoModel, AutoTokenizer

    model = AutoModel.from_pretrained(
        model_id,
        trust_remote_code=True,
        use_safetensors=True,
        torch_dtype=torch.bfloat16,
        device_map="cuda",
    )
    tokenizer = AutoTokenizer.from_pretrained(model_id, trust_remote_code=True)
    model = model.eval().cuda().to(torch.bfloat16)

    import contextlib
    import io
    import tempfile

    # infer() affiche le texte sur stdout et renvoie (None, nb_tokens) :
    # on capture la sortie pour recuperer la transcription.
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = model.infer(
            tokenizer,
            prompt="<image>\nFree OCR. ",
            image_file=str(image_path),
            # output_path est cree par os.makedirs() meme avec save_results=False :
            # une chaine vide fait echouer le run.
            output_path=tempfile.mkdtemp(prefix="deepseek_ocr_"),
            base_size=1024,
            image_size=640,
            crop_mode=False,
            save_results=False,
            test_compress=False,
        )

    first = result[0] if isinstance(result, (list, tuple)) else None
    text = first or buffer.getvalue().strip() or str(result)

    # Le code distant imprime des lignes de diagnostic avant la transcription :
    # elles gonfleraient le WER si on les gardait.
    debug_prefixes = ("====", "BASE:", "NO PATCHES", "directly resize")
    kept = [
        line
        for line in text.splitlines()
        if not line.strip().startswith(debug_prefixes)
    ]
    return "\n".join(kept).strip(), 0.0


def run_htr_trocr(image_path: Path, model_id: str):
    """TrOCR ligne a ligne. TrOCR attend une seule ligne : on detecte les
    boites avec PaddleOCR, on decoupe, puis on transcrit chaque ligne."""
    import torch
    from PIL import Image
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel

    from paddleocr import PaddleOCR

    det = PaddleOCR(lang="fr", enable_mkldnn=False)
    page = next(iter(det.predict(str(image_path))))
    polys = page.get("dt_polys") or []

    img = Image.open(image_path).convert("RGB")
    processor = TrOCRProcessor.from_pretrained(model_id)
    model = VisionEncoderDecoderModel.from_pretrained(model_id).eval()

    lines, scores = [], []
    for poly in polys:
        x0, y0 = poly.min(axis=0)
        x1, y1 = poly.max(axis=0)
        crop = img.crop((int(x0), int(y0), int(x1), int(y1)))
        pixel_values = processor(images=crop, return_tensors="pt").pixel_values
        with torch.no_grad():
            ids = model.generate(pixel_values, max_new_tokens=128)
            # Confiance = exp(-perte) sur les tokens generes.
            loss = model(pixel_values, labels=ids).loss
            conf = float(torch.exp(-loss))
        lines.append(processor.batch_decode(ids, skip_special_tokens=True)[0])
        scores.append(conf)

    text = "\n".join(lines)
    conf = sum(scores) / len(scores) if scores else 0.0
    return text, conf


def run_tts(text: str, out_wav: Path) -> bool:
    """Synthèse TTS (Piper). Renvoie True si un WAV non vide est produit."""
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
    ap.add_argument(
        "--engine",
        choices=["paddle", "trocr", "deepseek", "lighton", "qwen", "qwen-local"],
        default="paddle",
    )
    ap.add_argument(
        "--model",
        default="dj0w/trocr-french-handwriting-v5",
        help="modele TrOCR (francais manuscrit par defaut)",
    )
    args = ap.parse_args()

    indir = inputs_dir()
    imgs, refs = collect(indir)
    if not imgs or not refs:
        return guard(imgs, refs, indir)

    ref_text = refs[0].read_text(encoding="utf-8")
    recognized, conf = run_htr(imgs[0], args.engine, args.model)
    tts_ok = run_tts(ref_text, BASE / "reference.wav")

    report = [
        "# Rapport du spike HTR/TTS",
        "",
        f"- Moteur HTR: {args.engine}",
        f"- Image: `{imgs[0].name}`",
        f"- Référence: `{refs[0].name}`",
        f"- Confiance HTR moyenne: {conf:.3f}",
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