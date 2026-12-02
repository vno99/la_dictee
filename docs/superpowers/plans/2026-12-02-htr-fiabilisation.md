# Fiabilisation HTR avant alignement — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Faire passer la reconnaissance de copie manuscrite sous le gate (WER normalisé < 30 % et zéro fausse validation sur 20 mots) avant d'implémenter l'alignement de correction.

**Architecture:** Monorepo. Six tâches jetables sous `services/ai/spike/`, chacune livrant un outil mesurable : un instrument d'évaluation (C1), un prétraitement avec segmentation (C2), un runtime GPU conteneurisé (C3), une boucle de fine-tuning (C4), l'alignement strict (C5), puis le protocole d'itération qui garantit que chaque boucle se mesure sur du jamais-vu. Rien n'est conservé en l'état ; seule la mesure est durable.

**Tech Stack:** Python 3.12 (venv `.venv-spike`), PaddleOCR/PP-OCRv6, PyTorch, Docker Compose, PostgreSQL (inchangé).

**Spec:** `docs/superpowers/specs/2026-12-02-htr-fiabilisation-design.md`

## Global Constraints

- Tout **auto-hébergé** : aucune API cloud, aucune donnée ne sort de la machine.
- **PaddleOCR est le moteur retenu** ; TrOCR n'est qu'un secours conditionnel.
- **WER normalisé** : casse, accents et ponctuation retirés ; apostrophes typographiques (`’`) ramenées à `'` avant normalisation.
- **Gate** : WER normalisé < 30 % **et** zéro fausse validation sur ≥ 20 mots validés vérifiés à la main.
- **Erreur la plus grave** : valider un mot écrit faux. Le doute se compte en faute.
- GPU : **RTX 3070 Ti Laptop 8 Go**, pilote 621.40, exposé aux conteneurs via `--gpus all` (vérifié le 2026-12-02).
- Répondre en français.
- Un seul élève en v1 ; pas d'adaptateur par élève.

## Review Focus

- **Copie penchée, floue ou ombrée** : la reconnaissance doit renvoyer une confiance basse et des mots en « illisible », jamais une sortie vide ni un plantage → testé au Task 2.
- **Image sans aucun texte détecté** : `segment_lines` renvoie 0 ligne, le WER vaut 1,0 et la note 0/20 sans division par zéro → testé au Task 1.
- **Apostrophes typographiques** (`’` dans la référence, `'` dans la copie) : la normalisation doit les traiter comme identiques, sinon le WER est faussé → testé au Task 1.
- **GPU absent du conteneur** : le service `ai` démarre en mode dégradé (`cuda: false`) sans planter le stack → testé au Task 3.
- **Ponctuation et accents dans la mesure** : un WER brut resterait structurellement > 30 % ; le gate doit s'appuyer sur la version normalisée, l'accent étant mesuré à part → testé au Task 1.

---

### Task 1: Instrument d'évaluation (C1)

**Files:**
- Create: `services/ai/spike/eval_htr.py`
- Test: `services/ai/spike/tests/test_eval_htr.py`

**Interfaces:**
- Consumes: `run_htr(image_path: Path, engine: str, model_id: str) -> tuple[str, float]` de `run_spike.py`.
- Produces:
  - `normalize_words(text: str) -> list[str]`
  - `wer(reference: str, hypothesis: str) -> float`
  - `evaluate(image: Path, reference: str, engine: str, model_id: str) -> dict` (clés `engine`, `wer`, `n_words`, `confidence`, `lines`)

- [ ] **Step 1: Écrire les tests (échouants)**

```python
# services/ai/spike/tests/test_eval_htr.py
from eval_htr import normalize_words, wer

def test_normalize_ignores_case_accents_and_punctuation():
    assert normalize_words("Le vestiaire, d’échos !") == ["le", "vestiaire", "echos"]

def test_wer_is_zero_on_identical_text():
    assert wer("le chat est noir", "Le chat est noir.") == 0.0

def test_wer_is_one_on_empty_hypothesis():
    assert wer("le chat", "") == 1.0

def test_wer_counts_one_substitution():
    assert wer("le chat noir", "le chien noir") == 1 / 3
```

- [ ] **Step 2: Lancer, vérifier l'échec**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/test_eval_htr.py -v`
Expected: FAIL (`ModuleNotFoundError: eval_htr`).

- [ ] **Step 3: Implémenter `normalize_words`, `wer`, `evaluate` dans `services/ai/spike/eval_htr.py`**

`normalize_words` : remplace `’` par `'`, met en minuscules, retire tout ce qui n'est pas lettre/chiffre/espace, découpe. `wer` : distance d'édition sur les mots, divisée par la longueur de la référence ; retourne `1.0` si la référence est vide. `evaluate` : appelle `run_htr`, calcule le WER, renvoie le dict.

- [ ] **Step 4: Lancer, vérifier que ça passe**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/test_eval_htr.py -v`
Expected: PASS (4 tests).

- [ ] **Step 5: Commit**

```bash
printf '.venv-spike/\n' >> .gitignore
git add services/ai/spike/eval_htr.py services/ai/spike/tests/test_eval_htr.py .gitignore
git commit -m "feat: HTR evaluation harness with normalized WER"
```

### Task 2: Prétraitement et segmentation (C2)

**Files:**
- Create: `services/ai/spike/preprocess.py`
- Modify: `services/ai/spike/run_spike.py`
- Test: `services/ai/spike/tests/test_preprocess.py`

**Interfaces:**
- Consumes: rien de plus que Pillow et PaddleOCR.
- Produces:
  - `deskew(image: Image.Image) -> Image.Image`
  - `binarize(image: Image.Image) -> Image.Image`
  - `segment_lines(image_path: Path) -> list[Image.Image]`
  - `split_reference(reference: str, n_lines: int) -> list[str]`

- [ ] **Step 1: Écrire les tests (échouants)**

```python
# services/ai/spike/tests/test_preprocess.py
from PIL import Image

from preprocess import deskew, segment_lines, split_reference

def test_split_reference_keeps_every_word():
    parts = split_reference("un deux trois quatre cinq six", 3)
    assert sum(len(p.split()) for p in parts) == 6

def test_split_reference_returns_empty_list_for_zero_lines():
    assert split_reference("un deux", 0) == []

def test_segment_lines_returns_empty_on_blank_page(tmp_path):
    page = tmp_path / "blank.png"
    Image.new("RGB", (200, 200), "white").save(page)
    assert segment_lines(page) == []

def test_deskew_preserves_image_size():
    assert deskew(Image.new("RGB", (120, 80), "white")).size == (120, 80)
```

- [ ] **Step 2: Lancer, vérifier l'échec**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/test_preprocess.py -v`
Expected: FAIL (`ModuleNotFoundError: preprocess`).

- [ ] **Step 3: Implémenter les quatre fonctions dans `services/ai/spike/preprocess.py`**

`segment_lines` s'appuie sur les `dt_polys` de PaddleOCR, recadre chaque boîte et applique `deskew` puis `binarize`. `split_reference` répartit les mots de la référence en `n_lines` segments de taille voisine, dans l'ordre ; renvoie `[]` si `n_lines == 0`.

- [ ] **Step 4: Brancher `segment_lines` dans `run_spike.py`**

Le moteur `paddle` doit transcrire les crops issus de `segment_lines` au lieu de l'image entière.

- [ ] **Step 5: Lancer, vérifier que ça passe**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/ -v`
Expected: PASS (tous les tests, Tasks 1 et 2).

- [ ] **Step 6: Commit**

```bash
git add services/ai/spike/preprocess.py services/ai/spike/run_spike.py services/ai/spike/tests/test_preprocess.py
git commit -m "feat: page preprocessing and line segmentation for HTR"
```

### Task 3: Runtime GPU conteneurisé (C3)

**Files:**
- Modify: `services/ai/Dockerfile`
- Modify: `docker-compose.yml`
- Test: `services/ai/tests/test_health.py`

**Interfaces:**
- Consumes: `GET /health` existant, qui renvoie `{"status": "ok", "cuda": bool}`.
- Produces: service `ai` démarrant avec CUDA quand le GPU est présent, en mode dégradé sinon.

- [ ] **Step 1: Écrire le test de dégradation (échouant)**

```python
# services/ai/tests/test_health.py
def test_health_reports_cuda_flag_without_gpu(monkeypatch):
    monkeypatch.setattr("torch.cuda.is_available", lambda: False)
    from app.main import app
    from fastapi.testclient import TestClient
    assert TestClient(app).get("/health").json()["cuda"] is False
```

- [ ] **Step 2: Lancer, vérifier l'échec**

Run: `docker compose run --rm ai pytest tests/test_health.py -v`
Expected: FAIL (le test de dégradation n'est pas couvert).

- [ ] **Step 3: Implémenter**

Base `nvidia/cuda:12.4.0-runtime-ubuntu22.04` dans `services/ai/Dockerfile`, `torch` en build cu121. Dans `docker-compose.yml`, réserver le GPU pour `ai` via `deploy.resources.reservation.devices` sans rendre le démarrage conditionnel à sa présence.

- [ ] **Step 4: Vérifier CUDA dans le conteneur**

Run: `docker compose exec ai python -c "import torch; print(torch.cuda.is_available())"`
Expected: `True`.

- [ ] **Step 5: Lancer, vérifier que ça passe**

Run: `docker compose run --rm ai pytest tests/ -v`
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add services/ai/Dockerfile docker-compose.yml services/ai/tests/test_health.py
git commit -m "feat: CUDA runtime for the ai service with degraded mode"
```

### Task 4: Boucle de fine-tuning (C4)

**Files:**
- Create: `services/ai/spike/finetune.py`
- Test: `services/ai/spike/tests/test_finetune.py`

**Interfaces:**
- Consumes: `segment_lines` et `split_reference` (Task 2).
- Produces:
  - `build_dataset(pairs: list[tuple[Path, str]], out_dir: Path) -> int` (nombre d'exemples écrits)
  - `train(dataset_dir: Path, out_dir: Path, epochs: int) -> Path`

- [ ] **Step 1: Écrire les tests (échouants)**

```python
# services/ai/spike/tests/test_finetune.py
from finetune import build_dataset

def test_build_dataset_writes_one_example_per_detected_line(tmp_path):
    n = build_dataset([(tmp_path / "copie.jpeg", "un deux trois quatre cinq six")], tmp_path / "ds")
    assert n == 6
```

- [ ] **Step 2: Lancer, vérifier l'échec**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/test_finetune.py -v`
Expected: FAIL (`ModuleNotFoundError: finetune`).

- [ ] **Step 3: Implémenter `build_dataset` et `train` dans `services/ai/spike/finetune.py`**

`build_dataset` segmente chaque image, découpe la référence en autant de lignes et écrit un couple (crop, étiquette) par ligne. `train` lance un fine-tuning LoRA et renvoie le chemin du modèle produit.

- [ ] **Step 4: Lancer, vérifier que ça passe**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/ -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add services/ai/spike/finetune.py services/ai/spike/tests/test_finetune.py
git commit -m "feat: fine-tuning dataset builder and training loop"
```

### Task 5: Alignement strict et gate (C5)

**Files:**
- Create: `services/ai/spike/align.py`
- Test: `services/ai/spike/tests/test_align.py`

**Interfaces:**
- Consumes: `wer` et `normalize_words` (Task 1).
- Produces:
  - `align(reference: str, recognized: str) -> list[dict]` (clés `word`, `status` ∈ {`valide`, `faute`, `illisible`}, `confidence`)
  - `score(verdicts: list[dict]) -> int` (note /20, plancher 0)

- [ ] **Step 1: Écrire les tests (échouants)**

```python
# services/ai/spike/tests/test_align.py
from align import align, score

def test_perfect_copy_scores_twenty():
    v = align("le chat noir", "le chat noir")
    assert all(x["status"] == "valide" for x in v)
    assert score(v) == 20

def test_empty_recognition_scores_zero():
    assert score(align("le chat noir", "")) == 0

def test_doubt_counts_as_fault():
    v = align("le chat noir", "le chat")
    assert v[-1]["status"] in {"faute", "illisible"}
```

- [ ] **Step 2: Lancer, vérifier l'échec**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/test_align.py -v`
Expected: FAIL (`ModuleNotFoundError: align`).

- [ ] **Step 3: Implémenter `align` et `score` dans `services/ai/spike/align.py`**

`align` répartit la reconnaissance sur les mots de la référence et marque `valide` seulement en cas de correspondance nette ; tout doute devient `faute` ou `illisible`. `score` compte une faute par mot non validé, sur 20, plancher 0.

- [ ] **Step 4: Lancer, vérifier que ça passe**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/ -v`
Expected: PASS (tous les tests).

- [ ] **Step 5: Mesurer le gate**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe eval_htr.py --image inputs/copie.jpeg --reference inputs/texte.txt --engine paddle`
Expected: WER normalisé < 30 %. Puis vérifier à la main ≥ 20 mots validés : zéro fausse validation.

- [ ] **Step 6: Commit**

```bash
git add services/ai/spike/align.py services/ai/spike/tests/test_align.py
git commit -m "feat: strict reference alignment and gate check"
```

### Task 6: Protocole d'itération (boucle entraînement / test séparés)

**Files:**
- Create: `services/ai/spike/iterate.py`
- Test: `services/ai/spike/tests/test_iterate.py`

**Interfaces:**
- Consumes: `build_dataset` et `train` (Task 4), `evaluate` (Task 1), `align` et `score` (Task 5).
- Produces:
  - `split_copies(copies: list[Path], ratio: float) -> tuple[list[Path], list[Path]]` (entraînement, test)
  - `append_log(path: Path, record: dict) -> None`
  - `run_iteration(train_copies: list[Path], test_copies: list[Path], out_dir: Path) -> dict` (clés `wer`, `n_test_words`, `model_dir`, `iteration`)

- [ ] **Step 1: Écrire les tests (échouants)**

```python
# services/ai/spike/tests/test_iterate.py
import pytest

from iterate import append_log, split_copies

def test_split_copies_never_leaks_test_into_train(tmp_path):
    copies = [tmp_path / f"c{i}.png" for i in range(4)]
    train, test = split_copies(copies, ratio=0.25)
    assert len(test) == 1
    assert set(train).isdisjoint(test)

def test_split_copies_refuses_a_single_copy(tmp_path):
    with pytest.raises(ValueError):
        split_copies([tmp_path / "only.png"], ratio=0.25)

def test_append_log_writes_one_line_per_iteration(tmp_path):
    log = tmp_path / "iterations.jsonl"
    append_log(log, {"iteration": 1, "wer": 0.42})
    append_log(log, {"iteration": 2, "wer": 0.31})
    assert len(log.read_text(encoding="utf-8").strip().splitlines()) == 2
```

- [ ] **Step 2: Lancer, vérifier l'échec**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/test_iterate.py -v`
Expected: FAIL (`ModuleNotFoundError: iterate`).

- [ ] **Step 3: Implémenter les trois fonctions dans `services/ai/spike/iterate.py`**

`split_copies` tire au sort la part de test, garantit au moins une copie de test et lève `ValueError` s'il n'y a qu'une copie — une boucle honnête exige du jamais-vu. `run_iteration` enchaîne `build_dataset` sur l'entraînement, `train`, puis `evaluate` sur chaque copie de test, et renvoie le WER agrégé. `append_log` ajoute une ligne JSON.

- [ ] **Step 4: Lancer, vérifier que ça passe**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe -m pytest tests/ -v`
Expected: PASS (tous les tests).

- [ ] **Step 5: Vérifier la séparation sur un vrai corpus**

Run: `cd services/ai/spike && ../../.venv-spike/Scripts/python.exe iterate.py --copies-dir inputs --ratio 0.25`
Expected: au moins 2 copies requises ; avec une seule copie, message d'erreur explicite et exit code 2.

- [ ] **Step 6: Commit**

```bash
git add services/ai/spike/iterate.py services/ai/spike/tests/test_iterate.py
git commit -m "feat: iteration protocol with held-out test copies"
```

## Notes pour l'exécution

- Le gate (Task 5, Step 5) est un **point d'arrêt** : s'il n'est pas atteint, ne pas construire les Plans 2+ et rediscuter avec l'utilisateur.
- C4 ne peut pas s'entraîner sur la copie unique sans sur-ajustement : `build_dataset` et `train` se testent sur des données synthétiques, l'entraînement réel attend un corpus de plusieurs copies.
- **Protocole d'itération** : chaque boucle se mesure sur des copies jamais vues (Task 6). Un WER qui baisse sur la copie d'entraînement ne prouve rien.
- Les fichiers de diagnostic temporaires ne sont pas versionnés ; `.venv-spike/` doit figurer au `.gitignore`.