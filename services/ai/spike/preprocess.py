"""Prétraitement de page et segmentation en lignes pour la HTR."""
from pathlib import Path

import numpy as np
from PIL import Image


def deskew(image: Image.Image) -> Image.Image:
    """Redresse la page d'après l'axe principal des pixels sombres.
    Conserve la taille d'origine ; page blanche -> angle nul."""
    gray = np.asarray(image.convert("L"))
    mask = gray < 128
    if mask.sum() < 10:
        return image
    ys, xs = np.nonzero(mask)
    xs, ys = xs - xs.mean(), ys - ys.mean()
    cov = np.cov(np.vstack([xs, ys]))
    _, eigvecs = np.linalg.eigh(cov)
    v = eigvecs[:, -1]
    angle = float(np.degrees(np.arctan2(v[1], v[0])))
    return image.rotate(angle, resample=Image.BICUBIC, expand=False)


def binarize(image: Image.Image) -> Image.Image:
    """Seuillage simple sur la luminance moyenne."""
    arr = np.asarray(image.convert("L"))
    return Image.fromarray(np.where(arr < arr.mean() * 0.85, 0, 255).astype("uint8"))


def segment_lines(image_path: Path) -> list[Image.Image]:
    """Decoupe la page en crops de lignes, redresses et binarises."""
    from paddleocr import PaddleOCR

    ocr = PaddleOCR(lang="fr", enable_mkldnn=False)
    page = next(iter(ocr.predict(str(image_path))))
    img = Image.open(image_path).convert("RGB")

    crops = []
    for poly in page.get("dt_polys") or []:
        x0, y0 = poly.min(axis=0)
        x1, y1 = poly.max(axis=0)
        crop = img.crop((int(x0), int(y0), int(x1), int(y1)))
        crops.append(binarize(deskew(crop)))
    return crops


def split_reference(reference: str, n_lines: int) -> list[str]:
    """Repartit les mots de la reference en `n_lines` segments de taille
    voisine, dans l'ordre. Renvoie [] si n_lines <= 0."""
    words = reference.split()
    if n_lines <= 0 or not words:
        return []
    base, extra = divmod(len(words), n_lines)
    parts, i = [], 0
    for k in range(n_lines):
        size = base + (1 if k < extra else 0)
        parts.append(" ".join(words[i:i + size]))
        i += size
    return parts