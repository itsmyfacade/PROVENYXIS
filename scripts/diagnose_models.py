"""Run bounded, isolated import/model stages without changing the environment."""

from __future__ import annotations

import subprocess
import sys
import time

STAGES = [
    ("numpy", "import numpy; print(numpy.__version__)"),
    ("torch", "import torch; print(torch.__version__)"),
    ("transformers", "import transformers; print(transformers.__version__)"),
    ("sentence_transformers", "import sentence_transformers; print(sentence_transformers.__version__)"),
    (
        "model_config_local",
        "from transformers import AutoConfig; print(AutoConfig.from_pretrained('sentence-transformers/all-MiniLM-L6-v2', local_files_only=True).model_type)",
    ),
]


for name, code in STAGES:
    started = time.perf_counter()
    try:
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        detail = (result.stdout + result.stderr).strip().replace("\n", " ")
        print({"stage": name, "exit": result.returncode, "seconds": round(time.perf_counter() - started, 2), "detail": detail[-500:]})
    except subprocess.TimeoutExpired:
        print({"stage": name, "status": "timeout", "seconds": round(time.perf_counter() - started, 2)})
