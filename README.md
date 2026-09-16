# Harness v0.1 — prototipo funcional (enchufado a τ-bench)

Prototipo del harness de la tesis, conectado a **τ-bench** como agente, corriendo
contra modelos locales de **Ollama**. Permite testear el mismo modelo **con** y
**sin** harness (baseline vs full) sobre las mismas tareas.

## Qué es cada archivo
- `config.py` — los 6 flags del harness (E, T, C, S, L, V) + presets `baseline`, `full`, `minus_*` (leave-one-out) y `ABLATION_SET`.
- `components.py` — la lógica de los componentes (v0.1):
  - **C** (context manager): inyecta notas de operación reutilizables + **compacta** observaciones viejas para no saturar la ventana.
  - **E** (execution loop): **detecta acciones repetidas** e inyecta un aviso de "no repitas".
  - **T** (tool registry): recordatorio de los nombres de herramientas (sin quitar herramientas en v0.1, para no romper tareas).
  - **L/V**: logging por turno a JSONL.
- `agent.py` — `HarnessAgent` (subclase del agente de τ-bench). Con todos los flags off = agente base (baseline); con flags on = harness. Se registra como agente de τ-bench vía `make_factory`.
- `pilot.py` — corre el A/B (baseline vs full) y saca métricas.
- `runs/` — salidas: `summary_*.json`, `turns_*.jsonl`.

## Cómo correr (con el venv de τ-bench, Python 3.12)
```bash
cd /Users/alejandrorodriguezloya/Documents/thesis
export HARNESS_NUM_TASKS=2 HARNESS_MAX_STEPS=30 HARNESS_MODEL=ollama/qwen2.5-coder:7b
external/tau2-bench/.venv/bin/python harness/pilot.py run harness_baseline
external/tau2-bench/.venv/bin/python harness/pilot.py run harness_full
external/tau2-bench/.venv/bin/python harness/pilot.py compare
```
Variables: `HARNESS_MODEL` (cualquier modelo de Ollama con `ollama/<nombre>`),
`HARNESS_DOMAIN` (retail/airline/mock/…), `HARNESS_NUM_TASKS`, `HARNESS_MAX_STEPS`.

## Resultado del primer test (v0.1, 2026-09-03)
Dominio `retail`, modelo `qwen2.5-coder:7b`, 2 tareas.

| agente | pass^1 | avg_reward | avg_steps | loops detectados |
|---|---|---|---|---|
| baseline (16 pasos) | 0.0 | 0.0 | 9.0 | — |
| full (16 pasos)     | 0.0 | 0.0 | 9.0 | 10 |
| baseline (30 pasos) | 0.0 | 0.0 | 16.0 | — |
| full (30 pasos)     | 0.0 | 0.0 | 16.0 | 24 |

**Lectura honesta:**
1. **El pipeline funciona end-to-end**: harness v0.1 enchufado a τ-bench, corriendo local, gratis, con métricas.
2. **Floor effect confirmado** (lo predijo `TASK_DESIGN.md`): las tareas de retail son demasiado difíciles para un 7B → falla **con y sin** harness (reward 0), así que aún **no hay señal en el reward**.
3. **El harness SÍ está activo**: el componente E (loop control) detectó **24 acciones repetidas** — evidencia de que el modelo pequeño entra en bucles y el harness lo caza.

### Resultado principal v0.1 — modelo instruct + guardrail de auth (`qwen2.5:7b`, 5 tareas retail)

Diagnóstico del fallo del baseline (visto en los logs): va **directo** a `exchange_delivered_order_items` con **IDs inventados**, sin autenticar ni buscar el pedido → falla → se **rinde** con `transfer_to_human_agents`.

Mejoras aplicadas al harness: notas de operación reforzadas (C) + **guardrail de autenticación (L)** que bloquea cualquier acción de escritura si el usuario no fue autenticado y obliga a pedir el email.

| agente | pass¹ | reward | pasos prom. | topó límite | loops detectados | auth bloqueadas |
|---|---|---|---|---|---|---|
| **baseline** | 0.0 | 0.0 | 16.0 | **5/5** | 0 | 0 |
| **full harness** | 0.0 | 0.0 | **13.2** | **4/5** | **30** | **4** |

**Lectura:**
- **Reward/pass siguen en 0** (floor effect: completar un *exchange* de retail de punta a punta excede a un 7B).
- **Pero el harness funciona y se nota en números:**
  - **Autenticación forzada:** el guardrail bloqueó **4** intentos de acción sin autenticar y obligó a pedir el email (el baseline nunca autentica).
  - **Menos bucles / menos desperdicio:** detectó **30** acciones repetidas; pasos promedio **16 → 13.2**.
  - **Menos "flailing":** el baseline agota el límite en **5/5** tareas; el full baja a **4/5** (una termina de forma natural).

**Conclusión v0.1:** prototipo **funcional** y harness que **cambia el comportamiento del modelo pequeño en la dirección correcta, de forma cuantificada** (autentica, deja de repetirse, desperdicia menos pasos). Falta cruzar el umbral de **reward**, que requiere atacar el floor effect.

### Siguiente paso para señal en reward (discusión de la junta)
- Tareas más fáciles (ids específicos tipo *cancelar pedido pendiente*, o dominio `mock`), y/o subir `max_steps`.
- Un componente de **planning (E)** más fuerte que imponga el orden autenticar→buscar→verificar→confirmar.
- Probar los otros modelos instruct (Llama-3.1-8B, Phi-4-mini) y ampliar N/K.
- Luego: ablación leave-one-out (RQ2) y por tamaño de modelo (H1).

## Limitaciones de v0.1 (a mejorar)
- T no hace subsetting real todavía (solo recordatorio) para no romper tareas.
- S es mínimo en τ-bench (no hay workspace de archivos); su valor se verá mejor en tareas tipo pipeline.
- El guardrail de auth es específico de retail (hardcode de nombres de tools); generalizarlo por dominio.
- Muestra chica (5 tareas) — es un piloto, no evidencia final.
