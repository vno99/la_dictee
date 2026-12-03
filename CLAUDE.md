# la_dictee — règles projet

## Spike HTR/TTS (`services/ai/spike/`)

**Ne jamais appeler `Read` sur une image** (`.jpeg`, `.png`, `.webp`, `.bmp`, `.tif`, `.tiff`) de `services/ai/spike/inputs/`.

La session peut tourner sur un modèle sans vision (ex. endpoint gratuit non-vision). Lire une image
insère un bloc `image` dans la requête API → `400 No endpoints found that support image input` →
le tour échoue et la session devient inutilisable.

**À la place**, passer par le script local, qui fait la HTR hors-ligne :

```bash
python services/ai/spike/run_spike.py            # moteur qwen-local
python services/ai/spike/eval_htr.py --image inputs/copie.jpeg --reference inputs/texte.txt
```

Puis lire `services/ai/spike/REPORT.md` (texte reconnu + rapport).

### Moteur retenu

**Qwen3-VL-8B Q4_K_M via `llama-cpp-python`**, dans le conteneur `ai`. Aucune dépendance à Ollama ni à l'hôte
hormis Docker et le pilote NVIDIA. Les autres moteurs (PaddleOCR, TrOCR, DeepSeek-OCR, LightOnOCR) ont été
retirés : WER mesuré 5,9 % contre 48,5 % à 86,5 % pour les autres.

`llama-cpp-python` n'expose pas de confiance calibrée : la valeur vaut `0.0` et le gate « fausses validations »
se vérifie à la main sur un échantillon de mots.

### Dépendances

Hôte (venv `.venv-spike/`) ou conteneur : `pillow`, `pytest`, `huggingface_hub`, et `llama-cpp-python`
installé à part dans l'image (roue CUDA précompilée).

## Général

- Répondre en français.
- Ne pas afficher de secrets (clés API, `.env`) dans les réponses ou les logs.
- Latence de correction non contraignante : une correction peut prendre jusqu'à une semaine.