"""The validator must fail a run whose harness rejected a valid action."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from smoke import check  # noqa: E402
from slm_harness.profiles import babyai  # noqa: E402


def _write(d, examples, trace):
    d.mkdir()
    (d / "examples.jsonl").write_text("\n".join(json.dumps(e) for e in examples))
    (d / "trace.jsonl").write_text("\n".join(json.dumps(t) for t in trace))
    (d / "summary.json").write_text(json.dumps({"ids": [e["id"] for e in examples]}))


def _statuses(results):
    return {name: status for name, status, _ in results}


def test_false_positive_fails(tmp_path):
    ex = [{"id": 0, "steps": 1}]
    tr = [{"episode": 0, "step": 0, "action": "go to red closed door 1", "llm_ok": True,
           "rejected": ["go to red closed door 1"],
           "rejected_but_valid": ["go to red closed door 1"]}]
    _write(tmp_path / "run", ex, tr)
    assert _statuses(check(tmp_path / "run", "full", babyai)[0])["no-false-positives"] == "FAIL"


def test_clean_run_passes(tmp_path):
    ex = [{"id": 0, "steps": 2}]
    tr = [{"episode": 0, "step": s, "action": "turn left", "llm_ok": True, "rejected": [],
           "rejected_but_valid": []} for s in range(2)]
    _write(tmp_path / "run", ex, tr)
    st = _statuses(check(tmp_path / "run", "baseline", babyai)[0])
    assert set(st.values()) == {"PASS"}


def test_trace_mismatch_fails(tmp_path):
    ex = [{"id": 0, "steps": 3}]
    tr = [{"episode": 0, "step": 0, "action": "turn left", "llm_ok": True, "rejected": []}]
    _write(tmp_path / "run", ex, tr)
    assert _statuses(check(tmp_path / "run", "full", babyai)[0])["trace"] == "FAIL"
