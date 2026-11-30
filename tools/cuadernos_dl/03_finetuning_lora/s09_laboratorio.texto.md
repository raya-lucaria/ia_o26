### celda: s09-intro

## 09 · Laboratorio: juega con tu LoRA

Tu adaptador ya está entrenado, medido en validation y evaluado en test. Esta sección es para **jugar**: cambia el prompt, la escala $\lambda$, la semilla y los parámetros de generación, y mira qué pasa.

> **El laboratorio no cambia tus métricas ni toca test.** Lo que generes aquí no entra en ninguna tabla. Si algo de lo que pruebes te hace querer cambiar el entrenamiento, vuelve a la sección 05 y decide con validation: test ya se usó.

| Control | Qué hace |
|---|---|
| `prompt` | Lo que pides. Prueba prompts de tu dataset y prompts ajenos. |
| $\lambda$ | Cuánta corrección del adaptador se aplica: $W=W_0+\lambda\,\Delta W$. |
| `semilla` | El ruido inicial. Base y LoRA usan la misma. |
| `pasos` | Pasos de denoising. Más pasos dan más detalle y tardan más. |
| `guía` | *Guidance scale*: cuánto se obliga a la imagen a seguir el prompt. Con valores muy altos aparecen colores saturados y artefactos. |

**¿Copió o generalizó?** Junto a cada imagen generada aparece la imagen de **train** más parecida según CLIP, con su coseno.

- Si la generada y su vecina se ven casi iguales y el coseno queda muy por encima de la referencia impresa debajo, el adaptador pudo **memorizar** esa imagen.
- Si comparten estilo pero no la composición, y el coseno está cerca de la referencia, el ejemplo es **compatible con generalización**. Antes de atribuírselo al adaptador, compara con la imagen del base a la misma semilla, a su izquierda: con $\lambda=0$ también aparece un vecino y un coseno.
- La referencia es el coseno promedio entre una imagen real de validation y su vecina en train: lo normal para una imagen nueva de tu dataset.

Ejecuta la primera celda con las variables `MI_…`, o usa el panel de abajo y presiona **Generar**.

### celda: s09-tira-explica

### Tira de λ

Un solo clic genera el mismo prompt con la misma semilla para $\lambda=0, 0.25, \dots, 1.5$, en una fila. Son siete imágenes, así que «Ejecutar todo» no la genera: presiona **Generar la tira** en el panel, o pon `CORRER_TIRA = True` y ejecuta la celda. Lee la tira de izquierda a derecha.

- En $\lambda=0$ ves el modelo base.
- En $\lambda=1$, la corrección que entrenaste.
- Después de 1, la corrección amplificada.

Busca en qué punto aparece tu estilo, si el cambio es gradual o de golpe, y en qué punto la imagen se rompe.

### celda: s09-cierre

**Ideas para jugar.**

- Un prompt de tu `prompts.txt` con $\lambda=0$ y con $\lambda=1$. ¿Qué rasgos de tu dataset aparecen?
- Un prompt ajeno, como «a photo of a dog», con $\lambda$ alto. ¿Se conserva el perro? Es la pregunta de la métrica de olvido, ahora con tus ojos.
- La misma semilla con guía 3 y con guía 10.
- Busca una generación cuyo vecino en train tenga un coseno alto. ¿Se parecen de verdad, o solo comparten colores?
