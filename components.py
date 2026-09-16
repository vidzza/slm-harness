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
8. When you send a message to the user, write PLAIN TEXT only. Do not wrap it in
   JSON, do not emit {"message": ...}, and never prefix it with a role label.
   JSON formatting applies to tool arguments, not to what the user reads.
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


def _is_authenticated(messages) -> bool:
    """True only if an authentication call actually SUCCEEDED.

    The v0.1 version returned True as soon as the agent *attempted* an auth call,
    so a single failed lookup (e.g. with a guessed email) permanently disarmed the
    guardrail. We now require a non-error tool result for an auth call.
    """
    auth_call_ids = set()
    for m in messages:
        for c in (getattr(m, "tool_calls", None) or []):
            if getattr(c, "name", None) in AUTH_TOOLS:
                cid = getattr(c, "id", None)
                if cid:
                    auth_call_ids.add(cid)
    for m in messages:
        if getattr(m, "role", None) != "tool":
            continue
        if getattr(m, "id", None) in auth_call_ids and not getattr(m, "error", False):
            return True
    return False


def proposes_write(assistant_message) -> bool:
    for c in (getattr(assistant_message, "tool_calls", None) or []):
        if getattr(c, "name", None) in WRITE_TOOLS:
            return True
    return False


def should_gate_auth(messages, assistant_message) -> bool:
    """Fire the guardrail: a write action is proposed before successful authentication."""
    return proposes_write(assistant_message) and not _is_authenticated(messages)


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
# Grounding patterns. Both are matched against free-form conversation text, so
# they must not absorb sentence punctuation: an email captured from "my email is
# a@b.com." as "a@b.com." never equals the "a@b.com" the model then passes as an
# argument, and the guardrail rejects the CORRECT action. That false positive
# accounted for 37 of 41 rejections in a pilot run and stalled the agent in an
# ask-for-email loop.
ORDER_RE = re.compile(r"#[A-Za-z]{0,2}\d{3,}")     # #W1234567 and malformed variants
# Item and product identifiers are bare 8+ digit strings. Shorter numbers (zip
# codes, quantities, the digits inside "gift_card_7250692") are deliberately not
# matched, so this grounds catalog identifiers without touching other arguments.
ITEM_RE = re.compile(r"\b\d{8,}\b")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def _norm(v: str) -> str:
    """Normalize an identifier for comparison: strip trailing punctuation/space,
    lowercase. Applied to BOTH sides so conversational text and tool arguments
    are compared on equal terms."""
    return v.strip().rstrip(".,;:!?)»\"'").lower()

ORDER_GROUNDING_TEXT = (
    "You referenced an order id you have not looked up — do NOT guess order ids. "
    "First call get_user_details with the user's id to see their real orders, then "
    "use an actual order id from that result. If you still can't find it, ask the user."
)
EMAIL_GROUNDING_TEXT = (
    "Do NOT guess the user's email. Ask the user to provide their email address, "
    "then call find_user_id_by_email with exactly what they give you."
)
ITEM_GROUNDING_TEXT = (
    "I need to look up the available options before making that change. "
    "Let me check the product catalog first."
)


def _collect(messages, roles, regex):
    """Every identifier of this kind that the agent has legitimately observed."""
    vals = set()
    for m in messages:
        if getattr(m, "role", None) in roles:
            c = getattr(m, "content", None)
            if isinstance(c, str):
                vals.update(_norm(v) for v in regex.findall(c))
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
                if isinstance(v, str) and EMAIL_RE.fullmatch(v.strip()) \
                        and _norm(v) not in known:
                    return True
    return False


def gate_ungrounded_item(messages, assistant_message) -> bool:
    """A call uses an item/product id that no observation ever produced.

    Diagnosed from tier-1 runs: an exchange or modify needs the id of the NEW
    variant, which lives in the product catalog, not in the order record. The
    model never called get_product_details in any of six runs -- it skipped the
    retrieval step and invented the target id, producing "Variant not found".
    The ids it *had* seen it reused correctly, so this is a missing retrieval
    step rather than a memory failure; the rejection below names the step.
    """
    known = _collect(messages, ("tool", "user"), ITEM_RE)
    for name, args in _calls(assistant_message):
        for v in args.values():
            vals = v if isinstance(v, list) else [v]
            for item in vals:
                if isinstance(item, str):
                    for iid in ITEM_RE.findall(item):
                        if _norm(iid) not in known:
                            return True
    return False


def gate_bad_order_id(messages, assistant_message) -> bool:
    """A call uses an order id that is grounded nowhere.

    v0.1 only accepted ids returned by a tool, so an order id the *user* typed
    ("cancel order #W1234") was wrongly blocked on the very first turn. An id the
    user supplied is legitimately grounded.
    """
    known = _collect(messages, ("tool", "user"), ORDER_RE)
    for name, args in _calls(assistant_message):
        for v in args.values():
            if isinstance(v, str):
                for oid in ORDER_RE.findall(v):
                    if _norm(oid) not in known:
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


# =============================================================================
# Gate layer (v0.2)
# =============================================================================
# v0.1 defect: when a gate fired, the harness REPLACED the model's message with
# text addressed to the *user*. The model never saw an error, so on the next turn
# it proposed the same invalid action again — the gate blocked without correcting,
# and the run deadlocked (53 of 103 turns were the same blocked email guess).
#
# v0.2: a gate returns FEEDBACK addressed to the *model*, delivered as a failed
# tool result — the same channel a real tool error arrives on, which instruction-
# tuned models are trained to recover from. The agent then regenerates. Only if
# the model cannot produce a valid action within the retry budget do we fall back
# to a user-facing message, so a run can never hang.

from dataclasses import dataclass


@dataclass
class GateResult:
    name: str          # which gate fired (the metric we count)
    component: str     # "E" | "T" | "L" — which flag owns it (for the ablation)
    feedback: str      # shown to the MODEL as a failed tool result -> it retries
    fallback: str      # shown to the USER if the retry budget is exhausted
    terminal: bool = False   # terminal gates are not retried; they end the turn
    # T (tool subsetting): when the correct next action is to TALK to the user,
    # regenerating with the tool list still attached lets a small model reach for
    # a tool anyway -- observed repeatedly with qwen2.5:7b, which kept inventing
    # emails through three rejections. Withdrawing the tools for the retry makes
    # the correct action the only action available. This is the real subsetting
    # mechanism of component T, applied exactly where grounding failed.
    retry_without_tools: bool = False


# --- feedback texts: imperative, addressed to the model, naming the next action -
FB_GUESSED_EMAIL = (
    "REJECTED by the tool registry: you called an authentication tool with an "
    "email address the user never provided. Inventing an identifier is not "
    "allowed. Do not call any tool now. Instead, reply to the user with a short "
    "message asking for the email address on their account (or their full name "
    "and zip code)."
)
FB_UNGROUNDED_ITEM = (
    "REJECTED by the tool registry: an item or product id in your arguments was "
    "never returned by any tool, so it is invented. Item ids cannot be guessed. "
    "To find the id of a DIFFERENT variant of a product, you must first call "
    "get_product_details with the product_id from the order; its response lists "
    "every available variant with its real item_id. Do that now, then reissue "
    "this call using an item_id from that response."
)
FB_BAD_ORDER_ID = (
    "REJECTED by the tool registry: the order id in your arguments was never "
    "provided by the user and was never returned by a tool, so it is invented. "
    "Do not guess order ids. Call get_user_details with the authenticated user id "
    "to list that user's real orders, then use an order id from that result."
)
FB_FIRST_TURN = (
    "REJECTED by policy: do not call a tool before greeting the user. Reply with "
    "a short greeting that asks for the email address on their account and what "
    "they would like to do."
)
FB_PREMATURE_GIVEUP = (
    "REJECTED by policy: you may not transfer to a human before investigating. "
    "Authenticate the user, then call get_order_details on the relevant order and "
    "work the request step by step."
)
FB_AUTH = (
    "REJECTED by policy: this action modifies the account, but the user has not "
    "been successfully authenticated yet. Do not call a write tool now. Either "
    "reply asking the user for the email on their account, or call "
    "find_user_id_by_email with an email the user actually gave you."
)


def check_gates(cfg, messages, assistant_message):
    """Return the GateResult for the first gate that fires, or None.

    Order follows policy precedence (greet -> authenticate -> look up -> act), so
    the correction the model receives is always the most foundational violation.
    Each gate is owned by a component flag, so disabling that flag in the
    leave-one-out ablation disables exactly these behaviors.
    """
    # E — terminal: the write already succeeded; stop calling tools and close out.
    if cfg.E and gate_post_action(messages, assistant_message):
        return GateResult("post_action_done", "E", "", DONE_TEXT, terminal=True)

    # Order below follows the domain's policy precedence: greet -> authenticate ->
    # look up -> act. Checking grounding (T) before authentication (L) produced
    # useless corrections: an unauthenticated agent proposing a write with an
    # ungrounded order id was told to "list the user's orders", which it cannot do
    # until it authenticates. The most foundational violation must be reported.
    if cfg.L and gate_first_turn(messages, assistant_message):
        return GateResult("first_turn", "L", FB_FIRST_TURN, GREETING_TEXT,
                          retry_without_tools=True)
    if cfg.L and gate_premature_giveup(messages, assistant_message):
        return GateResult("premature_giveup", "L", FB_PREMATURE_GIVEUP, NO_GIVEUP_TEXT)
    if cfg.L and should_gate_auth(messages, assistant_message):
        return GateResult("auth", "L", FB_AUTH, AUTH_REQUEST_TEXT,
                          retry_without_tools=True)

    # T — argument grounding, once the policy preconditions are satisfied.
    if cfg.T:
        if gate_guessed_email(messages, assistant_message):
            return GateResult("guessed_email", "T", FB_GUESSED_EMAIL, EMAIL_GROUNDING_TEXT,
                              retry_without_tools=True)
        if gate_bad_order_id(messages, assistant_message):
            return GateResult("bad_order_id", "T", FB_BAD_ORDER_ID, ORDER_GROUNDING_TEXT)
        if gate_ungrounded_item(messages, assistant_message):
            return GateResult("ungrounded_item", "T", FB_UNGROUNDED_ITEM, ITEM_GROUNDING_TEXT)

    return None
