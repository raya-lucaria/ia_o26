### celda: s03-intro

## 03 · Antes: conoce el modelo base y mídelo

Un pipeline real no empieza entrenando. Primero conoces el modelo que vas a adaptar y mides qué tan bien resuelve tu tarea **tal como viene**. Sin esa medición, después no sabrías qué aportó LoRA.

1. **Quién es.** Cargas Qwen, lees su historia y dibujas su arquitectura con las cifras de su configuración.
2. **Qué sabe ya.** Ves cómo la plantilla de chat envuelve tu texto y qué tokens espera a continuación.
3. **Cuánto rinde.** Lees sus respuestas a `prompts.txt` y corres el **benchmark del base en validation**, con las mismas métricas que la sección 07 usará con LoRA.

La primera celda carga el tokenizer y el modelo, imprime cuántos parámetros tiene y congela sus pesos.

### celda: s03-historia

### El modelo preentrenado: Qwen2.5

- **Quién y cuándo.** El equipo Qwen de Alibaba Cloud publicó la familia Qwen2.5 en septiembre de 2024, con modelos de 0.5B a 72B parámetros. Los dos que usa este notebook, 0.5B y 1.5B, tienen licencia Apache-2.0.
- **Con qué datos.** El preentrenamiento usó hasta 18 billones (*trillion*) de tokens de texto web, código, matemáticas y varios idiomas. Ahí aprendió a predecir el siguiente token.
- **Cómo se volvió *Instruct*.** Después vino un ajuste supervisado con más de un millón de ejemplos de instrucciones y varias etapas de aprendizaje por refuerzo con preferencias humanas. Por eso ya contesta preguntas en formato de chat.
- **Qué agregas tú.** Un adaptador LoRA que ajusta su forma de responder a tus ejemplos, sin tocar esos pesos.

**Cómo leer el diagrama.** La fila de arriba es el camino completo, del texto a la probabilidad del siguiente token. El recuadro punteado abre **un** bloque decoder: todos los bloques tienen esa forma, cada uno con sus propios pesos. Cada lineal muestra su forma real, entrada → salida, leída del modelo cargado.

- **Atención.** `q_proj`, `k_proj` y `v_proj` construyen *queries*, *keys* y *values*. Qwen usa menos cabezas para k y v que para q (*grouped-query attention*), por eso sus salidas son más angostas. `o_proj` junta las cabezas.
- **MLP.** `gate_proj` y `up_proj` ensanchan cada token; `down_proj` lo regresa al ancho del modelo.
- **Residual (verde).** Cada parte suma su resultado a la entrada, en lugar de reemplazarla.

La caja del tokenizer cuenta los tokens que el tokenizer sabe escribir. La matriz de embeddings puede tener algunas filas de más, de relleno, que ningún texto usa: por eso sus cifras no coinciden.

En modo `RAPIDO` el modelo es diminuto y las cifras también: el dibujo es el mismo.

### celda: s03-parametros-explica

**Cómo leer la gráfica.** Cada barra suma un tipo de capa a través de todos los bloques. El porcentaje es su parte del total. En los Qwen pequeños, los **embeddings** pesan mucho: una fila por cada token del vocabulario. Si el modelo comparte esa matriz con la LM head (`tie_word_embeddings`), la LM head no suma parámetros propios y no aparece. En la sección 04 verás cuántos de estos parámetros entrena LoRA.

### celda: s03-plantilla-explica

`formatear(prompt)` usa `apply_chat_template` para convertir tu entrada en una conversación. La celda muestra el primer prompt ya formateado, con las marcas especiales resaltadas en naranja. Busca el mensaje de usuario y la marca que abre el turno del asistente. En entrenamiento, el completion ocupa ese turno. Al generar, el modelo lo escribe token a token a partir del mismo prefijo.

### celda: s03-generar-explica

- **Greedy decoding.** En cada paso, `generar` elige el token más probable. La comparación entre base y LoRA usa la misma entrada y prescinde del azar del *sampling*.
- **Padding.** Al generar por batches, el relleno va a la izquierda y queda enmascarado. La celda decodifica solo los tokens nuevos y omite los tokens especiales.
- **Límite.** `P["max_new"]` acota los tokens nuevos por respuesta. La celda de carga lo fija con el completion más largo de train y validation, más 8 tokens, sin pasar de `P["max_len"]`. Si una frase queda a medias, revisa ese límite.
- **Base y LoRA.** Una vez instalado el adaptador, `lora=False` lo desactiva temporalmente. Puedes comparar las dos versiones con el mismo modelo cargado.
- **Muestreo, si lo pides.** Por omisión todo es greedy. Las celdas 🎮 pueden pasar `do_sample=True` y una `temperature` para sortear el siguiente token; entonces la semilla decide el sorteo.

`lado_a_lado` muestra el prompt y una tarjeta por modelo, una junto a otra: **gris** el base y **morado** el LoRA, los mismos colores de las barras de las secciones 07 y 08. `panel` arma los controles de las celdas 🎮 con un botón: nada se genera al mover un control, solo al dar clic.

### celda: s03-apriori-explica

### Lo que el modelo ya sabe: el siguiente token

Un LLM es, en el fondo, una máquina de repartir probabilidad sobre el siguiente token. Las barras muestran los cinco candidatos más probables del modelo base.

- **Arriba**, el primer token de la respuesta a tu primer prompt de `prompts.txt`. ¿Empieza ya como tus completions?
- **Abajo**, un caso de conocimiento general: después de «La capital de Francia es», el preentrenamiento debería poner muy arriba el **inicio** de « París». Una palabra puede ocupar varios tokens y la barra solo muestra el siguiente: la línea de abajo dice en qué tokens se parte « París», así sabes cuál buscar.

En los rótulos, `␣` marca un espacio y `↵` un salto de línea: el espacio suele ir pegado **al inicio** del token. En la sección 09 harás la misma pregunta con tu LoRA.

### celda: s03-lee

**Cómo leer las tablas.** La primera reúne los prompts de `prompts.txt` y guarda las respuestas del base para la sección 08. La segunda compara `base` con `esperado` en tres ejemplos de validation. Fíjate por separado en el contenido y en el formato. Una consulta SQL puede resolver bien la pregunta y venir envuelta en una explicación que la referencia no trae.

### celda: s03-benchmark-explica

### El benchmark del base, antes de entrenar

Ahora mides al base en **validation** con las cuatro métricas que la sección 07 usará después con LoRA: **loss** y **perplexity** (↓ mejor) sobre la respuesta esperada, y **exact match** y **token F1** (↑ mejor) sobre la respuesta generada. Allá se explican a fondo; por ahora basta con la flecha.

- `tokenizar` prepara cada ejemplo para medir la loss solo en el completion. La sección 05 lo muestra token por token.
- `evaluar` corre el modelo en las primeras `P["n_eval"]` filas de validation y calcula las cuatro métricas.
- La tarjeta queda en `BENCH_BASE`. En las secciones 07 y 08 aparece como **antes**, junto al **después** del LoRA.

**Test no se toca aquí.** Solo se tokeniza; sus métricas esperan a la sección 08.

### celda: s03-anota

### 📝 Anota: ¿qué crees que va a cambiar?

*Doble clic en esta celda para escribir. Llena las viñetas pensando en tu dataset; en la sección 08 vuelves a ellas.*

- **Lo que el base ya hace bien:** …
- **Lo que espero que cambie con LoRA (formato, contenido, largo):** …
- **Una métrica que creo que va a mejorar, y por cuánto:** …

### celda: s03-pruebalo-explica

### 🎮 Pruébalo: pregúntale al modelo base

Antes de entrenar nada, juega con el modelo tal como viene.

- **Sin controles.** Cambia `MI_PROMPT` y ejecuta la celda. Empieza con el primer prompt de tu `prompts.txt`.
- **Con controles.** En la celda siguiente, escribe en el cuadro, mueve `max_new` (el tope de tokens nuevos) y da clic en **Generar**.

Prueba un prompt de tu tarea y otro que no tenga nada que ver. Anota qué hace bien el base y qué no: en la sección 06 harás la misma pregunta con tu LoRA.
