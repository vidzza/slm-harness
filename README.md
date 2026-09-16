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

## Resultados

Las tareas se eligen por **tier de dificultad** (número de acciones requeridas por
el oráculo) con `select_tasks.py`. Correr "las primeras N tareas" no es un
diseño: en retail las primeras son de las más difíciles.

### Tier 1 (factibilidad) — 6 tareas de una acción, `qwen2.5:7b`, 25 pasos

| métrica | baseline | full harness |
|---|---|---|
| **pass^1 / reward** | **0.00** | **0.17** |
| terminación limpia | 0/6 | **2/6** |
| pasos promedio | 13.0 | **11.5** |
| topó el límite | 6/6 | **4/6** |
| intentos de rendirse | **59** (82% de turnos) | **8** (13%) |
| lookups | 12 | **21** |
| acciones de escritura | 1 | **17** |
| rechazos recuperados | — | 15 de 18 |
| rechazos sin salida | — | **0** |
| tasa de recuperación | — | **1.00** |

**Todas las facetas se mueven juntas.** El agente con harness completa una tarea;
el baseline ninguna. El oráculo lo confirma por sus dos criterios (`db_match:
true`, `action_match: true`) — no es un atajo.

**La trayectoria exitosa** (tarea 83) es exactamente el flujo que el harness
busca producir:

```
saluda y pide identidad                          (L: no actúa de inmediato)
find_user_id_by_name_zip  → chen_silva_7485      (autenticado)
get_user_details          → pedidos reales
get_order_details(#W9571698)                     (T: id del tool, no inventado)
return_delivered_order_items(credit_card)
   → Error: "Payment method should be the original payment method"
return_delivered_order_items(gift_card_7250692)  (el modelo se recupera solo)
   → éxito
###STOP###                                       (E: cierre limpio → el oráculo evalúa)
```

La recuperación a media trayectoria la hizo **el modelo** leyendo el error de la
herramienta. El harness aportó las *condiciones* para que fuera posible (un id
real, una sesión autenticada), no la recuperación.

### Tier 3 (estrés) — 5 tareas de 5+ acciones

Reward 0 en ambos brazos y pasos idénticos (16.0 vs 16.0): sin señal en éxito ni
eficiencia. Pero ambos brazos usan exactamente 75 turnos y el baseline gasta 53
(**71%**) intentando transferir a un humano, contra 4 del full — **abandono
prematuro −92%**.

> **Nota metodológica.** En el tier 3, un índice agregado de "confiabilidad"
> habría reportado *cero efecto*. El efecto solo se ve porque la confiabilidad se
> mide como **facetas separadas y contables**. Valida §4.4 del manuscrito.

### Corrección respecto a v0.1
El README anterior reportaba pasos 16 → 13.2 y límite 5/5 → 4/5 como mejoras del
harness. Con el livelock arreglado esas diferencias **desaparecen** en el tier 3
(16 vs 16, 5/5 vs 5/5). Aquella "eficiencia" era un artefacto: el agente parecía
más eficiente porque se descarrilaba antes, no porque trabajara mejor.

### Aviso de instrumentación (importante)
Llegar al reward>0 requirió arreglar una falla **del propio harness**: el regex de
email absorbía el punto final de la oración, así que un correo escrito como
*"my email is a@b.com."* se guardaba con el punto y nunca coincidía con el
argumento del modelo. **El guardrail rechazaba la acción correcta** — 37 de 41
rechazos eran este falso positivo, y el agente se quedaba pidiendo un dato que ya
tenía.

Las métricas agregadas lo escondían por completo: conteo de rechazos alto y
recuperación 1.00, que se leen como un guardrail sano. Solo apareció leyendo las
transcripciones. **Un guardrail que rechaza acciones correctas es peor que no
tener guardrail**, porque consume el presupuesto de pasos aparentando funcionar.
`test_gates.py` tiene ahora casos de regresión para identificadores dentro de
oraciones con puntuación normal.

## Qué cambió de v0.1 a v0.2 (y por qué importa)

v0.1 se reportó como funcional, pero al leer los logs tenía cuatro defectos:

1. **Los gates bloqueaban sin corregir.** El rechazo reemplazaba la respuesta con
   texto dirigido al *usuario*; el modelo nunca veía un error y reintentaba lo
   mismo. En un log de 103 turnos, **53 fueron el mismo bloqueo de email**. No era
   un harness funcionando: era un livelock.
2. **El guardrail de auth estaba desarmado.** `_attempted_auth` daba por
   autenticado un intento *fallido*, así que un solo email inventado lo apagaba
   para el resto de la corrida.
3. **Grounding con falso positivo.** `bad_order_id` bloqueaba order ids que el
   **usuario había escrito en el chat** — comportamiento correcto, castigado.
4. **Métrica mal nombrada.** `auth_gates` contaba *cualquier* gate.

Un quinto defecto lo encontró `test_gates.py`: el **orden** de los gates. Un write
sin autenticar y con order id no grounded disparaba `bad_order_id`, cuya
corrección ("lista los pedidos del usuario") el agente **no puede ejecutar** sin
autenticarse primero. Ahora el orden sigue la precedencia de la política.

### Hallazgo para la tesis
Que un guardrail *bloquee* no basta: **un guardrail que solo bloquea produce
livelock en modelos pequeños**. Lo que funciona es rechazar + explicar por el
canal de error + restringir el espacio de acciones (subsetting). Esto es
directamente un resultado de RQ2 (qué mecanismo del componente importa), no solo
una nota de implementación. Está en `thesis.tex` §3.5 y Fig. 3.3.

## Limitaciones actuales
- **S** es mínimo en τ-bench (no hay filesystem); su valor se vería en tareas tipo pipeline.
- Los gates son **específicos de retail** (nombres de tools hardcodeados); generalizar por dominio.
- El usuario simulado corre con el **mismo modelo pequeño**, lo que introduce un confound (decisión pendiente con la asesora).
- Muestra chica — es un piloto, no evidencia final.
