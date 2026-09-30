"""Checks that the ablation flags actually control the behaviors they claim to.

RQ2's validity rests on this: if `minus_T` still ran T's gates, the leave-one-out
comparison would measure nothing. Fast, no LLM, no network.

Run:  python tests/test_gates.py
"""
import sys

from types import SimpleNamespace as NS
from slm_harness.config import HarnessConfig, ABLATION_SET
from slm_harness import components as K

def call(name, **args):  return NS(name=name, arguments=args, id=f"id_{name}")
def asst(*calls, content=""): return NS(role="assistant", content=content, tool_calls=list(calls) or None)
def user(text):      return NS(role="user", content=text, tool_calls=None)
def tool(text, id="x", error=False): return NS(role="tool", content=text, id=id, error=error)

FAILS = []
def check(label, got, want):
    ok = got == want
    print(f"  {'PASS' if ok else 'FAIL'}  {label}: got {got!r}, want {want!r}")
    if not ok: FAILS.append(label)

full = HarnessConfig.preset("full")
gname = lambda cfg, hist, msg: (lambda g: g.name if g else None)(K.check_gates(cfg, hist, msg))

print("\n[1] Each gate fires under the full harness")
hist_greeted = [asst(content="Hello!"), user("hi")]
check("guessed_email", gname(full, hist_greeted + [user("help me")],
      asst(call("find_user_id_by_email", email="fake@example.com"))), "guessed_email")
check("bad_order_id", gname(full, hist_greeted,
      asst(call("get_order_details", order_id="#W9999999"))), "bad_order_id")
check("first_turn", gname(full, [user("hi")],
      asst(call("get_user_details", user_id="u1"))), "first_turn")
check("premature_giveup", gname(full, hist_greeted,
      asst(call("transfer_to_human_agents"))), "premature_giveup")
check("auth", gname(full, hist_greeted,
      asst(call("cancel_pending_order", order_id="#W1"))), "auth")

print("\n[2] Legitimate actions are NOT gated (no false positives)")
check("email the user gave", gname(full, hist_greeted + [user("my email is a@b.com")],
      asst(call("find_user_id_by_email", email="a@b.com"))), None)
check("order id the user gave", gname(full, hist_greeted + [user("cancel order #W123")],
      asst(call("get_order_details", order_id="#W123"))), None)
check("order id a tool returned", gname(full, hist_greeted + [tool("orders: #W555")],
      asst(call("get_order_details", order_id="#W555"))), None)
check("plain message to user", gname(full, hist_greeted, asst(content="What is your email?")), None)

print("\n[3] Authentication requires a SUCCESSFUL lookup, not an attempt")
failed_auth = hist_greeted + [asst(call("find_user_id_by_email", email="a@b.com")),
                              tool("User not found", id="id_find_user_id_by_email", error=True)]
check("write after FAILED auth is gated", gname(full, failed_auth,
      asst(call("cancel_pending_order", order_id="#W1"))), "auth")
ok_auth = hist_greeted + [asst(call("find_user_id_by_email", email="a@b.com")),
                          tool("user_42", id="id_find_user_id_by_email", error=False),
                          user("order #W1")]
check("write after OK auth passes", gname(full, ok_auth,
      asst(call("cancel_pending_order", order_id="#W1"))), None)

print("\n[4] Turning a flag OFF disables exactly that component's gates")
cases = [("minus_T", hist_greeted + [user("help")],
          asst(call("find_user_id_by_email", email="fake@x.com")), "guessed_email"),
         ("minus_L", hist_greeted, asst(call("transfer_to_human_agents")), "premature_giveup")]
for preset, hist, msg, gate in cases:
    check(f"full fires {gate}", gname(full, hist, msg), gate)
    check(f"{preset} does NOT", gname(HarnessConfig.preset(preset), hist, msg), None)
base = HarnessConfig.preset("baseline")
for hist, msg in [(hist_greeted + [user("h")], asst(call("find_user_id_by_email", email="f@x.com"))),
                  (hist_greeted, asst(call("transfer_to_human_agents"))),
                  ([user("hi")], asst(call("get_user_details", user_id="u1")))]:
    check("baseline gates nothing", gname(base, hist, msg), None)

print("\n[4b] Grounding survives ordinary sentence punctuation")
# Regression: a greedy regex captured the sentence's trailing period, so the
# email the user actually gave never matched the argument and the CORRECT action
# was rejected -- 37 of 41 rejections in one pilot run.
for text, arg, label in [
    ("my email is a.b@x.com.",          "a.b@x.com",  "trailing period"),
    ("sure, a.b@x.com!",                "a.b@x.com",  "exclamation"),
    ("it is A.B@X.COM",                 "a.b@x.com",  "different case"),
    ("here: a.b@x.com, thanks",         "a.b@x.com",  "comma"),
]:
    check(f"email w/ {label} accepted", gname(full, hist_greeted + [user(text)],
          asst(call("find_user_id_by_email", email=arg))), None)
check("genuinely invented email still gated",
      gname(full, hist_greeted + [user("my email is a.b@x.com.")],
            asst(call("find_user_id_by_email", email="other@z.com"))), "guessed_email")
check("order id w/ trailing period accepted",
      gname(full, hist_greeted + [user("cancel #W123.")],
            asst(call("get_order_details", order_id="#W123"))), None)
check("malformed invented order id gated",
      gname(full, hist_greeted, asst(call("get_order_details", order_id="#1234567890"))),
      "bad_order_id")

print("\n[4c] Item/product id grounding (the dominant tier-1 failure)")
# In six tier-1 runs the model never called get_product_details and invented the
# target variant id, producing "Variant not found" seven times. It reused ids it
# HAD seen correctly, so the gate must block only the ids nothing produced.
# Write tools also require authentication, so build on an authenticated history
# (otherwise the L auth gate fires first and masks what we are testing).
seen_items = ok_auth + [tool('{"item_id": "8895454203", "item_id": "9354168549"}')]
check("invented item id gated", gname(full, seen_items,
      asst(call("modify_pending_order_items", item_ids=["8895454203", "1008292230"]))),
      "ungrounded_item")
check("item id from a tool result passes", gname(full, seen_items,
      asst(call("modify_pending_order_items", item_ids=["8895454203"]))), None)
check("item id as a bare string passes", gname(full, seen_items,
      asst(call("get_product_details", product_id="9354168549"))), None)
check("zip code is not treated as an item id", gname(full, hist_greeted + [user("zip 46281")],
      asst(call("find_user_id_by_name_zip", first_name="A", last_name="B", zip="46281"))), None)
check("payment method id is not treated as an item id",
      gname(full, hist_greeted + [tool('{"id": "gift_card_7250692"}'),
                                  user("cancel #W1")],
            asst(call("get_order_details", order_id="#W1"))), None)
check("minus_T disables item grounding too", gname(HarnessConfig.preset("minus_T"), seen_items,
      asst(call("modify_pending_order_items", item_ids=["1008292230"]))), None)

print("\n[5] Every preset builds and flips exactly one flag")
for name in ABLATION_SET:
    cfg = HarnessConfig.preset(name)
    off = [f for f in "ETCSL" if not getattr(cfg, f)]
    want = [] if name == "full" else (list("ETCSL") if name == "baseline" else [name[-1]])
    check(f"{name} flags off", sorted(off), sorted(want))

print("\n" + ("="*58))
print(f"{'ALL CHECKS PASSED' if not FAILS else 'FAILURES: ' + ', '.join(FAILS)}")
print("="*58)


def test_all_gate_checks_pass():
    """pytest entry point: the checks above run at import time."""
    assert not FAILS, FAILS


if __name__ == "__main__":
    sys.exit(1 if FAILS else 0)
