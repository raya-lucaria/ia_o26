### celda: s09-intro

## 09 · Laboratorio: juega con tu LoRA

> **Esta sección es para jugar.** El test ya se midió una vez en la sección 08. Nada de lo que hagas aquí cambia esas métricas, entrena el adaptador o vuelve a tocar test: los prompts para elegir vienen de `prompts.txt` y de validation.

Cada herramienta trae una celda que corre sola con un ejemplo y, debajo, los controles con un botón. Ejecuta la celda de controles, cambia lo que quieras y da clic: nada se genera hasta el clic.

**El panel.** Base (gris) contra LoRA escalado por $\lambda$ (morado), con el mismo prompt y la misma semilla.

| Control | Qué hace |
|---|---|
| `elegir` | Copia al cuadro un prompt de `prompts.txt` o de validation. Luego puedes editarlo. |
| $\lambda$ | Cuánta corrección de LoRA aplicas: 0 es el base, 1 la entrenada. |
| `temperatura` | 0 es greedy, sin azar. Más alta, el sorteo se reparte entre más tokens y las respuestas varían más. |
| `top_p` | Solo sortea entre los tokens más probables que suman esa probabilidad. Con 0.9 se descarta la cola rara. |
| `semilla` | Fija el sorteo: la misma semilla repite la respuesta. |
| `max_new` | El tope de tokens nuevos. |

### celda: s09-colores-explica

### Cada token, coloreado por su probabilidad

Un modelo de lenguaje no escribe palabras: asigna una probabilidad a cada token posible y elige uno. Aquí ves esa probabilidad, token por token.

- **Rojo** es un token que el modelo casi no esperaba ($p\approx 0$); **verde**, uno del que estaba seguro ($p\approx 1$). Pasa el ratón por un token para leer su $p$ exacta.
- **Sin referencia**, cada modelo colorea **su propia** respuesta greedy. Busca dónde duda: suele ser donde empieza un dato concreto, como un nombre o una cifra.
- **Con referencia**, los dos modelos colorean **el mismo** texto, la respuesta esperada. Es *teacher forcing*, igual que en la loss. La referencia se prepara con la misma `tokenizar()` de la sección 05: lleva su marca de fin, `[fin]`, y se recorta a `max_len`. Por eso el número de cada tarjeta es **la loss de la sección 05 en ese ejemplo**. El LoRA debería mostrar más verde y un número menor en los tokens de formato que aprendió.
- **Sin referencia**, el número es el $-\log p$ medio de la respuesta que **cada modelo eligió**. No es una loss contra nada: con greedy, mide qué tan seguro estaba de sus propios tokens.
- Un prompt más largo que `max_len` no se colorea: la celda te pide acortarlo, para no llenar la memoria de la GPU.

### celda: s09-top5-explica

### Los cinco candidatos al siguiente token

Al generar, en cada paso el modelo reparte la probabilidad entre todos los tokens. Las barras muestran los cinco más probables para el **siguiente** token, base a la izquierda y LoRA a la derecha.

- `prefijo` es lo que la respuesta ya dice. Vacío, ves el **primer** token de la respuesta. La celda de ejemplo también lo prueba tras la primera palabra de la respuesta esperada.
- En los rótulos, `␣` marca un espacio, `↵` un salto de línea y `[fin]` la marca con que el modelo termina su turno.
- **Cómo leer la gráfica.** Con greedy, el modelo elige siempre la barra más larga. Si la del LoRA está mucho más concentrada que la del base, el adaptador fijó ese paso de la respuesta. Si las cinco están parejas, ahí la temperatura y la semilla deciden.

### celda: s09-cierre

**Ideas para jugar**

1. Busca el $\lambda$ más chico en el que aparece el formato de tu dataset.
2. Escribe en `prefijo` el principio de una respuesta **equivocada** y mira si el LoRA lo corrige o lo sigue.
3. Pregunta algo fuera de tu tarea y colorea la respuesta: ¿el LoRA está igual de seguro que el base?
4. Sube la temperatura a 1.2 y cambia solo la semilla. ¿Qué partes cambian y cuáles se quedan?

Recuerda que lo que descubras aquí es exploración. Si decides cambiar el entrenamiento, vuelve a la sección 05, compara en validation y reserva un test nuevo para medir el resultado final.
