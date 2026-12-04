# Comentarios sobre la tesis

En la primera revisión, el Capítulo 1 y el apéndice no tienen comentarios.

## Capítulo 2 · Marco Teórico

- [x] **2.1** · pág. 4 · «va a caer cara o seca con la misma probabilidad»
  > creo que es "ceca" pero se ocnsitente porque en varios lados dicce seca y luego decis ceca. elegi una, para mi es ceca

- [x] **2.2** · pág. 4 · Figura 2.1 (moneda balanceada)
  > esta figura no esta refernciada en el texto: si una ifgura no esta refernciada en el texto significa que no aporta la discusion. En todo caso agrega la referencia, asi con todas las figuras

- [x] **2.3** · pág. 4 · «llamemos $p_a$ y $p_b$ a sus probabilidades de caer seca o cara»
  > confuso, p_a es el vector de prblaidad tien (p_a, 1-p_a) o la probalidad de cara p_a de la moneda a (seca es complemento). Asicmo esta esccrito esta todo mezcaldo

- [x] **2.4** · pág. 4 · Figura 2.2 (monedas desbalanceadas)
  > no referenciada

- [x] **2.5** **[gbell]** · pág. 5 · «simplex»
  > guarda, es una noción geométrica, no solo un nombre

- [x] **2.6** · pág. 6 · $p_d = (0.5, 0.5, 0)$, $p_e = (0.6, 0.2, 0.2)$
  > seguiria llamanda a y ba las monedas, a' y b' si queres cambiar el nombres, porque "d" se confnde con la dimension

- [x] **2.7** · pág. 8 · Definición 2.2, Entropía de Shannon [12]
  > citaria a Shannon directametne:

  ```bibtex
  @ARTICLE{6773024,
    author={Shannon, C. E.},
    journal={The Bell System Technical Journal},
    title={A mathematical theory of communication},
    year={1948},
    volume={27},
    number={3},
    pages={379-423},
    keywords={},
    doi={10.1002/j.1538-7305.1948.tb01338.x}}
  ```

- [x] **2.8** · pág. 8 · «cuando alguna falla se niega a contestar [13]»
  > por que este cita aca?

- [x] **2.9** **[gbell]** · pág. 9 · «Dirac [5].»
  > no va esta ref

- [x] **2.10** · pág. 9 · el $\psi_n$ del vector columna de amplitudes
  > ojo que adelante usas n como numero de qubits y antes usaste d para la dimension.. para ser cosnistentes podes poenr d en esta subseccion en todos lados donde coresponda

- [x] **2.11** **[gbell]** · pág. 10 · «seca-seca, seca-cara, cara-seca»
  > ceca

- [x] **2.12** · pág. 10 · «lo único que podemos hacer es medirlos [5]»
  > por que esta refenrecia? pondir ale nielsen en todo caso

- [x] **2.13** · pág. 10 · «una forma muy útil de dibujar los estados»
  > representar

- [x] **2.14** · pág. 11 · Figura 2.6 (esfera de Bloch)
  > referencia al texto

- [x] **2.15** · pág. 11 · «La medición es lo que conecta a los estados cuánticos con la mayorización.»
  > la medicion es una de las formas que se conecta la mayorizacion con los estados cuanticos, hay otras por ejemplo las estuidadas aca:

  ```bibtex
  @inbook{Bellomo_Bosyk_2019, place={Cambridge}, title={Majorization, across the (Quantum) Universe}, booktitle={Quantum Worlds: Perspectives on the Ontology of Quantum Mechanics}, publisher={Cambridge University Press}, author={Bellomo, Guido and Bosyk, Gustavo M.}, editor={Lombardi, Olimpia and Fortin, Sebastian and López, Cristian and Holik, FedericoEditors}, year={2019}, pages={323–342}}
  ```

- [x] **2.16** · pág. 11 · Definición 2.3, Matriz de densidad [5]
  > nielsen

- [x] **2.17** **[gbell]** · pág. 11 · «matriz de densidad»
  > me suena raro "matriz de densidad"... la terminología más usual es "matriz densidad" sin el "de"

- [x] **2.18** · pág. 11 · «La probabilidad de medir $x$ ahora es el elemento diagonal»
  > en la base compultacional

- [x] **2.19** · pág. 12 · «La esfera de Bloch también sirve para los estados mixtos»
  > representar

- [x] **2.20** · pág. 12 · Sección 2.2.4, primer párrafo («Mientras no medimos, un estado cuántico evoluciona de forma lineal...»)
  > Un poco mas preciso:
  >
  > En ausencia de mediciones y suponiendo que el sistema está aislado, su estado cuántico evoluciona de forma lineal. Por lo tanto, la evolución de un sistema de $n$ qubits puede representarse mediante una matriz de $2^n\times 2^n$ que actúa sobre el vector de amplitudes. Para que esta transformación preserve la normalización de todos los estados, es decir, para que las probabilidades de los posibles resultados sigan sumando 1, la matriz debe ser unitaria.

- [x] **2.21** · pág. 13 · Figura 2.7 (compuertas controladas)
  > referenciarla

- [x] **2.22** · pág. 14 · «(gracias al teorema de no clonación)»
  > podes citar el/los papers si queres

- [x] **2.23** · pág. 14 · Figura 2.9 (SWAP con tres CNOT)
  *Resaltada sin comentario. Por el 2.2 se entiende que falta referenciarla en el texto.*

- [x] **2.24** · pág. 15 · la explicación de las dos monedas («Una primera explicación intuitiva es pensar en dos monedas que tiramos al aire...», todo el párrafo)
  > Hace algna alcracion de que es una analogia: esta analogía tiene un límite importante: una moneda clásica siempre tiene una configuración definida, mientras que un qubit puede encontrarse en una superposición de los estados $|0\rangle$ y $|1\rangle$.

- [x] **2.25** · pág. 15 · «Entonces la coherencia es la parte de la incertidumbre que se puede deshacer con compuertas, la que viene de que la moneda todavía está girando y no de no saber cómo cayó.»
  > Entonces, aunque $|+\rangle$ y $I/2$ tienen las mismas probabilidades de medición en la base computacional, no son físicamente equivalentes. El estado $|+\rangle$ tiene coherencia, y eso permite que sus amplitudes interfieran cuando aplicamos una compuerta como Hadamard. En cambio, $I/2$ representa una mezcla estadística de $|0\rangle$ y $|1\rangle$, sin coherencia entre ellos. La diferencia no está en las probabilidades iniciales, sino en cómo pueden combinarse las amplitudes y producir distintos resultados después de una transformación.

- [x] **2.26** · pág. 15 · «Un disclaimer importante es que la coherencia siempre se mide respecto de una base.»
  > evita el uso de anglicismo salvo que sea necesario: podes decir aclaracion

- [x] **2.27** **[gbell]** · pág. 15 · «Entonces, un estado sin coherencia es uno que tiene todo cero fuera de la diagonal, o sea, que en la base computacional se escribe»
  > Coincido con las observaciones de Martín: cuidado con no abusar de la analogía sin aclarar sus limitaciones. Por otro lado, tené cuidado cuando decís que un estado es o no "coherente" (o incoherente) a secas. La coherencia se dice siempre respecto de una base prefijada: la base incoherente. Es una noción relativa a la base. Al menos una vez tenés que decirlo, algo así como que nosotros vamos a mirar siempre la coherencia de los estados respecto de la base computacional.

  *Lo de la analogía parece referirse al 2.24.*

- [x] **2.28** · pág. 16 · Definición 2.6, Norma $\ell_1$ de coherencia [17]
  > citar  Baumgratz, et al (es tu referncia 1)

- [x] **2.29** **[gbell]** · pág. 16 · Definición 2.6, «La norma $\ell_1$ de coherencia de un estado $\rho$ de $n$ qubits es la suma de los módulos de todos sus elementos fuera de la diagonal,»
  > En esta definición también tendrías que aclarar que estás hablando de la coherencia respecto de la base computacional

- [x] **2.30** · pág. 17 · «la definición clásica de algoritmo, que es la que da Cormen et al.»
  > citar

- [x] **2.31** **[gbell]** · pág. 17 · «La diferencia más grande con la definición clásica es el determinismo.»
  > Acá creo que te estás metiendo un poco en un lío. Los algoritmos clásicos no son necesariamente deterministas: también existen algoritmos probabilísticos, y de hecho hay clases de complejidad definidas a partir de ellos (como BPP). La diferencia fundamental con la computación cuántica no es el determinismo, sino cómo se procesan las amplitudes de probabilidad y la posibilidad de interferencia. De mínima, no pondría la palabra "determinismo" en negrita, jaja

- [x] **2.32** · pág. 17 · «mientras que un algoritmo cuántico no lo es, porque la medición es probabilística»
  > necesariamente, pero hay algoritmos cuanticos deterministas tambien

- [x] **2.33** · pág. 17 · Figura 2.10 (versión clásica)
  > referncia

- [x] **2.34** · pág. 18 · Figura 2.11 (Deutsch-Jozsa)
  *Resaltada sin comentario. Por el 2.2 se entiende que falta referenciarla en el texto.*

- [x] **2.35** · pág. 18 · Figura 2.12 (esquema de un algoritmo que repite $k$ veces $U_f$ y $U$)
  *Resaltada sin comentario. Por el 2.2 se entiende que falta referenciarla en el texto.*

- [x] **2.36** · pág. 19 · el primer signo menos en $O|x\rangle = -(-1)^{f(x)}|x\rangle$
  > ?

- [x] **2.37** · pág. 20 · «ya que $|-\alpha|^2 = |\alpha|^2$»
  > donde dijiste que es alpha?

- [x] **2.38** · pág. 20 · $\alpha \longrightarrow 2\mu - \alpha$
  > lo mismo defini la media formalmente

- [x] **2.39** · pág. 21 · Figura 2.14 (amplitudes de Grover con 4 qubits)
  *Resaltada sin comentario. Por el 2.2 se entiende que falta referenciarla en el texto.*

- [x] **2.40** · págs. 21-22 · «De ahí sale, aproximadamente, la cantidad óptima de iteraciones,»
  > no se si queres explayarte un poco mas en la aproximacion sin t approx t? sino poen referencia al nielsen

- [x] **2.41** · pág. 22 · el «=» en $k_{\text{opt}} = \lfloor \frac{\pi}{4}\sqrt{N/M} \rfloor$
  > aproxmiado

- [x] **2.42** · pág. 22 · Figura 2.15 (al pasarnos de la cantidad óptima de iteraciones)
  *Resaltada sin comentario. Por el 2.2 se entiende que falta referenciarla en el texto.*

- [x] **2.43** · pág. 22 · subfiguras «(c) Iteración 4: oráculo» y «(d) Iteración 4: difusor»
  > estas figuras ni siquiera tiene numeracion

- [x] **2.44** · pág. 22 · «Otro algoritmo que conviene conocer es la transformada cuántica de Fourier»
  > por que? es my subjetivo?  en todo caso "que analizamos"

- [x] **2.45** **[gbell]** · pág. 22 · «A diferencia de Grover, no resuelve un problema por sí sola, sino que es una pieza que aparece adentro de muchos otros algoritmos, como la estimación de fase o el algoritmo de Shor [12].»
  > No me convence del todo decir que la QFT no resuelve un problema por sí sola. Implementar eficientemente la transformada de Fourier sobre un estado cuántico ya es una tarea computacional bien definida. Diría más bien que es una transformación que aparece como subrutina en muchos algoritmos importantes.

- [x] **2.46** · pág. 23 · «se puede leer el número, igual que con las agujas de un reloj se lee la hora.»
  *Resaltado sin comentario.*

- [x] **2.47** · pág. 23 · Figura 2.16 (las tres agujas de QFT $|101\rangle$)
  *Resaltada sin comentario. Por el 2.2 se entiende que falta referenciarla en el texto.*

- [x] **2.48** **[gbell]** · pág. 24 · «Mirada con lo que vimos hasta ahora, la QFT sobre un estado de la base hace lo contrario de Grover. Arranca en una distribución determinista, la más concentrada de todas, y termina en la de máxima incertidumbre.»
  > Acá está bueno que dejás en claro que la analogía de las monedas valía si partimos de un estado de la base computacional, pero no en general

- [x] **2.49** **[gbell]** · pág. 24 · título «Ventaja cuántica»
  > Acá hay una sutileza con el criterio de ventaja cuántica que usamos. Estamos comparando el costo clásico promedio (N/2 consultas) con el costo cuántico necesario para alcanzar una confianza del 95 %, así que la comparación no es del todo justa. Es más exigente para Grover y sirve como condición suficiente, pero no necesaria, para afirmar que hay ventaja cuántica.No creo que valga la pena las gráficas por esto. No es prioridad. De mínima, aclararía que estamos adoptando un criterio operacional particular, siguiendo a Gawron et al., y que \delta_adv indica cuándo deja de satisfacerse ese criterio, no necesariamente cuándo desaparece la ventaja cuántica. También matizaría un poco las conclusiones en ese sentido.

- [x] **2.50** · pág. 24 · «una corrida puede fallar, y en ese caso la volvemos a correr.»
  > ojo que en principio no sabes si te dio la respuesta correcta salvo que verifiques y esot tien costo tambien. dirialago asi:... puede fallar. Por eso, se repite el algoritmo de manera independiente para aumentar la probabilidad de éxito.

- [x] **2.51** · pág. 25 · título de la Definición 2.11, «Ventaja cuántica»
  > Ventaja cuántica en complejidad de consultas

- [x] **2.52** · pág. 25 · Definición 2.11, «$Q$ la cantidad de consultas que necesita el algoritmo clásico»
  > tenes que suar el mismo criterio para el caso clasico: el número mínimo de consultas clásicas necesarias para obtener una respuesta correcta con probabilidad al menos $C$

- [x] **2.53** **[gbell]** · pág. 25 · Definición 2.11, «Dada una confianza $C \in (0, 1)$»
  > Esto que dice Martín es lo que decía más arriba, idealmente deberíamos tomar la misma C para ambos algoritmos. Pero de nuevo, en cualquier caso son criterios operacionales no únicos, y no vale la pena modificar mucho por eso.

  *Por la posición parece referirse al 2.52, y "lo que decía más arriba" al 2.49.*

- [x] **2.54** **[gbell]** · pág. 25 · Definición 2.11, «es decir, si $Rq \le Q$»
  > Si fuéramos más justos en la comparación, tendríamos que tomar $Q \approx C N$, como la cantidad de consultas clásicas para tener una confianza C.

- [x] **2.55** · pág. 25 · «Un algoritmo clásico no tiene otra opción que ir probando los elementos de a uno, [...] en promedio la encuentra después de revisar la mitad, así que $Q = N/2$»
  > ojo tenes q usar el mismo criterio en el caso cuantico y calsico, aca esta usando un costo de confianza par ale cuantico y uno  de valro medio par ael clasico...  algo asi podes decir: Suponiendo que la solución está uniformemente distribuida entre los 16 elementos y que sabemos que existe exactamente una:
  >
  > Después de consultar $b$ elementos distintos, la probabilidad de haber encontrado la solución es $b/16$. Si además permitimos proponer uno de los elementos restantes sin consultarlo, la probabilidad de acierto aumenta a
  >
  > $$P_{\mathrm{cl}}(b)=\min\left\{\frac{b+1}{16},1\right\}.$$
  >
  > Esta última posibilidad es válida porque estamos evaluando la probabilidad de dar una respuesta correcta, no necesariamente de verificarla.
  > para el ejemplo...Para alcanzar $C=0.95$, hacen falta como máximo 15 consultas clásicas: con 14, la probabilidad óptima es $15/16=0.9375$, mientras que con 15 se identifica la solución con certeza por descarte.

- [x] **2.56** **[gbell]** · pág. 26 · «cualquier computadora cuántica va a tener ruido»
  > cita de nuevo a nielsen si querés, pero gawron no... sé que lo amás, pero es un montón jaja

- [x] **2.57** **[gbell]** · pág. 26 · «Para poder correr aplicaciones útiles haría falta llegar a un error cada $10^{12}$ operaciones, así que todavía hay que bajar la tasa de error unos nueve órdenes de magnitud.»
  > Acá revisaría la última afirmación, porque mezclás tasas de error físicas con lógicas creo. Googlee un poco y las tasas físicas que mencionás son razonables para compuertas de dos qubits en plataformas superconductoras avanzadas (por ejemplo, Google Quantum AI, Nature 638, 2025). Podés poner esa referencia como ejemplo reciente. Pero para computación tolerante a fallas no necesitamos reducirlas nueve órdenes de magnitud: los códigos de superficie tienen umbrales de error físico del orden del 1 % bajo ciertos modelos de ruido (Fowler et al., PRA 86, 032324, 2012), y permiten reducir los errores lógicos si aumentás el tamaño del código. Las tasas del orden de 10^-12 que mencionás creo que corresponden a requerimientos lógicos para algoritmos extensos. No sé si tenías alguna referencia de eso.

- [x] **2.58** · pág. 27 · espacio en blanco después de la Sección 2.5.3, Canales cuánticos
  > no hagas un salto de pagina aca

## Capítulo 3 · zqw

- [x] **3.1** · pág. 31 · espacio en blanco después de la introducción del capítulo
  > borra los saltos de paginas

- [x] **3.2** · pág. 32 · «Un principio de diseño muy útil es el polimorfismo.»
  > alguna referencia?

  *Posible referencia que pasó Zoe (para charlar): https://drive.google.com/file/d/1Sx74F6GENwQemwm1oUK_pOSlc2q7L1ht/view*

- [x] **3.3** · pág. 36 · «Para eso Aer tiene sus propios constructores de canales»
  > citar referencia

- [x] **3.4** · pág. 39 · «En cambio la coherencia relativa de entropía sale de la diagonal y de los autovalores»
  > esta no esta definida en el marco teorico

## Capítulo 4 · Flechas

- [x] **4.1** · pág. 41 · «cómo va cambiando la distribución de probabilidad del estado paso a paso [9]»
  > en un algoritmo cuantico

- [x] **4.2** **[gbell]** · pág. 41 · «Lo que encontraron es que, en todos los algoritmos cuánticos eficientes que se conocían hasta ese momento, la distribución se va concentrando, y no de cualquier manera, sino que cada paso mayoriza al anterior.»
  > Ojo, no probaron en TODOS los algoritmos conocidos hasta el momento. Tomaron algunos. Y además pronto vieron que no era un principio universal.

- [x] **4.3** · pág. 41 · «o sea que el estado final está más concentrado que el inicial.»
  > y que todos los intemedios

- [x] **4.4** · pág. 43 · nota al final de la flecha de mayorización, debajo de «Todo esto vale para el Grover ideal, sin ruido [10].»
  > Aca no faltaria la flecha en QFT?

- [x] **4.5** **[gbell]** · pág. 44 · justo antes de la Definición 4.2 («sin retroceder en la flecha de mayorización.»)
  > Acá, en algún lugar, creo que falta introducir un poco mejor qué entendemos por una medida de coherencia en general. En la sección 2.3 definiste directamente la norma l1, pero no explicaste que una propiedad fundamental de las medidas de coherencia es la monotonía bajo operaciones incoherentes. Entonces acá aparece C como una medida arbitraria y esa propiedad se usa enseguida en el teorema, sin haber sido presentada formalmente. Agregaría un párrafo breve antes de la Definición 4.2 que introduzca las medidas de coherencia en general y su propiedad de monotonía, aclarando que la norma l1 es un ejemplo. Me explico mejor, hace falta explicar que una medida de coherencia es "buena" si es monótona respecto de la transformaciones incoherentes. Porque esas son las medidas que dan sentido al teorema después.

- [x] **4.6** **[gbell]** · pág. 44 · en el teorema, «El algoritmo tiene flecha de coherencia para toda medida de coherencia que no crece con operaciones incoherentes.»
  > Esto es lo que mencionaba antes, pero explicarlo dentro del mismo teorema me parece que complica la lectura

- [x] **4.7** · pág. 45 · nota al final de la flecha de coherencia, debajo de «Igual que con la flecha de mayorización, todo esto vale para estados puros, o sea, para el Grover ideal.»
  > aca lo mismo que pasa con QFT?
  > cunado hablas de flecha decoherenceia en Groer tenes que citar est trabjo https://journals.aps.org/pra/abstract/10.1103/PhysRevA.95.032307
  > para otros alogrimos poder ver: file:///home/gbosyk/Descargas/entropy-21-00260.pdf

  *El segundo link es un archivo de su compu, no se abre desde acá. Por el nombre parece ser el artículo 260 del volumen 21 de Entropy (MDPI, 2019), sin verificar.*

## Capítulo 5 · Robustez de las Flechas en Grover con Ruido

- [x] **5.1** · pág. 50 · Tabla 5.1 (parámetros del barrido con ruido por compuerta)
  > igual q con las figuras todas la tablas tiene que ser refeerenceadas en el texto

- [x] **5.2** · pág. 50 · «que son los mismos para los dos modelos de ruido.»
  > aca te refris a por compuerta y por iteracion? aclara porque puedeo confundir con canles de ruido

- [x] **5.3** · pág. 50 · columna $p_{\min}$ de la tabla de iteraciones óptimas
  > C?

- [x] **5.4** · pág. 50 · «En cambio $p_{\min}$ baja a medida que crece $n$»
  > cuanto vale C?

- [x] **5.5** · pág. 51 · Figura 5.3, nota sobre los puntos pegados a $\delta = 0$
  > esto en realidad no tiene mucha gracia mostrarlo, directamente hablemos del experimento con el zoom

- [x] **5.5.1** . cap 5 
- > analizar que esta pasando en el rango entre que se rompe la mayorizacion pero no la ventaja. Pararse en ese punto y graficar las curvas de lorenz de uno o dos ruidos. Elegir la curva antes de que rompa, la que se rompe y la de despues que se rompe.

- [x] **5.5.2** . pág 51. Titulo 5.3.1 
- > pensar cambiar anatomia por mecanismo o estudio de ruptura

- [x] **5.5.3** . 
- > Vamos a graficar tambien, para 2 modelos de ruido interesantes, fijamos el delta maj  eje y: probabilidad, eje x: paso K.  
- Subcapitulo autopsia.
  
- [x] **5.6** · pág. 51 · Figura 5.3, segunda nota (sobre las curvas, debajo de la línea de $p_{\min}$)
  > para el pmin ten que decir cuanto vale C

- [x] **5.7** · pág. 52 · Figura 5.4 (la misma corrida, ampliada en la franja de los umbrales)
  > por que no dejas este grafico solametne y borras el otro? sino queda muy cuaderno de laboratorio, en la tesis reporta los resultados, los inermedios no hace falta

- [x] **5.8** · pág. 55 · título de la Sección 5.3.4, La flecha de coherencia
  > solo miraste con la nomra 1 de cohrencia no? porque en algun lados habias mencionado la entropia relativa de ocherncia

- [x] **5.9** · pág. 56 · Figura 5.6 (ruido por iteración, $n = 6$)
  > fijate que aca me mostras dirctamente le grafico que sirve

- [x] **5.10** · pág. 59 · título de la Sección 5.4.2, La flecha de coherencia
  > no algun grafico modelo para mostrar?

## Capítulo 6 · Robustez de las Flechas en QFT con Ruido

- [x] **6.1** · pág. 66 · título de la Sección 6.2, Dónde metemos el ruido
  > por que no hace un grafico como en Grover de donde esta el ruido?

- [x] **6.2** · pág. 66 · «En Grover la flecha se rompe en la última iteración porque es la que menos le suma al estado marcado, o sea que hay un paso más débil que los demás y el ruido lo encuentra.»
  > esto estrai bueno que lo muestres con lagun graficp en la capitulo anterror

- [x] **6.3** · pág. 66 · «el criterio de Gawron cuenta cuántas veces hay que repetir una búsqueda no estructurada para tener confianza en el resultado, y eso no tiene análogo acá.»
  > ojo que el citerio de ventaja sirve mas alla de grover, en el modelo oracular, asi la menos fue presentado en el marco teorico y no lo llamaste croerio de Gawron, es mas lo que usamos nosotros es una variante de el de el porque no consderabale mismo costo clasco/cuantico

- [x] **6.4** · pág. 68 · Figura 6.1, leyenda ($\delta_{\text{adv}}$)
  > te quedo el delta de ventaja

## Capítulo 7 · Conclusiones

- [x] **7.1** · pág. 71 · «en el Grover ideal, las dos flechas son la misma cosa. [...] el Teorema 4.2 dice que mientras se cumpla la flecha de mayorización también se cumple la de coherencia.»
  > este teoreman no vale so lo para Grover

- [x] **7.2** · pág. 72 · título de la Sección 7.1, Orden entre $\delta_{\text{maj}}$ y $\delta_{\text{adv}}$
  > este analisis es de Grover solo?7.1 a 7.3 son osbervaciones de GRover, acalralo en el titulo porque sino confunde

## Segunda revisión · 3 de diciembre

Comentarios de gbosyk y de gbell **[gbell]** sobre el PDF limpio del 2 de diciembre (commit 0d62f1d, 117 páginas). Las páginas son las impresas en ese PDF, que coinciden con las del build actual. La numeración sigue la de la primera revisión en cada capítulo. Los capítulos 3, 4 y 7 y el apéndice no tienen comentarios nuevos.

### Capítulo 1 · Introducción

- [x] **1.1** · pág. 3 · «y no queda claro cómo llegar a uno nuevo.»
  > podes citar este de shor que motiva el problema y la pregutna de la tesis https://dl.acm.org/doi/pdf/10.1145/602382.602408

- [x] **1.2** **[gbell]** · pág. 4 · «Entonces hay dos formas de mirar a un algoritmo mientras corre, la flecha de mayorización, que pide que la distribución se concentre paso a paso, y la flecha de coherencia, que pide que la coherencia baje paso a paso.»
  > Acá hablaría de "consumo" de coherencia, que es más fiel a la idea de la coherencia como recurso para el cómputo.

- [x] **1.3** · pág. 4 · «baje paso a paso.» (la flecha de coherencia, misma oración que 1.2)
  > diria mas que baje que se consuma (como cualquier recurso, energia, plata, tiempo etc) para lograr el obejtivo

- [x] **1.4** **[gbell]** · pág. 4 · «Ahí quedaron abiertas dos cosas, medir qué le pasa a la flecha de coherencia con ruido y ver qué parte de la equivalencia entre las dos flechas sobrevive cuando el estado deja de ser puro.»
  > Podrías agregar también que quedaba abierto un análisis más fino del mecanismo de ruptura. Me parece bueno mencionarlo acá porque la intro prepara al lector y lo dispone a prestar atención a lo que viene.

- [x] **1.5** · pág. 5 · «desarrolló zqw,»
  > referencia al repo... lo vas a hacer publico no?

- [x] **1.6** **[gbell]** · pág. 5 · «Para correr todo eso se desarrolló zqw,»
  > referencia? no sé si vas a hacer público el repo... aunque no lo hagas, podés poner una nota al pie de que está "available upon reasonable request" o algo así, no recuerdo bien cómo se expresa jaja

### Capítulo 2 · Marco Teórico

- [x] **2.59** **[gbell]** · pág. 12 · «Todo **estado** de un qubit se puede escribir como»
  > estado puro

- [x] **2.60** **[gbell]** · pág. 19 · «o **balanceada(vale** 1 en exactamente la mitad de las entradas»
  > falta un espacio

- [x] **2.61** **[gbell]** · pág. 19 · «Queremos determinar en **que** caso cae nuestra $f$.»
  > qué

- [x] **2.62** **[gbell]** · pág. 22 · $D = H^{\otimes n} (\mathbb{I} - 2|0\rangle\langle 0|) H^{\otimes n}$, resaltado $|0\rangle\langle 0|$
  > faltaría el exponente tensor n, no?

- [x] **2.63** **[gbell]** · pág. 27 · «Y si los ángulos no corresponden justo a ningún número,»
  > no corresponden a una fase representable con n bits

- [x] **2.64** **[gbell]** · pág. 30 · «En una computadora **clasica**, eso es cualquier cosa que corrompa la información»
  > tilde

### Capítulo 5 · Robustez de las Flechas en Grover con Ruido

- [ ] **5.11** · pág. 69 · Figura 5.12 (probabilidad de éxito contra la iteración, ruido por iteración, depolarizing, $n = 6$)
  > Aclara en todo los graficos de este estilo que lso delta usados estan entre delta_maj y delta_adv (o poner los valores de estos ultimos en cada caso asi no tniene que volver a mirar la tabla)

### Capítulo 6 · Robustez de las Flechas en QFT con Ruido

- [ ] **6.5** **[gbell]** · pág. 80 · «Lo que protege a la QFT es cómo cambia la distribución en cada paso.»
  > Después de esta frase agregaría: "Este argumento recupera, en presencia de ruido de defasaje, el mecanismo de mayorización natural (natural majorization) identificado por Orús, Latorre y Martín-Delgado [18] para la QFT ideal." Está bueno porque se vincula explícitamente este argumento con el mecanismo de natural majorization, que se basa justamente en la estructura de los pares de estados que combina cada Hadamard. No llegamos a discutirlo, pero vale la pena mencionarlo al pasar al menos y citar.
