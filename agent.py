"""HarnessAgent (v0.1): a tau2-bench agent whose six components can be toggled.

It subclasses tau2's LLMAgent and overrides only two things:
  - system_prompt: injects C's operating tips and T's tool reminder when enabled.
  - _generate_next_message: applies C (compaction), E (repeat nudge), and L/V (logging).

Baseline (all flags off) reduces to plain LLMAgent behavior, so the A/B test
isolates the harness.
"""
import json
import os

from tau2.agent.llm_agent import (
    LLMAgent,
    SYSTEM_PROMPT,
    AGENT_INSTRUCTION,
)
from tau2.data_model.message import MultiToolMessage, AssistantMessage, ToolMessage
from tau2.utils.llm_utils import generate

from harness.config import HarnessConfig
from harness import components


class HarnessAgent(LLMAgent):
    STOP_TOKEN = "###STOP###"

    def __init__(self, tools, domain_policy, llm, llm_args=None, cfg=None, log_path=None):
        super().__init__(tools=tools, domain_policy=domain_policy, llm=llm, llm_args=llm_args)
        self.cfg = cfg or HarnessConfig.preset("full")
        self.log_path = log_path
        self._turn = 0

    @classmethod
    def is_stop(cls, message) -> bool:
        # E: let the agent cleanly END the conversation (AGENT_STOP) so tau2
        # evaluates the reward, instead of always hitting max_steps.
        c = getattr(message, "content", None)
        return bool(c) and cls.STOP_TOKEN in c

    @property
    def system_prompt(self) -> str:
        base = SYSTEM_PROMPT.format(
            domain_policy=self.domain_policy, agent_instruction=AGENT_INSTRUCTION
        )
        extra = []
        if self.cfg.C:                       # C: reusable operating tips
            extra.append(components.OPERATING_TIPS)
        if self.cfg.T:                       # T: tool-name reminder (no removal in v0.1)
            extra.append(components.tool_reminder(self.tools))
        return base + ("\n" + "\n".join(extra) if extra else "")

    MAX_GATE_RETRIES = 2   # regenerations allowed per turn when a gate rejects

    def _generate_next_message(self, message, state):
        # Mirror the base agent: record the incoming message into history.
        if isinstance(message, MultiToolMessage):
            state.messages.extend(message.tool_messages)
        else:
            state.messages.append(message)

        # Build the generation view WITHOUT mutating stored history.
        hist = state.messages
        if self.cfg.C:                       # C: context compaction
            hist = components.compact(hist)

        sys_msgs = list(state.system_messages)
        repeated = self.cfg.E and components.is_repeat(state.messages)
        if repeated and sys_msgs:            # E: fold the loop nudge into the system message
            first = sys_msgs[0]
            sys_msgs = [first.model_copy(
                update={"content": (first.content or "") + "\n" + components.LOOP_NUDGE}
            )] + sys_msgs[1:]

        gen_messages = sys_msgs + list(hist)

        # --- generate, gate, and let the model CORRECT itself -----------------
        # A gate that only blocks produces a deadlock (the v0.1 failure). Instead
        # we hand the rejection back to the model as a failed tool result and let
        # it regenerate, which is the channel it is trained to recover from.
        assistant_message = None
        gates_fired = []       # every gate that rejected an attempt this turn
        outcome = "clean"      # clean | recovered | fallback | terminal
        attempts = 0
        gen_tools = self.tools          # T: may be withdrawn for a retry (subsetting)
        for attempt in range(self.MAX_GATE_RETRIES + 1):
            attempts = attempt + 1
            assistant_message = generate(   # tau2's LLM call (LiteLLM under the hood)
                model=self.llm,
                tools=gen_tools,
                messages=gen_messages,
                call_name="agent_response",
                **self.llm_args,
            )
            gate = components.check_gates(self.cfg, state.messages, assistant_message)
            if gate is None:
                # Valid action. If earlier attempts were rejected, the model
                # corrected itself -> this is a RECOVERY, the outcome we want.
                outcome = "recovered" if gates_fired else "clean"
                break
            gates_fired.append(gate.name)
            if gate.terminal:                # E: task is done -> close out cleanly
                outcome = "terminal"
                assistant_message = AssistantMessage(
                    role="assistant", content=gate.fallback, tool_calls=None,
                )
                break
            if attempt == self.MAX_GATE_RETRIES:
                # Retry budget spent. Fall back to addressing the user so the
                # conversation can still progress instead of hanging.
                outcome = "fallback"
                assistant_message = AssistantMessage(
                    role="assistant", content=gate.fallback, tool_calls=None,
                )
                break
            # T: if the correct next action is to talk to the user, withdraw the
            # tools for the retry so the model cannot reach for one again.
            if self.cfg.T and gate.retry_without_tools:
                gen_tools = None
            # Feed the rejection back as a failed tool result and regenerate.
            gen_messages = gen_messages + [assistant_message] + [
                ToolMessage(
                    id=getattr(tc, "id", "") or f"gate_{self._turn}_{attempt}",
                    role="tool",
                    content=gate.feedback,
                    requestor="assistant",
                    error=True,
                )
                for tc in (assistant_message.tool_calls or [])
            ]

        self._turn += 1
        self._log(state, assistant_message, repeated, gates_fired, outcome, attempts)
        return assistant_message

    def _log(self, state, assistant_message, repeated, gates_fired=(), outcome="clean", attempts=1):
        # L/V: append one compact JSONL record per turn. Never crash the run.
        if not (self.cfg.V or self.cfg.L) or not self.log_path:
            return
        try:
            rec = {
                "config": self.cfg.name,
                "turn": self._turn,
                "content": (assistant_message.content or "")[:400],
                "tool_calls": [
                    {"name": tc.name, "arguments": tc.arguments}
                    for tc in (assistant_message.tool_calls or [])
                ],
                "repeat_detected": bool(repeated),
                "gates_fired": list(gates_fired),   # every gate that rejected this turn
                "gate": gates_fired[0] if gates_fired else None,
                "outcome": outcome,                 # clean|recovered|fallback|terminal
                "attempts": attempts,               # 1 = no retry needed
                "n_messages": len(state.messages),
            }
            with open(self.log_path, "a") as f:
                f.write(json.dumps(rec, default=str) + "\n")
        except Exception:
            pass


def make_factory(cfg: HarnessConfig, log_dir=None):
    """Return a tau2 agent-factory that builds a HarnessAgent with this config."""
    def factory(tools, domain_policy, **kwargs):
        log_path = None
        if log_dir:
            os.makedirs(log_dir, exist_ok=True)
            log_path = os.path.join(log_dir, f"turns_{cfg.name}.jsonl")
        return HarnessAgent(
            tools=tools,
            domain_policy=domain_policy,
            llm=kwargs.get("llm"),
            llm_args=kwargs.get("llm_args"),
            cfg=cfg,
            log_path=log_path,
        )
    return factory
