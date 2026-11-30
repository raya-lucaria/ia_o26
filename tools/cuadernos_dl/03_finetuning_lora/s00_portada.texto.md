### celda: s00-portada

# Notebook 3 · Fine-tuning de imágenes con LoRA: tu dataset

Vas a adaptar **Stable Diffusion 1.5** a tus imágenes con **LoRA**. Compararás el modelo base con el adaptado, verás qué cambió en sus capas y descargarás tu adaptador.

1. En Colab, abre «Entorno de ejecución → Cambiar tipo de entorno», elige **T4 GPU** y guarda.
2. Arrastra tu `imagenes.zip` al panel **📁 Archivos** de la izquierda y espera a que termine la carga.
3. Selecciona «Entorno de ejecución → **Ejecutar todo**». Puedes seguir el mismo recorrido sin subir un zip, con el demo de caras de anime.

Elige `MODO = "corto"` para clase. En una T4, reserva unos 20–25 minutos para la ejecución completa, incluidas las descargas. El tiempo es orientativo. El modo `"largo"` permite usar más datos y dedica más pasos al entrenamiento y más muestras a la evaluación.

El notebook sigue un pipeline de fine-tuning de punta a punta, sin prisa por entrenar:

**datos → benchmark del base → entender el modelo → qué adaptamos → receta y schedule → entrenar → métricas en validation → test una vez → laboratorio.**

Las celdas **🎮 Pruébalo** te dejan escribir tu prompt y generar con un botón. Corren una vez solas con valores por defecto y no cambian ninguna métrica. Las celdas **📝 Anota** son tuyas: doble clic y escribe tu predicción y lo que observes.

| Sección | Qué haces |
|---|---|
| 01 · Configuración | Eliges el modo y compruebas la GPU. |
| 02 · Tu zip | Revisas y preparas los datos. |
| 03 · Antes | Conoces el modelo base: su historia, su arquitectura y cómo va de ruido a imagen. Mides su **tarjeta de benchmark** en validation. 🎮 Pruebas tu prompt y 📝 anotas tu predicción. |
| 04 · LoRA por dentro | Descompones la actualización, cuentas sus parámetros y ves en el diagrama qué se congela y dónde entra LoRA. |
| 05 · Entrenamiento | Revisas la receta y el schedule del learning rate, ajustas el adaptador y lees las curvas de train y validation. 📝 ¿Sobreajustó? |
| 06 · Inspección | Ves el rango de la actualización, las capas y el efecto de cambiar su escala. 🎮 Mueves λ tú mismo. |
| 07 · Métricas | Comparas base y LoRA en **validation**, en tabla y en barras antes → después. |
| 08 · Testeo | Evalúas en **test una sola vez**, al final: un punto junto a las curvas. 📝 ¿Se cumplió tu predicción? Guardas el adaptador. |
| 09 · Laboratorio | 🎮 Juegas con tu LoRA: prompt, λ, semilla, vecino en train y tira de λ. |
