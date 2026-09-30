"""Domain profile for AgentBoard's BabyAI environment.

A profile holds only facts the environment itself states to the agent: the
action grammar from the task instruction, how objects are named in
observations, and preconditions the environment enforces. The harness
mechanisms (slm_harness/agent.py) are written against this interface and never
mention BabyAI directly.
"""
import os
import re

NAME = "babyai"

COLORS = r"(?:red|green|blue|purple|yellow|grey)"
KINDS = r"(?:ball|box|key|door)"
# Doors carry their state in their name: "red closed door 1", "blue locked door 2".
OBJ = rf"{COLORS} (?:(?:open |closed |locked )?door|ball|box|key) \d+"

# The instruction lists these commands; "check valid actions" is the help
# command the benchmark adds to every prompt.
ACTION_PATTERNS = [
    r"turn left", r"turn right", r"move forward", r"drop(?: .+)?", r"toggle",
    r"check valid actions", r"check available actions",
    rf"go to (?P<obj>{OBJ})",
    rf"(?:pick up|pickup) (?P<obj>{OBJ})",
    rf"go through (?P<obj>{COLORS} (?:open |closed |locked )?door \d+)",
    rf"toggle and go through (?P<obj>{COLORS} (?:open |closed |locked )?door \d+)",
]
_ACTION_RES = [re.compile(p + r"$") for p in ACTION_PATTERNS]

OBJ_RE = re.compile(OBJ)
CARRYING_RE = re.compile(rf"You are carrying (?:a |an |the )?({COLORS} {KINDS})")

# Benchmark quirk: the task instruction tells the model to write
# "pick up <obj> <id>", but the environment only accepts "pickup <obj> <id>"
# (the spelling it shows after "check valid actions"). T sends the spelling the
# environment accepts. This is reported separately from the other effects.
# Set SLM_NO_QUIRK=1 to switch this rewrite off and measure how much of the
# harness's effect comes from it alone.
QUIRK_REWRITES = ([] if os.environ.get("SLM_NO_QUIRK") == "1"
                  else [(re.compile(r"^pick up "), "pickup ")])

# "drop" takes no object in this environment; models often write "drop red key 1".
GRAMMAR_REWRITES = [(re.compile(r"^drop .+$"), "drop")]

# Short, generic operating notes (component C). They restate the rules of the
# task; they contain no solution and nothing specific to a task instance.
OPERATING_NOTES = (
    "Rules for choosing an action:\n"
    "- Reply with exactly one action from the list, written exactly as listed, and nothing else.\n"
    "- Refer to objects exactly as the latest observation names them, including the number "
    "(for example 'go to red ball 1').\n"
    "- You can only go to or pick up objects that the latest observation mentions. If the object "
    "you need is not visible, turn or move to look for it.\n"
    "- If an action does not change the observation, do not repeat it; try a different one."
)


def normalize(action):
    return " ".join(action.lower().strip().strip(".").split())


def canonical(action):
    """The spelling the environment accepts for a well-formed action."""
    a = normalize(action)
    for rx, repl in QUIRK_REWRITES + GRAMMAR_REWRITES:
        a = rx.sub(repl, a)
    return a


def parse(action):
    """Return (is_well_formed, referenced_object or None)."""
    a = normalize(action)
    for rx in _ACTION_RES:
        m = rx.match(a)
        if m:
            return True, m.groupdict().get("obj")
    return False, None


def visible_objects(observation):
    return set(OBJ_RE.findall(observation.lower()))


def carrying(observation):
    m = CARRYING_RE.search(observation)
    return m.group(1) if m else None


def precondition_violation(action, observation):
    """Rules the environment enforces, checked before the step is spent (L)."""
    a = normalize(action)
    held = carrying(observation)
    if (a.startswith("pick up") or a.startswith("pickup")) and held:
        return (f"you are already carrying the {held}. Drop it first "
                "(action: drop) before picking up something else.")
    if a.startswith("drop") and "You are not carrying anything" in observation:
        return "you are not carrying anything, so there is nothing to drop."
    return None


def state_summary(observations, failed_actions):
    """Compact state for the state store (S): what is known now, not the whole history."""
    last = current_view(observations)
    held = carrying(last)
    seen = []
    for obs in observations:
        for o in sorted(visible_objects(obs)):
            name = o.rsplit(" ", 1)[0]
            if name not in seen:
                seen.append(name)
    parts = [f"You are carrying: {held or 'nothing'}."]
    if seen:
        parts.append("Objects seen so far in this episode: " + ", ".join(seen) + ".")
    visible = sorted(visible_objects(last))
    parts.append("Visible now (usable in go to / pick up): "
                 + (", ".join(visible) if visible else "none") + ".")
    if failed_actions:
        parts.append("Actions that already failed here: " + ", ".join(failed_actions[-4:]) + ".")
    return " ".join(parts)


# Observations the environment returns when an action did not work.
FAILURE_MARKERS = (
    "The action is not recognized",
    "You cannot",
    "No change in state",
    "There is a barrier in front of you",
)


def action_failed(observation):
    return any(m in observation for m in FAILURE_MARKERS)


NON_VIEW_PREFIXES = ("You can take the following actions",)


def current_view(observations):
    """The latest observation that describes the surroundings.

    After a failed action the environment returns only an error message
    ("The action is not recognized", "No change in state.") and the agent's
    view is unchanged, so checks must use the last real description. Using the
    error message caused 6 false-positive rejections in the v2 112-task run.
    """
    for obs in reversed(observations):
        if not action_failed(obs) and not obs.startswith(NON_VIEW_PREFIXES):
            return obs
    return observations[-1] if observations else ""
