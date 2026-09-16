"""Harness configuration: the six component flags (E, T, C, S, L, V).

Maps 1:1 to Chapter 3 of the thesis. Each flag turns a harness component on/off,
which is exactly what the ablation in Chapter 4 varies. V (evaluation interface)
is always on because it only measures.
"""
from dataclasses import dataclass, asdict
import json
from pathlib import Path


@dataclass
class HarnessConfig:
    name: str = "custom"
    E: bool = True          # Execution loop: repeat detection + reflection (hard step limit always on)
    T: bool = True          # Tool registry: schema validation + subsetting
    C: bool = True          # Context manager: memory injection + compaction
    S: bool = True          # State store: workspace sandbox + checkpoint
    L: bool = True          # Lifecycle hooks: guardrails (logging always on for V)
    V: bool = True          # Evaluation interface: trajectories + signals (never disabled)
    max_steps: int = 12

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
