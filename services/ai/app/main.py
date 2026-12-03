from fastapi import FastAPI

try:
    import torch
except ImportError:  # Mode dégradé : torch absent -> pas de GPU.
    torch = None

app = FastAPI()


@app.get("/health")
def health():
    # Calculé à la requête : le drapeau doit refléter l'état courant du
    # conteneur, pas celui du moment de l'import.
    cuda = bool(torch is not None and torch.cuda.is_available())
    return {"status": "ok", "cuda": cuda}