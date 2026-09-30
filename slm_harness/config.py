"""Harness configuration: one flag per component.

Each flag switches one component of HarnessAgent (slm_harness/agent.py) on or
off; the ablation varies exactly these. V (the per-step trace) is always on
because it only records.

  E  loop    repeat detection + note to the model
  T  tools   action grammar + grounding against the latest observation
  C  context operating notes + compaction of old history
  S  state   short state summary before each action
  L  hooks   environment preconditions checked before a step is spent
"""
from dataclasses import dataclass, asdict
import json
from pathlib import Path


@dataclass
class HarnessConfig:
    name: str = "custom"
    E: bool = True          # execution loop
    T: bool = True          # tool / action registry
    C: bool = True          # context manager
    S: bool = True          # state store
    L: bool = True          # lifecycle hooks
    V: bool = True          # trace (never disabled)

    @staticmethod
    def load(path):
        d = json.loads(Path(path).read_text())
        return HarnessConfig(**d)

    def save(self, path):
        Path(path).write_text(json.dumps(asdict(self), indent=2))

    @staticmethod
    def preset(name):
        """baseline | full | minus_{C,T,E,S,L}"""
        if name == "baseline":
            return HarnessConfig(name="baseline", E=False, T=False, C=False, S=False, L=False)
        if name == "full":
            return HarnessConfig(name="full")
        loo = {"minus_C": "C", "minus_T": "T", "minus_E": "E", "minus_S": "S", "minus_L": "L"}
        if name in loo:
            cfg = HarnessConfig(name=name)
            setattr(cfg, loo[name], False)
            return cfg
        raise ValueError(f"unknown preset: {name}")


# The ablation set used for the baseline-vs-full (RQ1) and leave-one-out (RQ2) study.
ABLATION_SET = ["baseline", "full", "minus_C", "minus_T", "minus_E", "minus_S", "minus_L"]
HarnessConfig.ABLATION_SET_NAMES = ABLATION_SET
