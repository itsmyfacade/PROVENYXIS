import os
import sys

from scripts.host_acceptance import run_stage


def test_argument_array_preserves_spaces_and_quotes(tmp_path):
    question = 'Why did "the partner" receive HTTP 403 after deployment?'
    result = run_stage(
        "argument-boundary",
        [sys.executable, "-c", "import sys; print(sys.argv[1])", question],
        os.environ.copy(),
        tmp_path,
        tmp_path,
        10,
    )
    assert result["exit_code"] == 0
    assert question in (tmp_path / "argument-boundary.stdout.log").read_text(encoding="utf-8")
