# Resultados 2026-09-30 — Qwen2.5-7B en AgentBoard BabyAI, sin harness vs. con harness

Todo lo de esta carpeta sale de corridas reales (datos crudos en `runs/`). Reportes
completos generados por `scripts/report.py`: [`all112/REPORT.md`](all112/REPORT.md) y
[`dev28/REPORT.md`](dev28/REPORT.md). Bitácora de la noche: `runs/overnight.log`.

Condiciones: Qwen2.5-7B-Instruct (4 bits, Ollama), temperatura 0, 30 pasos por tarea, una
corrida por configuración. Baseline = el agente de referencia de AgentBoard (VanillaAgent)
sin cambios. Harness = versión v2 (commit `3d352fb`).

## 1. Resultado principal — las 112 tareas de BabyAI

| | Sin harness | Con harness | Cambio |
|---|---|---|---|
| Progreso (%) | 41.7 | **66.5** | +24.7 |
| Éxito (%) | 25.9 | **57.1** | +31.2 |
| Progreso, tareas fáciles (86) | 44.8 | 72.7 | +27.9 |
| Progreso, tareas difíciles (26) | 31.7 | 45.9 | +14.2 |
| Acciones válidas (grounding) | 59.6 | 90.9 | +31.3 |
| Pasos por tarea | 24.6 | 17.1 | −7.5 |
| Llamadas al modelo | 2751 | 2292 | −459 |

Por tarea: el progreso subió en 53, bajó en 8 y quedó igual en 51. Tareas nuevas resueltas: 36;
tareas que se dejaron de resolver: 1. Sign test exacto: p = 3×10⁻⁹.

**Hasta dónde llega, paso a paso** (progreso promedio):

| Después del paso | 5 | 10 | 15 | 20 | 25 | 30 |
|---|---|---|---|---|---|---|
| Sin harness | 26.2 | 33.4 | 36.5 | 38.9 | 41.1 | 41.7 |
| Con harness | 46.7 | 55.7 | 60.8 | 62.8 | 64.4 | 66.5 |

Gráfica: [`all112/progress_by_step.png`](all112/progress_by_step.png).

## 2. En qué mejora (a qué dedica sus pasos)

| | Sin harness | Con harness |
|---|---|---|
| Acciones que el entorno no reconoce | 43.1% de los pasos | 7.8% |
| Volver a una vista ya vista (dar vueltas) | 27.6% | 25.1% |
| Racha más larga de la misma acción (promedio) | 6.1 | 2.3 |
| Chocar con la pared | 0.8% | 3.0% |

El cambio grande es que **el agente deja de gastar pasos en acciones inválidas**: casi la mitad de
los pasos del baseline eran acciones que el entorno no reconoce.

## 3. Cómo lo logra (ablación, 28 tareas)

| Configuración | Progreso (%) | Éxito (%) | Cambio vs. completo |
|---|---|---|---|
| Sin harness | 36.3 | 25.0 | |
| Harness completo | 71.1 | 60.7 | — |
| sin T (validar/aterrizar acciones) | 54.8 | 46.4 | −16.4 |
| sin C (reglas + compactación) | 59.1 | 42.9 | −12.1 |
| sin S (resumen de estado) | 65.2 | 53.6 | −5.9 |
| sin E (detección de ciclos) | 65.5 | 53.6 | −5.6 |
| sin L (precondiciones) | 71.1 | 57.1 | 0.0 |
| completo, **sin** corregir "pick up"→"pickup" | 54.8 | 46.4 | −16.4 |

- **T y C cargan la mayor parte del efecto**; S y E aportan menos; L no aporta en progreso.
- Las caídas suman 40 puntos y el efecto total es 35: **los componentes interactúan**, no suman
  por separado.

## 4. Lo que hay que decir con honestidad

1. **Cerca de la mitad de la mejora es corregir un defecto del benchmark.** La instrucción de
   AgentBoard le dice al modelo "pick up <obj>", pero el entorno solo acepta "pickup <obj>". El
   harness manda la forma que el entorno acepta. Sin esa corrección el harness sigue mejorando
   mucho (36.3 → 54.8 de progreso; 25.0 → 46.4 de éxito en 28 tareas), pero no 71. Todo el aporte
   medible de T en esta muestra coincide con esa corrección (−16.4 en ambos casos).
2. **El harness empeora las tareas de exploración.** Por nivel: KeyCorridor −21, FindObj −15,
   GoToSeq −10, Open −8. Ahí revisitar una vista es normal y la nota de ciclos de E estorba.
   En cambio gana mucho en recoger/abrir/desbloquear (Pickup*, Unlock*, OpenRedDoor: +25 a +87).
3. **Falsos positivos:** 6 de 530 rechazos fueron acciones válidas (el harness revisaba contra un
   mensaje de error en vez de contra la vista real). Corregido en v3.
4. **Pasos que siguieron inválidos tras los reintentos: 150**, casi todos por un mismo patrón: L
   bloquea "pick up" cuando ya carga algo, el modelo responde "drop <objeto>" y en BabyAI "drop" no
   lleva objeto. Corregido en v3.
5. **Una sola corrida, temperatura 0.** Falta medir la variación entre corridas.
6. **Reproducción de AgentBoard:** con el mismo modelo que ellos publicaron (Mistral-7B) y su prompt
   exacto, en 8 bits obtenemos 18.8% de progreso y 10.7% de éxito contra 22.0% y 14.3% publicados
   (28 tareas). Con el formato de chat de Ollama salía 11.3% y 0%: **el formato del prompt, con el
   mismo modelo, cambia el resultado muchísimo**.

## 5. Siguiente paso

- v3 (corrige los puntos 3 y 4): smoke aprobado (0 falsos positivos en 11 rechazos, 0 acciones
  mal formadas); corrida de 28 tareas en curso al cierre de este resumen.
- Rediseñar E para no castigar la exploración.
- Repetir corridas (varianza) y probar los otros dos modelos pequeños.
