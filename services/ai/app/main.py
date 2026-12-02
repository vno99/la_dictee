from fastapi import FastAPI

try:
    import torch

    CUDA_AVAILABLE = torch.cuda.is_available()
except ImportError:
    # Mode dégradé : torch absent (ou install sans CUDA) -> pas de GPU.
    CUDA_AVAILABLE = False

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok", "cuda": CUDA_AVAILABLE}