import os
import subprocess
import sys
from pathlib import Path

AI_DIR = Path(__file__).resolve().parent.parent


def test_spike_exits_2_when_inputs_missing(tmp_path):
    """Sans image ni .txt de référence, le spike doit sortir en code 2 avec un
    message clair (pas de traceback)."""
    env = {**os.environ, "SPIKE_INPUTS_DIR": str(tmp_path)}
    r = subprocess.run(
        [sys.executable, "spike/run_spike.py"],
        cwd=str(AI_DIR),
        env=env,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 2
    combined = (r.stdout + r.stderr).lower()
    assert "inputs" in combined
    assert "traceback" not in combined