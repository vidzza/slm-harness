# Harness v0.2 — prototipo funcional (enchufado a τ-bench)

Prototipo del harness de la tesis, conectado a **τ-bench** como agente, corriendo
contra modelos locales de **Ollama** ($0). Permite testear el mismo modelo **con** y
**sin** harness (baseline vs full) sobre las mismas tareas, y la ablación
leave-one-out por componente.

## Arquitectura

```
τ-bench (entorno: tareas, tools, base de datos, oráculo)
   │
   └─ HarnessAgent  ← nuestro agente; subclase de LLMAgent
        ├─ system_prompt        : C inyecta notas de operación · T inyecta tools
        └─ _generate_next_message
             ├─ C  compacta observaciones viejas
             ├─ E  detecta acción repetida → nudge
             ├─ generate() ──► modelo (Ollama)
             ├─ check_gates()  ← T y L revisan la acción propuesta
             │     └─ si rechaza: feedback al MODELO como tool fallido → regenera
             └─ L/V  log JSONL por turno
```

**Por qué el baseline es válido:** `HarnessAgent` solo sobrescribe dos métodos.
Con todos los flags en off es *idénticamente* el `LLMAgent` de τ-bench — el
baseline no es un agente escrito por nosotros.

## Archivos
- `config.py` — los 6 flags (E, T, C, S, L, V) + presets `baseline`, `full`, `minus_*` y `ABLATION_SET`.
- `components.py` — la lógica de los componentes y la **capa de gates**.
- `agent.py` — `HarnessAgent` + el bucle de generación/rechazo/reintento.
- `pilot.py` — corre el A/B y saca métricas.
- `runs/` — salidas: `summary_*.json`, `turns_*.jsonl`.

## Los gates (el mecanismo central)

Un gate inspecciona la acción propuesta **antes** de que salga. Si la rechaza, el
harness le devuelve al modelo un **resultado de tool fallido** explicando qué
hizo mal, y el modelo **regenera** (hasta 2 reintentos).

| Gate | Componente | Dispara cuando |
|---|---|---|
| `post_action_done` | E | ya hubo un write exitoso y sigue llamando tools → `###STOP###` |
| `guessed_email` | T | autentica con un email que el usuario nunca dio |
| `bad_order_id` | T | usa un `#W...` que nadie proporcionó ni devolvió |
| `first_turn` | L | primera acción es tool call en vez de saludar |
| `premature_giveup` | L | `transfer_to_human_agents` sin haber hecho lookup |
| `auth` | L | acción de escritura sin autenticación exitosa |

**Tool subsetting (T).** Cuando la acción correcta es *hablarle al usuario*
(`guessed_email`, `first_turn`, `auth`), el reintento se genera **sin la lista de
tools**. Sin esto el modelo vuelve a alcanzar una tool aunque el feedback le diga
que no: con `qwen2.5:7b` seguía inventando emails a través de 3 rechazos. Con
subsetting, la acción correcta es la única disponible.

## Cómo correr

```bash
cd /Users/alejandrorodriguezloya/Documents/thesis
export HARNESS_MODEL=ollama/qwen2.5:7b HARNESS_DOMAIN=retail
export HARNESS_NUM_TASKS=5 HARNESS_MAX_STEPS=30
external/tau2-bench/.venv/bin/python harness/pilot.py run harness_baseline
external/tau2-bench/.venv/bin/python harness/pilot.py run harness_full
external/tau2-bench/.venv/bin/python harness/pilot.py compare
```

Variables: `HARNESS_MODEL` (`ollama/<nombre>`), `HARNESS_DOMAIN`
(retail/airline/mock/telecom), `HARNESS_NUM_TASKS`, `HARNESS_MAX_STEPS`,
`HARNESS_TASK_IDS` (ids específicos, sobreescribe NUM_TASKS).

**Los dos brazos deben correrse con las mismas variables.** `compare` se niega a
imprimir la tabla si detecta condiciones distintas.

Modelos disponibles localmente: `qwen2.5:7b`, `llama3.1:8b`, `phi4-mini`
(los tres de la tesis) + `qwen3:8b`, `qwen2.5-coder:7b`.

## Métricas del log de turnos

Cada turno emite un registro JSONL con:
- `gates_fired` — qué gates rechazaron acciones en ese turno
- `outcome` — `clean` (válida a la primera) · `recovered` (rechazada y luego
  corregida por el modelo) · `fallback` (agotó reintentos) · `terminal` (E cerró)
- `attempts` — cuántas generaciones tomó
- `repeat_detected` — E detectó acción repetida

`recovery_rate = recovered / (recovered + fallback)` es la métrica central de
v0.2: de las veces que el harness rechazó una acción, cuántas terminaron en una
acción válida.

## Qué cambió de v0.1 a v0.2 (y por qué importa)

v0.1 se reportó como funcional, pero al leer los logs tenía cuatro defectos:

1. **Los gates bloqueaban sin corregir.** El rechazo reemplazaba la respuesta con
   texto dirigido al *usuario*; el modelo nunca veía un error y reintentaba lo
   mismo. En un log de 103 turnos, **53 fueron el mismo bloqueo de email**. No era
   un harness funcionando: era un deadlock.
2. **El guardrail de auth estaba desarmado.** `_attempted_auth` daba por
   autenticado un intento *fallido*, así que un solo email inventado lo apagaba
   para el resto de la corrida.
3. **Grounding con falso positivo.** `bad_order_id` bloqueaba order ids que el
   **usuario había escrito en el chat** — comportamiento correcto, castigado.
4. **Métrica mal nombrada.** `auth_gates` contaba *cualquier* gate.

En v0.2 el rechazo viaja por el canal del que un modelo instruct sabe
recuperarse. Efecto medido en una tarea de retail con `qwen2.5:7b`:
**`recovery_rate` 0.0 → 1.0**, `deadlocked` 2 → 0.

### Hallazgo para la tesis
Que un guardrail *bloquee* no basta: **un guardrail que solo bloquea produce
deadlock en modelos pequeños**. Lo que funciona es rechazar + explicar por el
canal de error + restringir el espacio de acciones (subsetting). Esto es
directamente un resultado de RQ2 (qué mecanismo del componente importa), no solo
una nota de implementación.

## Limitaciones actuales
- **S** es mínimo en τ-bench (no hay filesystem); su valor se vería en tareas tipo pipeline.
- Los gates son **específicos de retail** (nombres de tools hardcodeados); generalizar por dominio.
- El usuario simulado corre con el **mismo modelo pequeño**, lo que introduce un confound (decisión pendiente con la asesora).
- Muestra chica — es un piloto, no evidencia final.
