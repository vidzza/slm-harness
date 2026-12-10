# Commit identifiers before and after the 2026-12-10 rewrite

Before this repository was made public, on 2026-12-10, its history was rewritten once to replace a personal e-mail address in the author field of its first 11 commits (2026-09-15 and 2026-09-16). Nothing else changed: every commit keeps its files, message, dates and parents. Because a commit's identifier covers its author, every commit has a new identifier, but its file tree (the identifier of its contents) is the same as before; that was checked for all 63 commits.

The final runs in [`results/2026-11-04_grogu/`](results/2026-11-04_grogu/) and the server logs record the identifiers from before the rewrite, and the thesis cites the published ones. This file gives both.

## Commits cited in the thesis or recorded by the final runs

| Before | Published | File tree (unchanged) | Branch | Role |
|---|---|---|---|---|
| `050b927` | `8a4d097` | `5fe4970ed80a` | final-v5 | Frozen harness: the final evaluation. |
| `ee1ef62` | `82eb396` | `3e63388329ed` | final-v5, main | Same as the frozen harness without the parser fix; some baseline runs and the runs without the benchmark correction on Qwen2.5-7B and Llama-3.1-8B. |
| `fc1a96e` | `763d42f` | `9649f83e1e1d` | final-v5, main | Also without the switch for the reasoning section; validation of the last change (the Qwen2.5-7B runs on the 28-task subset and the baseline and full harness of its ablation). |
| `0ebd1d5` | `ceba324` | `2b2ff629b5a0` | v3-host | The previous version in that validation. |

To see the files of a recorded commit, look up its published identifier here, e.g. `git checkout 8a4d097` for the frozen harness. `git rev-parse <published>^{tree}` prints the file tree listed above.

## All commits

Oldest first.

| Before | After | Date | Subject |
|---|---|---|---|
| `4e23f89` | `f9601c9` | 2026-09-15 | Estado antes de arreglar el harness (Rev 014: tesis sincronizada con RQ1/RQ2/RQ3) |
| `18cb8ce` | `9e98e08` | 2026-09-15 | Harness v0.2: gates que corrigen en vez de bloquear |
| `ce0cbb1` | `0941791` | 2026-09-15 | Ablacion LOO ejecutable + hallazgo del rechazo en el manuscrito |
| `64cf8e3` | `e9700ea` | 2026-09-15 | Tests de validez de la ablacion + orden de gates por precedencia de politica |
| `154e899` | `75995e3` | 2026-09-16 | report_ab.py: genera la tabla A/B en markdown con guardia de comparabilidad |
| `11c87ce` | `7a8e49c` | 2026-09-16 | A/B limpio: resultados reales en tesis, README, bitacora y guion |
| `fd06d74` | `bba0505` | 2026-09-16 | Seleccion de tareas por tier de dificultad (select_tasks.py + Tabla 4.4) |
| `f8184e7` | `ec47162` | 2026-09-16 | Grounding: el harness estaba rechazando la accion CORRECTA |
| `3273e63` | `1a615fd` | 2026-09-16 | PRIMER REWARD > 0: prueba de factibilidad en tier 1 |
| `4740fa2` | `faa2f3c` | 2026-09-16 | analyze_failures.py + localizacion del fallo residual en el manuscrito |
| `7a05cad` | `c41d364` | 2026-09-16 | T: grounding de item/product ids -- el error residual dominante |
| `d34d4bf` | `fdc4a51` | 2026-09-29 | Standalone repository: installable package, setup script, pilot results |
| `9acc251` | `62907e9` | 2026-09-29 | README: tau2-bench discontinued; harness is being rebuilt around AgentBoard |
| `e2b5442` | `91c4857` | 2026-09-29 | Rebuild on AgentBoard: Ollama client, bridge, HarnessAgent, BabyAI profile |
| `b9204ec` | `f648a43` | 2026-09-30 | Fix three problems found in the first Qwen2.5-7B runs; exact AgentBoard prompt |
| `a1762bb` | `b407b61` | 2026-09-30 | Validation step: smoke.py checks a run on 4 tasks before a full batch |
| `feef579` | `8f1e1e4` | 2026-09-30 | report.py (baseline vs harness report + progress-by-step figure), overnight queue, SLM_NO_QUIRK switch |
| `21cc572` | `519e844` | 2026-09-30 | v3: repair 'drop <obj>' to 'drop'; neutral loop note |
| `0ef327c` | `cf91313` | 2026-09-30 | v3: ground T/L/S checks on the last real view, not on an error message |
| `d71b5d7` | `5bf54d6` | 2026-09-30 | Results 2026-09-30: Qwen2.5-7B baseline vs harness on BabyAI (112 tasks), ablation, reproduction |
| `156f04f` | `04b5336` | 2026-09-30 | Add v3 dev28 run to 2026-09-30 results: mechanism fixes work, outcome not better |
| `1ac5693` | `33ad9a7` | 2026-09-30 | run.py: --temperature and --seed for repeated sampled runs |
| `f8ebebd` | `fa7398a` | 2026-09-30 | smoke.py: --temperature and --seed |
| `88092d8` | `c2ad528` | 2026-09-30 | Merge main (temperature/seed options, results) into dev-v3 |
| `c5ad3a9` | `21d785d` | 2026-09-30 | v4: E names the actions already tried from the current view |
| `ee5fda0` | `6e46b5e` | 2026-09-30 | Variance queue and report: 3 sampled seeds per configuration, paired bootstrap |
| `648be24` | `6731972` | 2026-10-03 | Merge v3: grounding on the last real view, 'drop <obj>' repair, neutral loop note |
| `f5e7d60` | `e65da42` | 2026-10-03 | Variance results: harness effect +30.6 points [18.3, 43.8]; v3 vs v2 not distinguishable |
| `495a914` | `16d43e0` | 2026-10-04 | Provenance in summary.json (commit, AgentBoard, Ollama, model digest); local dashboard with figures |
| `ecbc08a` | `c0c0635` | 2026-10-04 | models.sh: dev28 baseline + harness for the other small models, smoke-gated |
| `eb76c0e` | `a0e7535` | 2026-10-04 | v4 variance: no change vs v3 (+0.0 [-4.5, +4.3]); not merged. Exploration subset note |
| `d0f4484` | `dbd4e1d` | 2026-10-04 | v4 variance results (not distinguishable from v3; not merged); README: dashboard and provenance |
| `6ea8563` | `1e649ca` | 2026-10-04 | Merge dashboard, provenance, models.sh, v4 results |
| `9f966c7` | `da37bc1` | 2026-10-04 | Qualify the exploration claim: not reproduced in sampled runs, unresolved |
| `74237d9` | `220a808` | 2026-10-07 | Llama-3.1-8B baseline vs harness (24.7 -> 59.5% progress); models_report.py with AgentBoard's published larger models as reference |
| `198864f` | `5b0afdd` | 2026-10-07 | README: status 2026-10-07, second model, pending runs |
| `b90b390` | `16cabbc` | 2026-10-07 | README: describe the harness and its development without version labels |
| `6327ba1` | `77c771f` | 2026-10-20 | README: component descriptions match the code; scripts list; next steps |
| `6ba06ac` | `8160fb8` | 2026-10-20 | README: correct command for repeated runs |
| `cba774e` | `7b66f6f` | 2026-10-20 | Comparisons are base vs harness for each model only; remove published larger-model reference |
| `7f6022d` | `8813809` | 2026-11-04 | run.py: provenance falls back to the Ollama API when the CLI is not on PATH |
| `0ebd1d5` | `ceba324` | 2026-11-04 | run.py: OLLAMA_HOST selects the Ollama server (default unchanged) |
| `71139bd` | `1d01366` | 2026-11-04 | final_report.py: baseline vs harness per model at temperature 0 and over seeds |
| `2402416` | `957ce34` | 2026-11-04 | llm.py: send think=false to models that declare a thinking capability |
| `77e327e` | `9215501` | 2026-11-04 | run.py: provenance falls back to the Ollama API when the CLI is not on PATH |
| `85ab399` | `7fa6614` | 2026-11-04 | L: refuse 'drop' when a wall, box, ball or key is directly in front |
| `8237254` | `1393136` | 2026-11-04 | L: door preconditions (closed needs toggle; locked needs a key of its colour) |
| `fc1a96e` | `763d42f` | 2026-11-04 | run.py: OLLAMA_HOST selects the Ollama server (default unchanged) |
| `0a2f477` | `f288605` | 2026-11-04 | final_report.py: baseline vs harness per model at temperature 0 and over seeds |
| `ee1ef62` | `82eb396` | 2026-11-04 | llm.py: send think=false to models that declare a thinking capability |
| `050b927` | `8a4d097` | 2026-11-04 | Fix a crash in AgentBoard's action parser (VanillaAgent, both arms) |
| `8513ec2` | `64c20da` | 2026-11-04 | failure_table.py: where the steps go, several models side by side |
| `b8c77a7` | `2dddc42` | 2026-11-04 | README: L component as frozen (drop in front, door rules) |
| `faf29ef` | `29e18a7` | 2026-11-04 | Fix a crash in AgentBoard's action parser (VanillaAgent, both arms) |
| `f447bd2` | `91fad92` | 2026-11-04 | final_check.py: validate every final run (tasks, trace, failed calls, provenance) |
| `590ef48` | `5c2ea99` | 2026-11-04 | scripts/grogu: the scripts that produced the final runs on grogu (orchestrator, workers, watchdog, no-quirk, Phi rerun) |
| `c607f93` | `ab18619` | 2026-11-04 | final_report.py: --latex prints the table rows for the thesis |
| `54bdafd` | `9e79644` | 2026-11-04 | thesis_figures.py: progress by step (4 models, 112 tasks) and gain with intervals (10 models) |
| `2215d20` | `3423c94` | 2026-11-04 | Final evaluation on grogu: 10 models, raw runs, reports, figures; README results |
| `38d54d1` | `0a1921e` | 2026-11-04 | Second batch on grogu: Llama ablation, correction on all ten models, all 112 tasks for the six newer models (146 runs) |
| `120d6f8` | `1bf6661` | 2026-11-05 | thesis_figures.py: gain against baseline progress, ablation levels, and progress by step for all ten models |
| `1beb169` | `36f486e` | 2026-11-05 | README: status after the final evaluation, current file list and next steps |
| `a3c1852` | `e3d49fb` | 2026-12-10 | Results by task complexity and trade-offs in time and context (complexity_tradeoffs.py); README: how to reproduce the thesis |
