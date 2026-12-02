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
    # Un crop d'une seule ligne donne un axe instable : au-delà de 15° on
    # considère l'estimation comme du bruit et on ne touche pas à l'image.
    if abs(angle) > 15:
        return image
    return image.rotate(angle, resample=Image.BICUBIC, expand=False)


def binarize(image: Image.Image) -> Image.Image:
    """Seuillage d'Otsu : contrairement à un seuil sur la moyenne, il ne
    noircit pas les crops clairs à texte fin."""
    arr = np.asarray(image.convert("L"))
    hist, _ = np.histogram(arr, bins=256, range=(0, 256))
    total = arr.size
    sum_total = float(np.dot(np.arange(256), hist))
    sum_b, w_b, max_var, threshold = 0.0, 0, -1.0, 127
    for t in range(256):
        w_b += int(hist[t])
        if w_b == 0:
            continue
        w_f = total - w_b
        if w_f == 0:
            break
        sum_b += t * hist[t]
        var = w_b * w_f * (sum_b / w_b - (sum_total - sum_b) / w_f) ** 2
        if var > max_var:
            max_var, threshold = var, t
    return Image.fromarray(np.where(arr < threshold, 0, 255).astype("uint8"))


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
    if n_lines > len(words):
        raise ValueError(
            f"{n_lines} lignes demandees pour {len(words)} mots : aucun decoupage "
            "honnete n'est possible"
        )
    base, extra = divmod(len(words), n_lines)
    parts, i = [], 0
    for k in range(n_lines):
        size = base + (1 if k < extra else 0)
        parts.append(" ".join(words[i:i + size]))
        i += size
    return parts