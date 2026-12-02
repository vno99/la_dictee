"""Boucle de fine-tuning HTR : construction du jeu de donnees et entrainement."""
from pathlib import Path

import preprocess


def build_dataset(pairs: list[tuple[Path, str]], out_dir: Path) -> int:
    """Ecrit un couple (crop, etiquette) par ligne detectee.
    Renvoie le nombre d'exemples ecrits."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    written = 0
    for image_path, reference in pairs:
        crops = preprocess.segment_lines(Path(image_path))
        labels = preprocess.split_reference(reference, len(crops))
        for crop, label in zip(crops, labels):
            crop.save(out_dir / f"{written:05d}.png")
            (out_dir / f"{written:05d}.txt").write_text(label, encoding="utf-8")
            written += 1
    return written


def train(dataset_dir: Path, out_dir: Path, epochs: int) -> Path:
    """Fine-tune un TrOCR (LoRA) sur le jeu de donnees.
    Renvoie le chemin du modele produit."""
    from transformers import TrOCRProcessor, VisionEncoderDecoderModel

    try:
        from peft import LoraConfig, get_peft_model
    except ImportError as exc:  # spike : on rapporte, on ne plante pas
        raise SystemExit(f"peft requis pour le fine-tuning : {exc}")

    dataset_dir, out_dir = Path(dataset_dir), Path(out_dir)
    model_id = "microsoft/trocr-base-handwritten"
    import torch

    processor = TrOCRProcessor.from_pretrained(model_id)
    model = VisionEncoderDecoderModel.from_pretrained(model_id)
    model = get_peft_model(model, LoraConfig(r=8, lora_alpha=16, target_modules=["q_proj", "v_proj"]))

    images = sorted(dataset_dir.glob("*.png"))
    labels = [p.read_text(encoding="utf-8") for p in sorted(dataset_dir.glob("*.txt"))]

    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
    model.train()
    for _ in range(epochs):
        for image, label in zip(images, labels):
            pixel_values = processor(images=image, return_tensors="pt").pixel_values
            target = processor.tokenizer(label, return_tensors="pt", padding=True).input_ids
            optimizer.zero_grad()
            model(pixel_values=pixel_values, labels=target).loss.backward()
            optimizer.step()

    out_dir.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(out_dir)
    return out_dir