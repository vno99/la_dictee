# La Dictée

Outil **familial** d'entraînement à la dictée manuscrite. L'élève écrit sous la dictée, photographie sa copie,
et l'outil affiche une correction : texte de référence en regard, fautes surlignées et catégorisées.

Tout est **auto-hébergé** — aucune donnée ne sort de la machine.

## Stack

| Couche | Techno |
|---|---|
| Front | Next.js 16 (App Router), TypeScript |
| Base | PostgreSQL 16 |
| Services IA | Python, conteneur CUDA |
| Assemblage | Docker Compose |

## Démarrage

```bash
docker compose up -d
```

| Service | Port |
|---|---|
| `web` | 3300 |
| `db` | 5438 |
| `ai` | 8300 (`GET /health` → `{"status": "ok", "cuda": bool}`) |

## Spike HTR/TTS

Le prototype de faisabilité vit sous `services/ai/spike/`. Il est **jetable** : seul le verdict compte.

```bash
python services/ai/spike/run_spike.py
python services/ai/spike/eval_htr.py --image inputs/copie.jpeg --reference inputs/texte.txt
```

**Verdict (2026-12-02) : GO.** Qwen3-VL-8B Q4_K_M via `llama-cpp-python` atteint un WER normalisé de
5,9 % sur la copie de référence, avec zéro fausse validation — les quatre écarts sont des mots corrects
mal lus. Les autres moteurs testés (PaddleOCR 66 %, DeepSeek-OCR 49 %, TrOCR 87 %) ne passaient pas
le gate de 30 %.

## Documentation

- Conception : `docs/superpowers/specs/2026-12-01-dictee-design.md`
- Fiabilisation HTR : `docs/superpowers/specs/2026-12-02-htr-fiabilisation-design.md`
- Plan d'exécution : `docs/superpowers/plans/2026-12-02-htr-fiabilisation.md`