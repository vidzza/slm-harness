"""Harness components (v0.1) — the behaviors that the flags in config.py switch on.

These operate on top of tau2-bench's message stream, so they are deliberately
safe (they never remove tools or drop messages, which would break the task).
Mapping to the thesis:
  C (context manager)  -> OPERATING_TIPS injection + compact()
  E (execution loop)   -> is_repeat() detection + LOOP_NUDGE
  T (tool registry)    -> tool_reminder() (names in context; no unsafe removal in v0.1)
  L/V (hooks/eval)     -> handled by the agent's JSONL logging
"""
import json
import re

# --- C: reusable operating notes injected into the system prompt --------------
OPERATING_TIPS = """<operating_tips>
Follow this procedure strictly:
1. AUTHENTICATE FIRST. Before any lookup or action, ask the user for their email
   (or full name + zip) and authenticate them. Never take an action for an
   unauthenticated user.
2. NEVER GUESS IDENTIFIERS. Do not invent or assume order ids, item ids, or
   payment ids. Always obtain them by asking the user and by calling the
   appropriate lookup tool. If you don't have a required id, ask the user for it.
3. Retrieve the relevant record (order, reservation, account) with a lookup tool,
   then REUSE the ids it returns. Do not re-fetch data you already have.
4. Check the policy BEFORE any write/modify/refund/cancel action, and confirm the
   details with the user before finalizing.
5. Make at most ONE tool call per turn. If a tool returns an error, READ it and
   fix the arguments; do not repeat the same failing call.
6. Do NOT transfer to a human agent unless the policy explicitly requires it or
   the user asks. Giving up early is a failure; work the problem step by step.
7. When the task is complete, tell the user clearly and stop.
</operating_tips>""".strip()

# --- T: a reminder of available tool names (no removal in v0.1) ----------------
_TOOL_REMINDER = (
    "<available_tools>\n"
    "Use these exact tool names; pick the most specific tool for the step:\n{names}\n"
    "</available_tools>"
)

# --- E: nudge appended to the system prompt when a repeat is detected ----------
LOOP_NUDGE = (
    "[loop-control] You just repeated the same tool call with the same arguments. "
    "Do NOT repeat it again. Either try a different tool or arguments, or send a "
    "message to the user."
)

# --- L: authentication guardrail (retail) --------------------------------------
# The observed baseline failure is: the model jumps straight to a write action
# with invented ids, without authenticating the user first. The guardrail blocks
# any write action until the user has been authenticated, and instead asks the
# user for their email. This enforces the policy order: authenticate -> look up
# -> act. (Component L: policy enforcement.)
AUTH_TOOLS = {"find_user_id_by_email", "find_user_id_by_name_zip"}
WRITE_TOOLS = {
    "exchange_delivered_order_items",
    "cancel_pending_order",
    "return_delivered_order_items",
    "modify_pending_order_items",
    "modify_pending_order_address",
    "modify_pending_order_payment",
    "modify_user_address",
}
AUTH_REQUEST_TEXT = (
    "Before I can make any changes to your account or orders, I need to verify "
    "your identity. Could you please provide the email address on your account? "
    "If you don't know it, share your full name and zip code instead."
)


def _attempted_auth(messages) -> bool:
    """True if the agent has already tried to identify the user."""
    for m in messages:
        for c in (getattr(m, "tool_calls", None) or []):
            if getattr(c, "name", None) in AUTH_TOOLS:
                return True
    return False


def proposes_write(assistant_message) -> bool:
    for c in (getattr(assistant_message, "tool_calls", None) or []):
        if getattr(c, "name", None) in WRITE_TOOLS:
            return True
    return False


def should_gate_auth(messages, assistant_message) -> bool:
    """Fire the guardrail: a write action is proposed before any authentication."""
    return proposes_write(assistant_message) and not _attempted_auth(messages)


# --- L: conversation guardrails (fix the two observed failure modes) -----------
LOOKUP_TOOLS = {"get_order_details", "get_user_details"}
GIVEUP_TOOL = "transfer_to_human_agents"

GREETING_TEXT = (
    "Hello! I'd be happy to help. To locate your account, could you please provide "
    "the email address on file (or your full name and zip code), and tell me exactly "
    "what you'd like to do?"
)
NO_GIVEUP_TEXT = (
    "Let's not transfer to a human yet. First authenticate the user (ask for their "
    "email), then look up the relevant order with get_order_details, and proceed "
    "with the requested action step by step."
)


def _has_assistant_turn(messages) -> bool:
    return any(getattr(m, "role", None) == "assistant" for m in messages)


def _did_lookup(messages) -> bool:
    for m in messages:
        for c in (getattr(m, "tool_calls", None) or []):
            if getattr(c, "name", None) in LOOKUP_TOOLS:
                return True
    return False


def proposes_giveup(assistant_message) -> bool:
    for c in (getattr(assistant_message, "tool_calls", None) or []):
        if getattr(c, "name", None) == GIVEUP_TOOL:
            return True
    return False


def gate_first_turn(messages, assistant_message) -> bool:
    """The very first agent action is a tool call instead of greeting the user."""
    return (not _has_assistant_turn(messages)) and bool(
        getattr(assistant_message, "tool_calls", None)
    )


def gate_premature_giveup(messages, assistant_message) -> bool:
    """The agent tries to give up before it has even looked up the order."""
    return proposes_giveup(assistant_message) and not _did_lookup(messages)


# --- T: argument grounding (stop the model from inventing ids) ------------------
# The core failure: the model invents emails ("user@example.com") and order ids
# ("#W0000001") instead of obtaining them. Grounding blocks any tool call whose
# id-like arguments were never provided by the user or returned by a tool.
ORDER_RE = re.compile(r"#W\d+")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")

ORDER_GROUNDING_TEXT = (
    "You referenced an order id you have not looked up — do NOT guess order ids. "
    "First call get_user_details with the user's id to see their real orders, then "
    "use an actual order id from that result. If you still can't find it, ask the user."
)
EMAIL_GROUNDING_TEXT = (
    "Do NOT guess the user's email. Ask the user to provide their email address, "
    "then call find_user_id_by_email with exactly what they give you."
)


def _collect(messages, roles, regex):
    vals = set()
    for m in messages:
        if getattr(m, "role", None) in roles:
            c = getattr(m, "content", None)
            if isinstance(c, str):
                vals.update(regex.findall(c))
    return vals


def _calls(assistant_message):
    for c in (getattr(assistant_message, "tool_calls", None) or []):
        yield getattr(c, "name", None), (getattr(c, "arguments", None) or {})


def gate_guessed_email(messages, assistant_message) -> bool:
    """An auth call uses an email the user never provided."""
    known = _collect(messages, ("user",), EMAIL_RE)
    for name, args in _calls(assistant_message):
        if name in AUTH_TOOLS:
            for v in args.values():
                if isinstance(v, str) and EMAIL_RE.fullmatch(v) and v not in known:
                    return True
    return False


def gate_bad_order_id(messages, assistant_message) -> bool:
    """A call uses an order id that was never returned by a prior tool result."""
    known = _collect(messages, ("tool",), ORDER_RE)
    for name, args in _calls(assistant_message):
        for v in args.values():
            if isinstance(v, str):
                for oid in ORDER_RE.findall(v):
                    if oid not in known:
                        return True
    return False


# --- E: termination help (stop after the action is done) -----------------------
# Once a write action has succeeded, the model tends to keep polling get_order_details
# until the step limit. This detects a completed write and forces the agent to
# confirm to the user and stop instead of calling more tools.
DONE_TEXT = (
    "Your request has been completed successfully. Thank you and goodbye! ###STOP###"
)


def write_succeeded(messages) -> bool:
    pending_write = False
    for m in messages:
        role = getattr(m, "role", None)
        if role == "assistant":
            names = [getattr(c, "name", None) for c in (getattr(m, "tool_calls", None) or [])]
            pending_write = any(n in WRITE_TOOLS for n in names)
        elif role == "tool" and pending_write:
            c = (getattr(m, "content", None) or "")
            if "Error" not in c and "not found" not in c.lower():
                return True
            pending_write = False
    return False


def gate_post_action(messages, assistant_message) -> bool:
    """A write already succeeded but the model keeps calling tools -> stop."""
    return write_succeeded(messages) and bool(
        getattr(assistant_message, "tool_calls", None)
    )


def tool_reminder(tools) -> str:
    names = ", ".join(getattr(t, "name", str(t)) for t in tools)
    return _TOOL_REMINDER.format(names=names)


def _tool_sig(msg):
    """Signature of the first tool call in an assistant message, or None."""
    calls = getattr(msg, "tool_calls", None)
    if not calls:
        return None
    c = calls[0]
    return (getattr(c, "name", None),
            json.dumps(getattr(c, "arguments", None), sort_keys=True, default=str))


def is_repeat(messages) -> bool:
    """True if the last two assistant tool calls are identical (a non-progressing loop)."""
    sigs = []
    for m in reversed(messages):
        sig = _tool_sig(m)
        if sig is not None:
            sigs.append(sig)
            if len(sigs) == 2:
                break
    return len(sigs) == 2 and sigs[0] == sigs[1]


def compact(messages, keep_recent: int = 6, max_len: int = 240):
    """Context compaction: truncate the content of OLD tool observations to cut
    context bloat, while preserving message structure (so tool_call/response
    pairing stays valid). Returns a new list; does not mutate the input.
    """
    n = len(messages)
    out = []
    for i, m in enumerate(messages):
        is_old = i < n - keep_recent
        role = getattr(m, "role", None)
        content = getattr(m, "content", None)
        if is_old and role == "tool" and isinstance(content, str) and len(content) > max_len:
            out.append(m.model_copy(update={
                "content": content[:max_len] + " …[truncated by context manager]"
            }))
        else:
            out.append(m)
    return out
