"""The fixed AgentBoard action parser must parse every non-crashing output exactly
as the original does, and must not crash where the original did."""
import json
from pathlib import Path

import pytest

from slm_harness import agentboard as ab

ROOT = Path(__file__).resolve().parents[1]
CRASH = "Action:\nThe next action:\nmove forward"


@pytest.fixture(scope="module")
def vanilla():
    return ab.vanilla_agent_class()


def test_patch_is_installed(vanilla):
    assert vanilla.action_parser_for_special_llms is ab.parse_action_fixed


def test_original_crashes_and_fixed_does_not(vanilla):
    with pytest.raises(ValueError):
        vanilla._original_action_parser(None, CRASH)
    assert ab.parse_action_fixed(None, CRASH) == "move forward"


def _recorded_outputs():
    outs = set()
    for f in ROOT.glob("results/**/trace.jsonl"):
        for line in f.read_text().splitlines():
            raw = json.loads(line).get("raw_output")
            if raw:
                outs.add(raw)
    return sorted(outs)


SYNTHETIC = ["turn left", "Action: turn left", "Thought: x\nAction: go to red ball 1",
             "The next action is to pick up the key", "next action:\n\nmove forward",
             "Action:", "My action is to toggle", "check valid actions", "",
             "Action: \nAction: drop", "Here is the next action to take:\ngo to grey box 1",
             "call tool with action input: x"]


def test_fixed_matches_original_wherever_original_works(vanilla):
    outputs = _recorded_outputs() + SYNTHETIC
    assert len(outputs) > 200
    compared = 0
    for raw in outputs:
        try:
            expected = vanilla._original_action_parser(None, raw)
        except ValueError:
            continue
        assert ab.parse_action_fixed(None, raw) == expected, raw
        compared += 1
    assert compared > 200
