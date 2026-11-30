### celda: s05-intro

## 05 · Entrenar

El UNet aprende a estimar el ruido añadido a una imagen. El scheduler mezcla su latent limpio $x_0$ con ruido gaussiano $\varepsilon\sim\mathcal N(0,I)$ en un paso $t$ elegido al azar.

$$
x_t=\sqrt{\bar\alpha_t}\,x_0+\sqrt{1-\bar\alpha_t}\,\varepsilon.
$$

$\bar\alpha_t$ fija cuánto queda de la señal original. Conforme aumenta $t$, pesa menos la señal y más el ruido. El UNet recibe $x_t$, $t$ y el embedding $c$ del caption, y predice $\hat\varepsilon=\varepsilon_\theta(x_t,t,c)$. La loss es el error cuadrático medio (MSE) entre $\hat\varepsilon$ y el ruido aplicado, promediado sobre todos los elementos del batch.

La celda precalcula los latents y un embedding por caption distinto porque el VAE y el text encoder están congelados. Guarda los latents en CPU y avisa si algún caption se trunca.

### celda: s05-ruido-explica

Para comparar la loss en distintos momentos, la celda fija pares $(t,\varepsilon)$. Espacia los $t$ a lo largo del scheduler y genera el ruido con semilla fija. Cada medición vuelve a emparejar las imágenes del split con los mismos pares en el mismo orden. Cada imagen recibe el mismo número de pares, así que todas pesan igual en la loss. La primera cifra es la loss de validation del modelo base.

### celda: s05-entrenar-explica

1. Toma un batch de latents de **train** con sus captions y sortea el ruido y el paso $t$.
2. Forma $x_t$, predice el ruido y calcula la MSE.
3. Calcula los gradientes de $A$ y $B$ y actualiza esas matrices. Los pesos base siguen congelados.

| Técnica | Para qué se usa |
|---|---|
| AdamW | Actualiza los parámetros entrenables con el learning rate de `P["lr"]` y aplica *weight decay*. |
| Warmup y cosine schedule | Sube el learning rate al inicio y luego lo reduce siguiendo una curva coseno. |
| Gradient clipping | Limita la norma de los gradientes antes de actualizar. |
| Mixed precision en GPU | Usa `autocast` para el forward y `GradScaler` para proteger gradientes pequeños. $A$ y $B$ se mantienen en fp32. |
| Gradient checkpointing | Ahorra memoria al recalcular activaciones durante el backward. |

La celda imprime la configuración, estima el tiempo a partir de los primeros pasos y reporta cuántas actualizaciones completó. Si `GradScaler` detecta gradientes no finitos, omite la actualización. Si por eso no completa `P["pasos"]` actualizaciones, la celda se detiene antes de medir un adaptador a medias.

### celda: s05-curvas-explica

**Cómo leer la gráfica.** Eje horizontal: pasos de entrenamiento. Eje vertical: la loss, más baja es mejor.

- **Izquierda, train (azul).** Cada batch trae otras imágenes y otro ruido, por eso la línea tenue salta mucho. Sigue la media móvil, la línea gruesa, para ver la tendencia.
- **Izquierda y derecha, validation (naranja).** Se mide cada `P["val_cada"]` pasos con los mismos pares de ruido, así que dos puntos se pueden comparar. El punto gris del paso 0 es el modelo base, porque ahí $B=0$.
- **Derecha.** La misma curva de validation con su propia escala. A la izquierda, el ruido de train aplasta cambios chicos de validation; aquí se ven.
- Una pérdida de validation menor indica mejor predicción del ruido en ese split. La mejora puede ser pequeña si el modelo base ya predice bien. Si train baja y validation sube de forma sostenida, puede haber sobreajuste. Contrasta la tendencia con las mallas y las métricas de la sección 07.
- ¿Y test? Aquí no aparece a propósito. Lo verás en la sección 08 como **un solo punto** al final de estas curvas.

### celda: s05-receta-explica

**La receta y el schedule, antes de entrenar.** En un pipeline real, la receta se escribe y se revisa antes de gastar GPU. La tabla la lee de los objetos que creó la celda anterior: el optimizer, el scheduler y la configuración del adaptador. La columna «por qué» da la razón de cada elección.

**Cómo leer la gráfica.** El eje horizontal es el paso y el vertical el learning rate que usará cada actualización. En la franja gris, el *warmup*, el lr sube en línea recta desde casi 0. Después baja siguiendo medio coseno hasta casi 0 en el último paso. Los valores salen de la función del scheduler real, sin avanzarlo.

### celda: s05-anota

### 📝 Anota: ¿sobreajustó?

*Doble clic en esta celda para escribir. Llénala mirando las dos gráficas de arriba.*

- ¿Bajó la loss de validation respecto al paso 0? ¿Cuánto, en porcentaje? …
- ¿Hubo un tramo en que train siguió bajando y validation subió? ¿En qué pasos? …
- Con lo que ves, ¿cambiarías `P["pasos"]` o `P["lr"]`? ¿Por qué? …
