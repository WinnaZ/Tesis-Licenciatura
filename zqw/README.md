# zqw

Shell interactivo para simular algoritmos cuánticos que usa Qiskit de base.
Divertite :)

## Instalación

Hace falta **Python 3.11 o más nuevo** (con 3.10 falla la instalación de numpy).

```bash
git clone -b git@github.com:WinnaZ/Tesis-Licenciatura.git
cd Tesis-Licenciatura/zqw
python3 -m venv .venv
source .venv/bin/activate        
pip install -r requirements.txt
```

Para abrir la terminal:

```bash
python workspace.py
```

## Cómo se usa la terminal

- `run <nombre> clave=valor ...` corre un algoritmo o experimento y guarda el
  resultado en `<nombre>_history` (por ejemplo `grover_history`).
- `graph <gráfico>` grafica el último resultado. También se le puede pasar una
  variable: `graph lorenz_curves grover_history`. Con `o=nombre` elegís el
  nombre del archivo. Los gráficos se guardan en `graphs/results/`.
- Si a `run` le falta un parámetro, te muestra todos los que acepta.
- **Sin espacios adentro de los valores**: `algo=Grover(n=4,m=2)` anda,
  `algo=Grover(n=4, m=2)` no.
- Además de los comandos acepta Python común, así que podés guardar resultados
  en variables (`a = grover_history`) y mirar sus atributos.
- `ls` lista los comandos, `reload` recarga el código sin cerrar el shell.

Para guardar un resultado entre sesiones:

```
>>> a = grover_history
>>> a.save()          # queda en .db/a.pkl
>>> load a            # en otra sesión
>>> vars              # lista lo guardado
```

## Algoritmos

### Grover

Búsqueda en una base de datos no estructurada.

```
>>> run grover n=4
>>> run grover n=5 m=2
>>> run grover n=4 solutions=[[1,0,1,1]]
```

| parámetro   | qué es                                                        | default           |
|-------------|---------------------------------------------------------------|-------------------|
| `n`         | cantidad de qubits                                            |                   |
| `m`         | cantidad de estados marcados (elegidos al azar)               | `1`               |
| `steps`     | iteraciones de Grover                                         | el óptimo, π/4·√(N/m) |
| `solutions` | estados marcados, como lista de bits empezando por el qubit 0 (`[1,0,1,1]` es \|1101⟩) | al azar |
| `noise`     | ruido, ver [Ruido](#ruido)                                    | sin ruido         |

Gráficos: `amplitud` (animación de las amplitudes, se exporta como GIF),
`histogram`, `lorenz_curves`, `majorization`.

### QFT

Transformada cuántica de Fourier aplicada a un estado de la base computacional.

```
>>> run qft n=4 m=5
```

| parámetro | qué es                                                  | default        |
|-----------|---------------------------------------------------------|----------------|
| `n`       | cantidad de qubits                                      |                |
| `m`       | estado de entrada \|x⟩, como número entre 0 y 2^n − 1   | `0`            |
| `steps`   | cuántos qubits procesar (menos de `n` = QFT a medias)   | `n`, completa  |
| `noise`   | ruido                                                   | sin ruido      |

Gráficos: `amplitud`, `histogram`, `lorenz_curves`, `majorization`.

### Deutsch-Jozsa

Decide con una sola consulta si una función es constante o balanceada.

```
>>> run deutschjozsa n=4 m=balanced
>>> run deutschjozsa n=4 m=constant_0
```

| parámetro | qué es                                                   | default    |
|-----------|----------------------------------------------------------|------------|
| `n`       | cantidad de qubits                                       |            |
| `m`       | tipo de oráculo: `balanced`, `constant_0`, `constant_1`  | `balanced` |
| `s`       | string secreto del oráculo balanceado, f(x) = x·s mod 2  | al azar    |
| `noise`   | ruido                                                    | sin ruido  |

Gráficos: `histogram`, `lorenz_curves`.

### Random circuit

Un circuito aleatorio como los del paper de Vallejos et al. Para promediar
muchos, ver [majorization_ensemble](#majorization_ensemble).

```
>>> run random_circuit n=6 gate_set=G3 steps=500 seed=1
>>> run random_circuit n=6 gate_set=G2 connectivity=nn initial_state='random_product'
```

| parámetro       | qué es                                                   | default    |
|-----------------|----------------------------------------------------------|------------|
| `n`             | cantidad de qubits                                       |            |
| `steps`         | cantidad de compuertas                                   | `500`      |
| `gate_set`      | `G1` = {CNOT, H, X}, `G2` = {CNOT, H, S}, `G3` = {CNOT, H, T} | `G2`  |
| `connectivity`  | sobre qué pares actúa el CNOT: `rn` (cualquiera), `all` (cualquiera, control < target), `nn` (vecinos), `ring` (vecinos en anillo) | `rn` |
| `initial_state` | `'zero'` o `'random_product'` (producto de qubits al azar) | `'zero'` |
| `record_every`  | cada cuántas compuertas se guarda el estado              | `25`       |
| `seed`          | misma seed, mismo circuito                               | al azar    |
| `noise`         | ruido                                                    | sin ruido  |

`G1`, `G2` y `G3` también se pueden escribir `RealClifford`, `Clifford` y
`CliffordT`. `G3` es universal, los otros dos no.

Gráficos: `lorenz_curves`, `majorization`, `histogram`, `amplitud`.

### Ruido

Todos los algoritmos aceptan `noise=`:

```
>>> run grover n=5 noise=Depolarization(0.01)
```

Ruidos disponibles: `Depolarization(p)`, `BitFlip(alpha)`, `PhaseFlip(alpha)`,
`BitPhaseFlip(alpha)`, `AmplitudeDamping(alpha)`, `PhaseDamping(alpha)`.

## Experimentos

### shots

Corre un algoritmo midiendo con shots en el simulador, paso por paso, en vez de
calcular el estado exacto. Anda con Grover y QFT.

```
>>> run shots algo=Grover(n=4) s=1024
>>> run shots algo=QFT(n=3,m=5) s=2048
```

| parámetro | qué es                         | default |
|-----------|--------------------------------|---------|
| `algo`    | el algoritmo, ya construido    |         |
| `s`       | shots por paso                 | `1024`  |

Gráficos: `histogram`, `lorenz_curves`, `majorization`.

### noise_robustness

Corre Grover con cada vez más ruido y busca dos umbrales: δ_maj, donde se rompe
la mayorización, y δ_adv, donde Grover deja de ganarle a la búsqueda clásica.

```
>>> run noise_robustness n=4 noise=Depolarization
>>> run noise_robustness n=4 noise=AmplitudeDamping delta_max=0.002
```

| parámetro    | qué es                                                   | default  |
|--------------|----------------------------------------------------------|----------|
| `n`          | cantidad de qubits                                       |          |
| `noise`      | tipo de ruido, **sin paréntesis** (se barre su parámetro) |          |
| `delta_max`  | ruido máximo del barrido                                 | `0.004`  |
| `delta_step` | paso del barrido                                         | `0.0001` |

Gráfico: `noise_robustness`. Para comparar varios en el mismo gráfico:

```
>>> dep = noise_robustness_history
>>> run noise_robustness n=4 noise=AmplitudeDamping
>>> amp = noise_robustness_history
>>> graph noise_robustness [dep,amp]
```

### majorization_ensemble

Corre muchas realizaciones de un circuito aleatorio y promedia sus curvas de
Lorenz. Es lo que reproduce el paper de Vallejos et al. (500 realizaciones de
8 qubits tardan unos segundos).

```
>>> run majorization_ensemble algo=RandomCircuit(n=8,gate_set=G1,steps=500,initial_state='random_product') realizations=500 seed=1
>>> G1 = majorization_ensemble_history
>>> run majorization_ensemble algo=RandomCircuit(n=8,gate_set=G2,steps=500,initial_state='random_product') realizations=500 seed=1
>>> G2 = majorization_ensemble_history
>>> run majorization_ensemble algo=RandomCircuit(n=8,gate_set=G3,steps=500,initial_state='random_product') realizations=500 seed=1
>>> G3 = majorization_ensemble_history
>>> graph avg_lorenz [G1,G2,G3]
>>> graph lorenz_fluctuations [G1,G2,G3]
```

| parámetro      | qué es                                                     | default |
|----------------|------------------------------------------------------------|---------|
| `algo`         | un `RandomCircuit(...)` ya construido                      |         |
| `realizations` | cuántas realizaciones promediar                            | `500`   |
| `seed`         | seed madre, de ahí salen las de cada realización           | al azar |
| `keep`         | cuántas realizaciones completas guardar (el promedio usa todas) | `25` |

Gráficos:
- `avg_lorenz`: curva de Lorenz promedio (Fig. 2 del paper). Con una lista
  `[G1,G2,G3]` superpone las familias; con `step=all` muestra todos los pasos.
- `lorenz_fluctuations`: su desviación estándar (Fig. 3 del paper).

Las realizaciones guardadas se pueden graficar una por una: `graph lorenz_curves G1[0]`.

## Si algo no anda

- **`graph` tira `AttributeError: ... has no attribute 'window'`**: pasa en Mac y
  en Linux sin Tk. El PNG igual se guarda en `graphs/results/`, lo que falla es
  abrir la ventana.
- **`SyntaxError: '(' was never closed`** en un `run`: seguramente hay un espacio
  adentro de un valor, ver [Cómo se usa el shell](#cómo-se-usa-el-shell).
