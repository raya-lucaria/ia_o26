### celda: s03-intro

## 03 · Antes: el modelo base

Primero genera con Stable Diffusion tal como viene. Estas imágenes serán tu referencia para juzgar el efecto del adaptador.

| Pieza | Qué hace |
|---|---|
| VAE | Codifica una imagen en un latent $x_0$ y convierte un latent generado en píxeles. |
| Text encoder (CLIP) | Convierte el prompt en los embeddings $c$ que condicionan al UNet. |
| UNet | Estima el ruido a partir del latent ruidoso $x_t$, el paso $t$ y los embeddings $c$. |

La celda carga el pipeline e imprime cuántos parámetros tiene cada pieza. Los pesos base quedan congelados y el adaptador se añadirá al **UNet**. El pipeline se carga con el *safety checker* desactivado.

### celda: s03-historia

### El modelo que vas a adaptar

Un pipeline real empieza por conocer el modelo preentrenado: quién lo hizo, con qué datos y cómo está armado. Solo así se puede juzgar qué cambia al ajustarlo.

| Pregunta | Respuesta |
|---|---|
| ¿Qué es? | Un *latent diffusion model*: genera en un espacio comprimido (el latent) y al final lo convierte en píxeles. La idea es de Rombach y coautores (grupo CompVis, LMU Múnich), publicada en CVPR 2022. |
| ¿Quién lo entrenó? | Su ficha acredita a Robin Rombach (LMU Múnich) y Patrick Esser (Runway). Stability AI donó el cómputo: 32 × 8 GPUs A100. Runway publicó la versión 1.5 en octubre de 2022. Ese repositorio se retiró después; aquí usamos su copia `stable-diffusion-v1-5/stable-diffusion-v1-5`. |
| ¿Con qué datos? | Pares imagen-texto de LAION-5B, recolectados de la web. La 1.5 parte de la 1.2 y se afinó 595 mil pasos a 512×512 sobre «laion-aesthetics v2 5+», un subconjunto filtrado por calidad estética. |
| ¿Cómo entiende el texto? | Con el text encoder de CLIP ViT-L/14 de OpenAI, que **no** se entrenó junto con el resto. |
| ¿Tamaño? | Lo imprimió la celda de arriba, pieza por pieza. |
| ¿Licencia? | CreativeML OpenRAIL-M: permite usarlo y adaptarlo, con restricciones de uso. |

Durante el entrenamiento se quitó el texto en el 10 % de los ejemplos. Por eso el modelo sabe generar con prompt y sin él, y la generación puede **exagerar** la diferencia entre ambas: eso es la *guidance scale* que usarás en el laboratorio.

**Cómo leer el diagrama.** El dato fluye de izquierda a derecha. El prompt se vuelve tokens y CLIP los convierte en embeddings $c$. El UNet parte de ruido puro $x_T$ y lo limpia paso a paso: la flecha curva indica que se ejecuta una vez por paso de inferencia, y en cada paso mira al texto mediante cross-attention. Al final, el VAE decoder agranda el latent limpio $x_0$ a una imagen. Todas las cifras salen de la configuración del modelo cargado.

### celda: s03-parametros-explica

**Cómo leer la gráfica.** Una barra por bloque, en el orden en que pasa el dato: texto, UNet (bajada, centro, subida) y VAE. Casi todo el modelo es el UNet, y dentro de él los bloques de bajada y subida. El UNet es también lo que se ejecuta en cada paso de inferencia, por eso domina el tiempo de generación. En la sección 04 verás qué pequeña es la parte que vas a entrenar.

### celda: s03-generar-explica

`combinar(prompts, semillas)` empareja cada prompt con cada semilla. `generar` produce una imagen por pareja. Usa `lora=False` para el modelo base y, después del entrenamiento, `lora=True` para activar el adaptador. El argumento `escala` controla su intensidad.

Al comparar dos salidas con el mismo prompt y la misma semilla, ambas parten del mismo ruido inicial.

### celda: s03-apriori-explica

**Lo que el modelo ya sabe: de ruido a imagen.** Antes de cambiar nada, mira cómo trabaja. La celda genera tu primer prompt y decodifica el latent $x_t$ en algunos pasos intermedios.

**Cómo leer la tira.** De izquierda a derecha avanza el denoising. Los primeros cuadros son casi ruido; primero aparecen la composición y los colores, y los detalles finos llegan al final. Todo eso lo aprendió el modelo en su preentrenamiento: LoRA solo le dará un empujón.

### celda: s03-prompts-explica

**Cómo leer la malla.** Cada fila corresponde a un prompt de `prompts.txt` y cada columna a una semilla. Mira qué elementos del prompt aparecen y cómo se ven el color, la textura y el encuadre. En la sección 08 volverás a ver estas imágenes junto a las de LoRA.

### celda: s03-validation-explica

**Cómo leer la malla.** Arriba tienes ejemplos reales de validation. Debajo de cada uno ves lo que genera el modelo base con su caption. Si el caption es amplio, muchas imágenes distintas pueden corresponderle. Compara rasgos de tema y estilo entre las filas.

### celda: s03-bench-explica

### Tarjeta de benchmark del modelo base

En un pipeline real, **se mide el modelo antes de entrenar**. Sin esa línea base no hay forma de saber si el ajuste mejoró algo. La tarjeta usa las **mismas métricas** que la sección 07 aplicará al adaptador, sobre **validation**:

| Métrica | En una línea |
|---|---|
| CLIP score | ¿La imagen generada corresponde a su caption? |
| Parecido al estilo | ¿Qué tan cerca queda la generación del centro de tus imágenes reales? |
| Vecino en train | ¿Qué tan cerca queda de alguna imagen concreta de train? |
| Olvido | ¿Respeta prompts ajenos a tu dataset? |
| Loss de difusión | ¿Qué tan bien predice el ruido? Se mide en la sección 05, cuando se fijan los pares de ruido, y se guarda en `LOSS_BASE_VAL`. |

En la sección 07 se explica cada una a fondo. Aquí importa que quedan guardadas en `BENCH_BASE`: las secciones 07 y 08 las mostrarán como **antes → después**, y la sección 07 reutiliza estas mismas imágenes del base en lugar de generarlas otra vez. Test no se toca. Al terminar, CLIP sale de la GPU para dejarle memoria al entrenamiento.

La primera celda carga CLIP y define las herramientas de medir. La segunda define las métricas. La tercera mide al base y arma la tarjeta.

### celda: s03-bench-leer

**Cómo leer la tarjeta.** La tabla es el punto de partida en validation. Las columnas «referencia» dicen qué valor tendrían imágenes reales. Debajo, cada prompt de `prompts.txt`, numerado, con su CLIP score **promedio sobre todas las semillas** y la imagen del base con la primera semilla: un score bajo indica que el base no entiende bien ese prompt, y ahí puede ayudar el adaptador.

### celda: s03-pruebalo-explica

### 🎮 Pruébalo: el modelo base con tu prompt

Antes de entrenar, explora qué sabe hacer Stable Diffusion por sí solo.

- Cambia `MI_PROMPT` y `MI_SEMILLA` en la primera celda y vuelve a ejecutarla. Verás dos imágenes, con dos semillas seguidas.
- La celda de abajo muestra un panel con los mismos controles. Escribe el prompt, mueve la semilla y presiona **Generar**. Cada clic tarda unos segundos en la T4.
- Prueba un prompt cercano a tu dataset y uno que no tenga nada que ver. Guárdalos: en las secciones 06 y 09 podrás ver qué hace el adaptador con ellos.

Estas generaciones son para explorar. No entran en ninguna métrica.

### celda: s03-anota

### 📝 Anota: ¿qué crees que va a cambiar?

*Doble clic en esta celda para escribir. Reemplaza cada «…» con lo que veas en tu dataset.*

- Lo que el base ya hace bien con mis prompts: …
- Lo que espero que cambie con LoRA, y en qué imágenes lo voy a buscar: …
- Una métrica de la tarjeta que espero que suba o baje, y por qué: …
