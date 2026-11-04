"""Final table: every model, baseline vs harness, from runs/babyai/final/<model>/.

    python scripts/final_report.py runs/babyai/final [--latex]

Each model folder holds <config>_t0 (temperature 0, AgentBoard's setting) and
<config>_s1..s3 (temperature 0.7, three seeds) for config in {baseline, full}.
For each model it reports:
  - temperature 0: progress and success without and with the harness, tasks whose
    progress went up / down, and a two-sided sign test on those tasks;
  - seeds: progress and success as mean ± sd over seeds, and the paired difference in
    progress (per-task progress averaged over seeds, tasks bootstrapped, 95% interval).
A model is listed only if both arms exist over the same tasks; runs whose provenance
(harness commit, Ollama version, model digest) differ between arms are flagged.
With --latex the same rows are printed as LaTeX table rows (body only), so the numbers
in the thesis are copied by the script, not by hand.
"""
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from variance_report import bootstrap_diff, fmt  # noqa: E402


def run(d):
    d = Path(d)
    if not (d / "summary.json").exists():
        return None
    s = json.loads((d / "summary.json").read_text())
    ex = {e["id"]: e for e in map(json.loads, (d / "examples.jsonl").read_text().splitlines())}
    return s, ex


def sign_p(up, down):
    n, k = up + down, min(up, down)
    if n == 0:
        return 1.0
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def prov(s):
    p = s.get("provenance") or {}
    return (p.get("harness_commit"), p.get("ollama_version"), p.get("model_digest"))


def model_rows(mdir):
    t0b, t0f = run(mdir / "baseline_t0"), run(mdir / "full_t0")
    seeds = {c: [r for r in (run(mdir / f"{c}_s{k}") for k in (1, 2, 3)) if r]
             for c in ("baseline", "full")}
    row = {"model": mdir.name, "flags": []}
    if t0b and t0f:
        if set(t0b[1]) != set(t0f[1]):
            row["flags"].append("t0 arms cover different tasks")
        up = sum(t0f[1][i]["progress"] > t0b[1][i]["progress"] for i in t0b[1] if i in t0f[1])
        down = sum(t0f[1][i]["progress"] < t0b[1][i]["progress"] for i in t0b[1] if i in t0f[1])
        row.update(n=len(t0b[1]), t0=(t0b[0]["progress_rate"], t0f[0]["progress_rate"],
                                     t0b[0]["success_rate"], t0f[0]["success_rate"]),
                   up=up, down=down, p=sign_p(up, down))
        if prov(t0b[0])[1:] != prov(t0f[0])[1:]:
            row["flags"].append(f"t0 provenance differs: {prov(t0b[0])} vs {prov(t0f[0])}")
    if seeds["baseline"] and seeds["full"]:
        k = min(len(seeds["baseline"]), len(seeds["full"]))
        b, f = seeds["baseline"][:k], seeds["full"][:k]
        ids = sorted(set.intersection(*(set(ex) for _, ex in b + f)))
        pb = {i: sum(ex[i]["progress"] for _, ex in b) / k for i in ids}
        pf = {i: sum(ex[i]["progress"] for _, ex in f) / k for i in ids}
        m, lo, hi = bootstrap_diff(pb, pf)
        row.update(k=k, seeds=(fmt([s["progress_rate"] for s, _ in b]),
                               fmt([s["progress_rate"] for s, _ in f]),
                               fmt([s["success_rate"] for s, _ in b]),
                               fmt([s["success_rate"] for s, _ in f])),
                   diff=(m, lo, hi))
    return row


NAMES = {"qwen2.5_7b": "Qwen2.5-7B", "llama3.1_8b": "Llama-3.1-8B", "phi4-mini": "Phi-4-mini",
         "mistral_7b-instruct-v0.2-q4_K_M": "Mistral-7B-v0.2", "qwen3_8b": "Qwen3-8B",
         "qwen3.5_9b": "Qwen3.5-9B", "gemma3_4b": "Gemma3-4B", "gemma4_e4b": "Gemma4-E4B",
         "granite3.3_8b": "Granite3.3-8B", "olmo2_7b": "OLMo2-7B"}


def tex_p(p):
    if p >= 0.001:
        return f"{p:.2g}"
    m, e = f"{p:.0e}".split("e")
    return f"${m}\\times 10^{{{int(e)}}}$"


def tex_sd(cell):
    return cell.replace(" ± ", " $\\pm$ ")


def latex(rows):
    print("% Temperature 0: Model & Tasks & Progress base & harness & Success base & harness"
          " & up/down & sign-test p")
    for r in rows:
        if "t0" in r:
            pb, pf, sb, sf = (100 * x for x in r["t0"])
            print(f"{NAMES.get(r['model'], r['model'])} & {r['n']} & {pb:.1f} & {pf:.1f} & "
                  f"{sb:.1f} & {sf:.1f} & {r['up']}/{r['down']} & {tex_p(r['p'])} \\\\")
    print("% Seeds: Model & seeds & Progress base & harness & Success base & harness"
          " & difference [95% CI]")
    for r in rows:
        if "diff" in r:
            m, lo, hi = (100 * x for x in r["diff"])
            cells = " & ".join(tex_sd(c) for c in r["seeds"])
            print(f"{NAMES.get(r['model'], r['model'])} & {r['k']} & {cells} & "
                  f"${m:+.1f}$ [${lo:+.1f}$, ${hi:+.1f}$] \\\\")


def main(root, as_latex=False):
    rows = [model_rows(m) for m in sorted(Path(root).iterdir()) if m.is_dir()]
    rows = [r for r in rows if "t0" in r or "diff" in r]
    if as_latex:
        return latex(rows)
    print("## Temperature 0 (AgentBoard's setting), one run per configuration\n")
    print("| Model | Tasks | Progress base → harness (%) | Success base → harness (%) "
          "| Tasks up / down | Sign test p |")
    print("|---|---|---|---|---|---|")
    for r in rows:
        if "t0" in r:
            pb, pf, sb, sf = (100 * x for x in r["t0"])
            print(f"| {r['model']} | {r['n']} | {pb:.1f} → {pf:.1f} | {sb:.1f} → {sf:.1f} "
                  f"| {r['up']} / {r['down']} | {r['p']:.2g} |")
    print("\n## Temperature 0.7, seeds 1–3 (mean ± sd over seeds)\n")
    print("| Model | Seeds | Progress base | Progress harness | Success base | Success harness "
          "| Progress difference [95% CI] |")
    print("|---|---|---|---|---|---|---|")
    for r in rows:
        if "diff" in r:
            m, lo, hi = (100 * x for x in r["diff"])
            print(f"| {r['model']} | {r['k']} | " + " | ".join(r["seeds"])
                  + f" | {m:+.1f} [{lo:+.1f}, {hi:+.1f}] |")
    flags = [(r["model"], f) for r in rows for f in r["flags"]]
    if flags:
        print("\nFlags:")
        for m, f in flags:
            print(f"- {m}: {f}")


if __name__ == "__main__":
    main(sys.argv[1], "--latex" in sys.argv[2:])
