"""Checks for the harness mechanisms. No model, no network.

The ablation is only valid if (1) the baseline is exactly AgentBoard's
VanillaAgent and (2) turning one flag off removes exactly that component's
mechanism. These tests check both with a scripted fake model.

Run:  python -m pytest -q      (needs the AgentBoard checkout in third_party/)
"""
import pytest

from slm_harness import agentboard as ab
from slm_harness.agent import make_harness_agent_class
from slm_harness.config import HarnessConfig
from slm_harness.profiles import babyai

OBS_BALL = ("In front of you in this room, you can see several objects: There is a red ball 1 "
            "2 steps in front of you. The room has walls around you. You are facing a wall 3 "
            "steps away. You are not carrying anything.")
OBS_WALL = ("In front of you in this room, you can see several objects: The room has walls "
            "around you. You are facing a wall 1 steps away. You are carrying a blue key.")


class FakeLLM:
    engine = "fake"
    context_length = 8192
    max_tokens = 100

    def __init__(self, outputs):
        self.outputs = list(outputs)
        self.prompts = []
        self.systems = []

    def generate(self, system, prompt):
        self.systems.append(system)
        self.prompts.append(prompt)
        return True, self.outputs.pop(0)

    def num_tokens_from_messages(self, messages):
        return sum(len(m["content"]) // 4 for m in messages)


@pytest.fixture(scope="module")
def classes():
    Vanilla = ab.vanilla_agent_class()
    return Vanilla, make_harness_agent_class(Vanilla)


def make(classes, preset, outputs, obs=OBS_BALL):
    _, Harness = classes
    llm = FakeLLM(outputs)
    agent = Harness(llm, HarnessConfig.preset(preset), babyai, **ab.agent_kwargs("babyai"))
    agent.reset("go to the red ball", obs)
    return agent, llm


# ---------------------------------------------------------------- baseline
def test_baseline_is_vanilla_agent(classes):
    Vanilla, _ = classes
    v_llm = FakeLLM(["Action: go to red ball 1"])
    vanilla = Vanilla(v_llm, **ab.agent_kwargs("babyai"))
    vanilla.reset("go to the red ball", OBS_BALL)
    h, h_llm = make(classes, "baseline", ["Action: go to red ball 1"])
    assert vanilla.run() == h.run()
    assert v_llm.prompts == h_llm.prompts
    assert v_llm.systems == h_llm.systems


def test_baseline_does_not_gate(classes):
    h, llm = make(classes, "baseline", ["go to purple box 9"])
    assert h.run() == (True, "go to purple box 9")
    assert len(llm.prompts) == 1


# ---------------------------------------------------------------- T
def test_T_rejects_malformed_then_accepts(classes):
    h, llm = make(classes, "full", ["toggle and go through door to red ball 1", "go to red ball 1"])
    assert h.run() == (True, "go to red ball 1")
    assert len(llm.prompts) == 2
    assert "[not executed]" in llm.prompts[1]


def test_T_rejects_object_not_in_observation(classes):
    h, llm = make(classes, "full", ["go to green box 1", "go to red ball 1"])
    assert h.run()[1] == "go to red ball 1"
    assert "not in the latest observation" in llm.prompts[1]


def test_T_sends_last_proposal_when_retries_run_out(classes):
    h, llm = make(classes, "full", ["fly away", "fly away", "fly away"])
    assert h.run()[1] == "fly away"
    assert len(llm.prompts) == 3


def test_T_canonicalizes_valid_action(classes):
    h, _ = make(classes, "full", ["Go To Red Ball 1."])
    assert h.run()[1] == "go to red ball 1"


def test_T_sends_the_verb_the_environment_accepts(classes):
    h, _ = make(classes, "full", ["pick up red ball 1"])
    assert h.run()[1] == "pickup red ball 1"


def test_T_accepts_doors_with_state(classes):
    obs = OBS_BALL.replace("There is a red ball 1", "There is a red closed door 1")
    h, llm = make(classes, "full", ["go to red closed door 1"], obs=obs)
    assert h.run()[1] == "go to red closed door 1"
    assert len(llm.prompts) == 1


def test_minus_T_disables_grammar_and_grounding(classes):
    h, llm = make(classes, "minus_T", ["go to green box 1"])
    assert h.run()[1] == "go to green box 1"
    assert len(llm.prompts) == 1


# ---------------------------------------------------------------- L
def test_L_blocks_pick_up_while_carrying(classes):
    obs = OBS_BALL.replace("You are not carrying anything.", "You are carrying a blue key.")
    h, llm = make(classes, "full", ["pick up red ball 1", "drop"], obs=obs)
    assert h.run()[1] == "drop"
    assert "already carrying" in llm.prompts[1]


OBS_BALL_IN_FRONT = ("In front of you in this room, you can see several objects: There is a "
                     "yellow ball 1 right in front of you 1 steps away.  The room has walls "
                     "around you. You are facing a wall 4 steps away. You are carrying a blue key.")


def test_L_blocks_drop_with_an_object_in_front(classes):
    h, llm = make(classes, "full", ["drop", "turn left"], obs=OBS_BALL_IN_FRONT)
    assert h.run()[1] == "turn left"
    assert "yellow ball is right in front of you" in llm.prompts[1]


def test_L_blocks_drop_facing_a_wall(classes):
    h, llm = make(classes, "full", ["drop blue key 1", "turn right"], obs=OBS_WALL)
    assert h.run()[1] == "turn right"
    assert "facing a wall" in llm.prompts[1]


def test_L_allows_drop_when_the_object_is_further_or_a_door(classes):
    further = OBS_BALL_IN_FRONT.replace("in front of you 1 steps", "in front of you 2 steps")
    door = OBS_BALL_IN_FRONT.replace("yellow ball 1", "yellow closed door 1")
    for obs in (further, door):
        h, llm = make(classes, "full", ["drop"], obs=obs)
        assert h.run()[1] == "drop"
        assert len(llm.prompts) == 1


OBS_DOORS = ("In front of you in this room, you can see several objects: There is a red closed "
             "door 1 2 steps in front of you and 1 steps to your right.  There is a yellow "
             "locked door 1 3 steps in front of you and 1 steps to your left.  There is a blue "
             "open door 1 4 steps in front of you and 2 steps to your left.  The room has walls "
             "around you. You are facing a wall 5 steps away. You are carrying a blue key.")


def test_L_closed_door_needs_toggle(classes):
    h, llm = make(classes, "full", ["go through red closed door 1",
                                    "toggle and go through red closed door 1"], obs=OBS_DOORS)
    assert h.run()[1] == "toggle and go through red closed door 1"
    assert "'toggle and go through red closed door 1'" in llm.prompts[1]


def test_L_locked_door_needs_a_key_of_its_colour(classes):
    h, llm = make(classes, "full", ["toggle and go through yellow locked door 1", "turn left"],
                  obs=OBS_DOORS)
    assert h.run()[1] == "turn left"
    assert "carrying the blue key" in llm.prompts[1]
    h, llm = make(classes, "full", ["go through yellow locked door 1", "turn left"], obs=OBS_DOORS)
    assert h.run()[1] == "turn left"
    assert "yellow door is locked" in llm.prompts[1]


def test_L_allows_valid_door_actions(classes):
    keyed = OBS_DOORS.replace("carrying a blue key", "carrying a yellow key")
    for action, obs in [("go through blue open door 1", OBS_DOORS),
                        ("toggle and go through red closed door 1", OBS_DOORS),
                        ("toggle and go through yellow locked door 1", keyed)]:
        h, llm = make(classes, "full", [action], obs=obs)
        assert h.run()[1] == action
        assert len(llm.prompts) == 1


def test_minus_L_allows_drop_in_front(classes):
    h, llm = make(classes, "minus_L", ["drop"], obs=OBS_BALL_IN_FRONT)
    assert h.run()[1] == "drop"
    assert len(llm.prompts) == 1


def test_minus_L_allows_it(classes):
    obs = OBS_BALL.replace("You are not carrying anything.", "You are carrying a blue key.")
    h, llm = make(classes, "minus_L", ["pick up red ball 1"], obs=obs)
    assert h.run()[1] == "pickup red ball 1"     # T still canonicalizes; L does not block
    assert len(llm.prompts) == 1


# ---------------------------------------------------------------- E
def _two_failed_forwards(h):
    for _ in range(2):
        h.update("move forward", "There is a barrier in front of you, you can't move forward.")


def test_E_notes_a_repeated_failure(classes):
    h, llm = make(classes, "full", ["turn left"])
    _two_failed_forwards(h)
    h.run()
    assert "failed twice in a row" in llm.prompts[0]


def test_E_notes_turning_in_a_circle(classes):
    h, llm = make(classes, "full", ["move forward"])
    for obs in ("view B", "view C", "view D", OBS_BALL):   # 4 right turns -> back to start
        h.update("turn right", obs)
    h.run()
    assert "went in a circle" in llm.prompts[0]


def test_E_does_not_flag_walking_forward(classes):
    h, llm = make(classes, "full", ["move forward"])
    for i in range(4):
        h.update("move forward", f"corridor view {i}")
    h.run()
    assert "[Note]" not in llm.prompts[0]


def test_minus_E_has_no_repeat_note(classes):
    h, llm = make(classes, "minus_E", ["turn left"])
    _two_failed_forwards(h)
    h.run()
    assert "[Note]" not in llm.prompts[0]


# ---------------------------------------------------------------- S and C
def test_S_adds_state_summary(classes):
    h, llm = make(classes, "full", ["go to red ball 1"])
    h.run()
    assert "[State]" in llm.prompts[0] and "red ball 1" in llm.prompts[0]


def test_minus_S_has_no_state_summary(classes):
    h, llm = make(classes, "minus_S", ["go to red ball 1"])
    h.run()
    assert "[State]" not in llm.prompts[0]


def test_C_adds_operating_notes_and_compacts(classes):
    h, llm = make(classes, "full", ["turn left"])
    for i in range(20):
        h.update("turn left", f"observation {i}")
    h.run()
    assert "Rules for choosing an action" in llm.systems[0]
    assert "earlier steps omitted" in llm.prompts[0]


def test_minus_C_keeps_full_history_and_no_notes(classes):
    h, llm = make(classes, "minus_C", ["turn left"])
    for i in range(20):
        h.update("turn left", f"observation {i}")
    h.run()
    assert "Rules for choosing an action" not in llm.systems[0]
    assert "earlier steps omitted" not in llm.prompts[0]
    assert "observation 0" in llm.prompts[0]


# ---------------------------------------------------------------- profile
@pytest.mark.parametrize("action,ok", [
    ("go to red ball 1", True), ("pick up blue key 2", True), ("turn left", True),
    ("toggle and go through yellow door 1", True), ("check valid actions", True),
    ("Go To Red Ball 1.", True), ("go to red ball", False), ("walk north", False),
    ("pickup red ball 1", True), ("go to blue locked door 1", True), ("drop red key 1", True),
    ("toggle and go through green closed door 2", True),
])
def test_profile_grammar(action, ok):
    assert babyai.parse(action)[0] is ok


def test_T_repairs_drop_with_an_object(classes):
    obs = OBS_BALL.replace("You are not carrying anything.", "You are carrying a blue key.")
    h, _ = make(classes, "full", ["drop blue key 1"], obs=obs)
    assert h.run()[1] == "drop"


def test_T_grounds_against_last_view_after_a_failed_action(classes):
    h, llm = make(classes, "full", ["go to red ball 1"])
    h.update("walk north", "The action is not recognized. Please check valid actions.")
    assert h.run()[1] == "go to red ball 1"
    assert len(llm.prompts) == 1
