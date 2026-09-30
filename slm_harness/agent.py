"""HarnessAgent: AgentBoard's reference agent with switchable harness components.

HarnessAgent subclasses AgentBoard's VanillaAgent and keeps its interface
(reset / update / run). With every component off, ``run`` is VanillaAgent.run,
unchanged, so the baseline is the benchmark's own agent.

Components, each owned by one flag in HarnessConfig:
  C  context   operating notes in the system message; compaction of history
  S  state     a short state summary (carrying, objects seen, visible now,
               recent failures) placed right before the action slot
  E  loop      detects the agent going in circles -- the current observation
               already appeared in the last few steps, or the same action just
               failed twice -- and adds a note asking for a different action
  T  tools     checks the proposed action against the action grammar and the
               objects visible in the latest observation before it is sent,
               and sends valid actions in their canonical spelling
  L  hooks     checks preconditions the environment enforces (e.g. picking up
               while already carrying something) before the step is spent
  V  trace     one JSONL record per agent step (always on)

T and L never execute anything: a rejected action is returned to the model as
an observation that says what was wrong, and the model is asked again, at most
MAX_RETRIES times. Only the action finally returned reaches the environment,
so rejections do not consume benchmark steps. If the retries run out, the last
proposal is sent as is and the environment handles it.
"""
import json

from slm_harness.config import HarnessConfig

MAX_RETRIES = 2
COMPACT_KEEP = 8          # C: recent (action, observation) pairs kept verbatim
CYCLE_WINDOW = 6          # E: look this many steps back for a revisited observation


def make_harness_agent_class(VanillaAgent):
    """Build the class against AgentBoard's VanillaAgent (imported at runtime)."""

    class HarnessAgent(VanillaAgent):
        def __init__(self, llm_model, cfg: HarnessConfig, profile, trace_path=None,
                     **vanilla_kwargs):
            super().__init__(llm_model, **vanilla_kwargs)
            self.cfg = cfg
            self.profile = profile
            self.trace_path = trace_path
            self.episode = -1
            # Measurement only (set by the validator): returns the environment's
            # current valid actions. Never used to choose or check actions.
            self.oracle_valid_actions = None

        # ------------------------------------------------------------ lifecycle
        def reset(self, goal, init_obs, init_act=None):
            super().reset(goal, init_obs, init_act)
            self.episode += 1
            self.observations = [init_obs]
            self.actions = []
            self.failed = []          # failed actions since the last successful one
            self.tried_from = {}      # E: view -> actions already taken from that view

        def update(self, action, state):
            view = self.profile.current_view(self.observations)
            tried = self.tried_from.setdefault(view, [])
            a = self.profile.canonical(action)
            if a not in tried:
                tried.append(a)
            super().update(action, state)
            self.actions.append(action)
            self.observations.append(state)
            if self.profile.action_failed(state):
                self.failed.append(self.profile.normalize(action))
            else:
                self.failed = []

        # ------------------------------------------------------------ helpers
        @property
        def _any_on(self):
            c = self.cfg
            return c.C or c.S or c.E or c.T or c.L

        def _repeating(self):
            """E: return a note if the agent is going in circles, else None.

            Two patterns: (a) the same action failed twice in a row; (b) the
            current observation already appeared within the last CYCLE_WINDOW
            steps, i.e. the recent actions led back to where the agent was
            (turning in place, left-right oscillation). Walking down a corridor
            is not flagged because each observation differs.
            """
            if len(self.actions) >= 2 and self.failed[-2:] and len(self.failed) >= 2 \
                    and self.failed[-1] == self.failed[-2]:
                return (f"'{self.failed[-1]}' has failed twice in a row. "
                        "Choose a different action.")
            obs = self.observations
            if len(obs) < 3 or self.profile.action_failed(obs[-1]):
                return None
            window = obs[-(CYCLE_WINDOW + 1):-1]
            for back, earlier in enumerate(reversed(window), start=1):
                if earlier == obs[-1] and back >= 2:
                    # v4: name what was already tried from this exact view, so the
                    # note carries information instead of a generic "try something
                    # else" (in v2/v3 the model complied by picking an action that
                    # led into a longer cycle).
                    tried = self.tried_from.get(self.profile.current_view(obs), [])
                    return (f"You are back to a view you already had {back} steps ago. "
                            f"From this exact view you have already tried: {', '.join(tried)}. "
                            "Choose an action you have not tried from here.")
            return None

        def _compacted_memory(self):
            """C: keep the goal-bearing first observation and the last pairs."""
            mem = self.memory
            keep = 1 + 2 * COMPACT_KEEP
            if len(mem) <= keep:
                return mem
            dropped = (len(mem) - keep) // 2
            note = ("Observation", f"[{dropped} earlier steps omitted to keep the context short]")
            return [mem[0], note] + mem[-2 * COMPACT_KEEP:]

        def _check(self, action):
            """T then L. Returns (gate_name, feedback) or None."""
            obs = self.profile.current_view(self.observations)
            if self.cfg.T:
                ok, obj = self.profile.parse(action)
                if not ok:
                    return ("malformed_action",
                            f"'{action}' is not one of the available actions. Reply with one "
                            "action written exactly as in the action list.")
                if obj and obj not in self.profile.visible_objects(obs):
                    visible = ", ".join(sorted(self.profile.visible_objects(obs))) or "none"
                    return ("ungrounded_object",
                            f"'{obj}' is not in the latest observation (visible now: {visible}). "
                            "Use an object that is visible, or turn/move to find it.")
            if self.cfg.L:
                why = self.profile.precondition_violation(action, obs)
                if why:
                    return ("precondition", f"'{action}' cannot be done now: {why}")
            return None

        def _build_prompt(self, system_message):
            saved = self.memory
            if self.cfg.C:
                self.memory = self._compacted_memory()
            try:
                prompt = self.make_prompt(need_goal=self.need_goal,
                                          check_actions=self.check_actions,
                                          check_inventory=self.check_inventory,
                                          system_message=system_message)
            finally:
                self.memory = saved
            head, tail = prompt[: -len("\nAction: ")], "\nAction: "
            extra = []
            if self.cfg.S:
                extra.append("[State] " + self.profile.state_summary(self.observations, self.failed))
            rep = self._repeating() if self.cfg.E else None
            if rep:
                extra.append("[Note] " + rep)
            return head + ("\n" + "\n".join(extra) if extra else "") + tail, bool(rep)

        # ------------------------------------------------------------ main step
        def run(self, init_prompt_dict=None):
            if not self._any_on:
                success, action = super().run(init_prompt_dict)
                self._trace(action, action, [], 1, False, [])
                return success, action

            if init_prompt_dict is not None:
                self.init_prompt_dict = init_prompt_dict
                self.instruction = init_prompt_dict["instruction"]
                self.examples = init_prompt_dict["examples"]
            system_message = self.init_prompt_dict["system_msg"]
            if self.cfg.C:
                system_message = system_message + "\n" + self.profile.OPERATING_NOTES
            prompt, repeat_flag = self._build_prompt(system_message)
            self.log_example_prompt(prompt)

            gates, rejected, raw_first, action, success = [], [], None, None, False
            for attempt in range(MAX_RETRIES + 1):
                success, raw = self.llm_model.generate(system_message, prompt)
                if not success:
                    break
                if raw_first is None:
                    raw_first = raw
                action = self.action_parser_for_special_llms(raw) if self.use_parser else raw
                verdict = self._check(action)
                if verdict is None:
                    if self.cfg.T:      # T: send the spelling the environment accepts
                        action = self.profile.canonical(action)
                    break
                gates.append(verdict[0])
                rejected.append(action)
                if attempt == MAX_RETRIES:
                    break           # send the last proposal; the environment decides
                prompt = (prompt + f"{action}\nObservation: [not executed] {verdict[1]}"
                          "\nAction: ")
            self._trace(raw_first, action, gates, attempt + 1, repeat_flag, rejected)
            return success, action

        # ------------------------------------------------------------ V
        def _trace(self, raw, action, gates, attempts, repeat_flag, rejected):
            if not self.trace_path:
                return
            false_pos = None
            if self.oracle_valid_actions is not None:
                valid = self.oracle_valid_actions() or set()
                false_pos = [r for r in rejected
                             if self.profile.canonical(r) in valid
                             or self.profile.normalize(r) in valid]
            rec = {
                "episode": self.episode,
                "step": self.steps,
                "config": self.cfg.name,
                "raw_output": (raw or "")[:300],
                "action": action,
                "gates": gates,
                "attempts": attempts,
                "outcome": ("clean" if not gates else
                            "recovered" if len(gates) < attempts else "unrecovered"),
                "repeat_note": repeat_flag,
                "rejected": rejected,
                "llm_ok": raw is not None,
            }
            if false_pos is not None:
                rec["rejected_but_valid"] = false_pos
            with open(self.trace_path, "a") as f:
                f.write(json.dumps(rec) + "\n")

    return HarnessAgent
