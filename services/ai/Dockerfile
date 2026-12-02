FROM nvidia/cuda:12.4.0-runtime-ubuntu22.04

WORKDIR /app
ENV PYTHONPATH=/app

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
       python3 python3-pip python-is-python3 python3-dev build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt \
    --extra-index-url https://download.pytorch.org/whl/cu121

# llama-cpp-python : roue CUDA précompilée (la compilation depuis les sources
# est trop longue pour un build d'image).
RUN pip3 install --no-cache-dir llama-cpp-python \
    --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cu121

COPY app ./app
COPY tests ./tests
# Le garde du spike doit pouvoir s'exécuter dans le conteneur (test_spike_guard).
# Seul le script est copié : les copies d'élèves ne sont pas embarquées.
COPY spike/run_spike.py ./spike/run_spike.py

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]