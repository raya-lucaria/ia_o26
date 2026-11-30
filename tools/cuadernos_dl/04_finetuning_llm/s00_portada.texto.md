### celda: s00-portada

# Notebook 4 · Fine-tuning de un LLM con LoRA: tu dataset

Vas a adaptar **Qwen2.5-Instruct** a tu tarea de texto con **LoRA**, siguiendo un pipeline de entrenamiento completo, como en un proyecto real:

> datos → entender el modelo → benchmark del base → qué adaptamos → receta y schedule → entrenar → métricas en validation → test una vez → laboratorio

Antes de entrenar, mides al modelo y lo entiendes; después comparas, verás qué cambió en el modelo y descargarás tu adaptador. Las celdas **📝 Anota** son tuyas: escribe ahí tus predicciones y conclusiones.

1. En Colab, abre «Entorno de ejecución → Cambiar tipo de entorno», elige **T4 GPU** y guarda.
2. Arrastra tu `texto.zip` al panel **📁 Archivos** de la izquierda y espera a que termine la carga. Si no tienes un zip, el cuaderno usa un demo de preguntas que se responden con SQL.
3. Selecciona «Entorno de ejecución → **Ejecutar todo**». Si vas a probar ajustes, ejecuta hasta la sección 07 y reserva la 08 para tu configuración final.
4. Busca las celdas **🎮 Pruébalo** (secciones 03 y 06) y el **laboratorio** de la sección 09: escribe tu prompt, mueve los controles y da clic en el botón para consultar el modelo.

Usa `MODO = "corto"` en clase. El modo `"largo"` usa un modelo más grande, ajusta también el MLP y dedica más pasos al entrenamiento. La duración depende del entorno, las descargas y los datos.

| Sección | Qué haces |
|---|---|
| 01 · Configuración | Eliges el modo y compruebas la GPU. |
| 02 · Tu zip | Revisas los datos y los repartes en tres splits. |
| 03 · Antes | Conoces a Qwen (historia, arquitectura, parámetros), lo mides en validation (benchmark del base) y le preguntas lo que quieras (🎮). |
| 04 · LoRA por dentro | Ves dónde se inyecta LoRA, qué queda congelado y cuántos parámetros entrenas. |
| 05 · Entrenamiento | Revisas la receta y el schedule del learning rate, entrenas con loss solo en el completion y lees las curvas de train y validation. |
| 06 · Inspección | Mides el cambio por capa, mueves la perilla λ (🎮) y pruebas el merge. |
| 07 · Métricas | Comparas en **validation** el antes (benchmark) y el después (LoRA), en tabla y en barras. |
| 08 · Testeo | Evalúas en **test una sola vez**, lo ves junto a train y validation y descargas el adaptador. |
| 09 · Laboratorio | Juegas con tu LoRA: λ, temperatura, probabilidad de cada token y candidatos al siguiente (🎮). No toca test. |
