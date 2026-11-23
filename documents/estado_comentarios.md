# Estado de los comentarios de la tesis

Corte: 2026-11-23. Fuentes: `comentarios_tesis.md`, commits `2.1 Done` … `2.9 Done` (2026-11-18) y los cambios marcados en verde con `\cambioverde` / `\borradoverde`.

## Resumen

| Capítulo | Total | Hechos | Pendientes |
|---|---:|---:|---:|
| 2 · Marco Teórico | 58 | 24 | 34 |
| 3 · zqw | 4 | 0 | 4 |
| 4 · Flechas | 7 | 0 | 7 |
| 5 · Robustez Grover | 10 | 0 | 10 |
| 6 · Robustez QFT | 4 | 0 | 4 |
| 7 · Conclusiones | 2 | 0 | 2 |
| **Total** | **85** | **24** | **61** |

## Capítulo 2 · Marco Teórico

### Hecho y commiteado

| # | Comentario | Commit |
|---|---|---|
| 2.1 | seca → ceca en todo el texto | `7a5d850` |
| 2.2 | Referenciar Figura 2.1 | `ddea73d` |
| 2.3 | Aclarar $p_a$, $p_b$ como vectores | `8d9f31a` |
| 2.4 | Referenciar Figura 2.2 | `77a30e4` |
| 2.5 | «simplex» como noción geométrica (+ Boyd & Vandenberghe) | `0aecfd0` |
| 2.6 | Monedas $a'$, $b'$ en vez de $d$, $e$ | `6394501` |
| 2.7 | Citar a Shannon (1948) | `86119ca` |
| 2.8 | Cita injustificada en «se niega a contestar» | `21707d3` |
| 2.9 | Quitar referencia en «Dirac» | `d1fbc05` |
| 2.11 | seca-seca → ceca-ceca (salió con 2.1; no queda «seca» en el texto) | `7a5d850` |

### Hecho, marcado en verde (commit `Chapter 2 comments: green change marks and fixes`)

| # | Comentario | Cambio |
|---|---|---|
| 2.10 | $\psi_n$ choca con $n$ = número de qubits | $\psi_n \to \psi_N$, $\phi_n \to \phi_N$, $\sum^n \to \sum^N$ ($N = 2^n$, como en Grover) |
| 2.13 | dibujar → representar | ✔ |
| 2.14 | Referenciar Figura 2.6 (Bloch) | `(Figura~\ref{fig:bloch})` |
| 2.17 | matriz de densidad → matriz densidad | Solo en la Definición 2.3. Siguen con «de» el título de la subsección, el resto del Cap. 2 y los Caps. 4 y 5 |
| 2.18 | «en la base computacional» | ✔ |
| 2.19 | sirve para → sirve para representar | ✔ |
| 2.21 | Referenciar Figura 2.7 (controladas) | ✔ |
| 2.23 | Referenciar Figura 2.9 (SWAP) | ✔ |
| 2.33 | Referenciar Figura 2.10 (DJ clásico) | ✔ |
| 2.34 | Referenciar Figura 2.11 (DJ cuántico) | ✔ |
| 2.35 | Referenciar Figura 2.12 (algoritmo genérico) | ✔ |
| 2.39 | Referenciar Figura 2.14 | Ya estaba referenciada (`\ref{fig:grover-4q-amplitud}`, línea 744) |
| 2.47 | Referenciar Figura 2.16 (agujas QFT) | `\ref{fig:qft-agujas}` |
| 2.51 | «Ventaja cuántica en complejidad de consultas» | ✔ |

### Pendientes

| # | Pág. | Qué hay que hacer |
|---|---|---|
| 2.12 | 10 | «medirlos [5]»: cambiar la cita por Nielsen o sacarla |
| 2.15 | 11 | La medición es *una* de las conexiones; citar Bellomo & Bosyk (2019) |
| 2.16 | 11 | Definición 2.3: citar Nielsen en vez de Gawron |
| 2.20 | 12 | Reescribir el párrafo de evolución unitaria (texto propuesto por el revisor) |
| 2.22 | 14 | Citar paper(s) del teorema de no clonación (opcional) |
| 2.24 | 15 | Aclarar el límite de la analogía de las dos monedas |
| 2.25 | 15 | Reemplazar el cierre por el párrafo $\lvert+\rangle$ vs $I/2$ propuesto |
| 2.26 | 15 | disclaimer → aclaración |
| 2.27 | 15 | Decir que la coherencia es respecto de una base (la base incoherente = computacional) |
| 2.28 | 16 | Definición 2.6: citar Baumgratz et al. (hoy cita `shi2017coherence`) |
| 2.29 | 16 | Definición 2.6: aclarar «respecto de la base computacional» |
| 2.30 | 17 | Citar Cormen et al. |
| 2.31 | 17 | La diferencia no es el determinismo (existen algoritmos probabilísticos/BPP); sacar la negrita |
| 2.32 | 17 | «no lo es» → «no necesariamente»; hay algoritmos cuánticos deterministas |
| 2.36 | 19 | Revisar el primer signo menos en $O\lvert x\rangle = -(-1)^{f(x)}\lvert x\rangle$ |
| 2.37 | 20 | Definir $\alpha$ antes de $\lvert-\alpha\rvert^2 = \lvert\alpha\rvert^2$ |
| 2.38 | 20 | Definir formalmente la media $\mu$ |
| 2.40 | 21-22 | Explicar la aproximación o citar Nielsen |
| 2.41 | 22 | $k_{\text{opt}} = \dots$ → $\approx$ |
| 2.42 | 22 | Referenciar Figura 2.15 (`fig:grover-4q-amplitud-pasado`) |
| 2.43 | 22 | Subfiguras (c) y (d) de la iteración 4 sin numeración |
| 2.44 | 22 | «que conviene conocer» → «que analizamos» |
| 2.45 | 22 | Reformular: la QFT es una tarea bien definida que aparece como subrutina |
| 2.46 | 23 | Analogía del reloj (resaltado sin comentario, revisar) |
| 2.48 | 24 | Dejar explícito que la analogía vale partiendo de un estado de la base (comentario positivo) |
| 2.49 | 24 | Aclarar que es un criterio operacional (Gawron et al.); $\delta_{\text{adv}}$ no es «fin de la ventaja»; matizar conclusiones |
| 2.50 | 24 | «la volvemos a correr» → se repite de forma independiente para aumentar la probabilidad de éxito |
| 2.52 | 25 | Mismo criterio de confianza $C$ para el caso clásico |
| 2.53 | 25 | Ídem 2.52 (no vale la pena modificar mucho) |
| 2.54 | 25 | Comparación más justa: $Q \approx CN$ |
| 2.55 | 25 | Reemplazar $Q = N/2$ por $P_{\mathrm{cl}}(b)$ (texto propuesto; 15 consultas para $C = 0.95$) |
| 2.56 | 26 | Citar Nielsen, no Gawron, en «cualquier computadora cuántica va a tener ruido» |
| 2.57 | 26 | Separar tasas físicas y lógicas; citar Google Quantum AI (Nature 638, 2025) y Fowler et al. (PRA 86, 032324, 2012) |
| 2.58 | 27 | Quitar el salto de página después de 2.5.3 (`\newpage`, l. 1019) |

## Capítulo 3 · zqw (todo pendiente)

| # | Pág. | Qué hay que hacer |
|---|---|---|
| 3.1 | 31 | Borrar los saltos de página después de la introducción |
| 3.2 | 32 | Referencia para polimorfismo |
| 3.3 | 36 | Citar los constructores de canales de Aer |
| 3.4 | 39 | Definir la coherencia relativa de entropía en el marco teórico |

## Capítulo 4 · Flechas (todo pendiente)

| # | Pág. | Qué hay que hacer |
|---|---|---|
| 4.1 | 41 | «…paso a paso» → «en un algoritmo cuántico» |
| 4.2 | 41 | No fueron *todos* los algoritmos conocidos, y no es universal |
| 4.3 | 41 | «más concentrado que el inicial *y que todos los intermedios*» |
| 4.4 | 43 | ¿Falta la flecha de mayorización en QFT? |
| 4.5 | 44 | Antes de la Definición 4.2: introducir medidas de coherencia y monotonía bajo operaciones incoherentes ($\ell_1$ como ejemplo) |
| 4.6 | 44 | Sacar esa explicación del enunciado del teorema |
| 4.7 | 45 | QFT ídem; citar PRA 95, 032307 para la flecha de coherencia en Grover; ver Entropy 21, 260 (2019, sin verificar) |

## Capítulo 5 · Robustez de las Flechas en Grover con Ruido (todo pendiente)

| # | Pág. | Qué hay que hacer |
|---|---|---|
| 5.1 | 50 | Referenciar la Tabla 5.1 (y todas las tablas) |
| 5.2 | 50 | Aclarar «los dos modelos de ruido» (por compuerta / por iteración) |
| 5.3 | 50 | Columna $p_{\min}$: indicar $C$ |
| 5.4 | 50 | Indicar cuánto vale $C$ |
| 5.5 | 51 | Explicar los puntos pegados a $\delta = 0$; considerar un inset |
| 5.6 | 51 | Indicar $C$ en la nota de $p_{\min}$ |
| 5.7 | 52 | Dejar solo la Figura 5.4 (ampliada) y borrar la 5.3 |
| 5.8 | 55 | Aclarar que solo se usó la norma $\ell_1$ |
| 5.9 | 56 | Comentario positivo (Figura 5.6 muestra directo lo útil) |
| 5.10 | 59 | Agregar un gráfico modelo para la flecha de coherencia (ruido por iteración) |

## Capítulo 6 · Robustez de las Flechas en QFT con Ruido (todo pendiente)

| # | Pág. | Qué hay que hacer |
|---|---|---|
| 6.1 | 66 | Gráfico de dónde se mete el ruido, como en Grover |
| 6.2 | 66 | Mostrar con un gráfico (en el Cap. 5) que la última iteración es la más débil |
| 6.3 | 66 | El criterio de ventaja vale en el modelo oracular, no solo en Grover; no llamarlo «criterio de Gawron» (es una variante) |
| 6.4 | 68 | Figura 6.1: quedó $\delta_{\text{adv}}$ en la leyenda |

## Capítulo 7 · Conclusiones (todo pendiente)

| # | Pág. | Qué hay que hacer |
|---|---|---|
| 7.1 | 71 | El Teorema 4.2 no vale solo para Grover |
| 7.2 | 72 | Aclarar en los títulos 7.1–7.3 que son observaciones sobre Grover |
