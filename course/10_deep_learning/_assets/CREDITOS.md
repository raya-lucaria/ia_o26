# Créditos de las imágenes — Aprendizaje profundo

Los diagramas SVG de esta unidad los produce `tools/gen_deep_learning.py`. No
se editan a mano: se cambia la función del generador y se vuelve a correr
(`tools/test_gen_deep_learning.py` los regenera antes de revisarlos). Toda
cifra de una figura sale de `tools/redes.py`: las curvas de `dl-curvas-rmse.svg`
son `redes.entrenar_ejemplo()` sin μ y con μ, y una prueba coteja cada punto.

Los notebooks (`.ipynb`) de este directorio no llevan fila: no son imágenes.

Los cuatro zips de prueba de la clase 3 tampoco llevan fila en la tabla, pero
sí traen su origen y su licencia en el `LEEME.md` de adentro:

- `imagenes_ghibli.zip`: 120 fotogramas al azar (semilla 0) de
  [`Nechintosh/ghibli`](https://huggingface.co/datasets/Nechintosh/ghibli),
  que reúne la galería que Studio Ghibli publicó en
  [ghibli.jp](https://www.ghibli.jp/info/013344/) para usarse libremente
  «dentro del sentido común». Captions de BLIP2 limpiados, 512 px de lado
  corto, JPEG recomprimido. Uso en clase, sin fines comerciales.
- `imagenes_mariposas.zip`: 100 fotos al azar (semilla 0) de
  [`huggan/smithsonian_butterflies_subset`](https://huggingface.co/datasets/huggan/smithsonian_butterflies_subset),
  Smithsonian Open Access, CC0, ampliadas a 512 px de lado corto.
- `texto_anime.zip`: las 600 series de TV más populares de
  [`lyfesan/myanimelist-top-anime-dataset`](https://huggingface.co/datasets/lyfesan/myanimelist-top-anime-dataset),
  MIT, barajadas con semilla 0. Solo datos de ficha (título, estudio,
  géneros, fuente, episodios, estreno), sin sinopsis ni texto de las obras.
- `texto_sql.zip`: 400 ejemplos al azar (semilla 0) de
  [`b-mc2/sql-create-context`](https://huggingface.co/datasets/b-mc2/sql-create-context),
  CC BY 4.0.

| Archivo | Qué muestra | Origen | Licencia |
|---|---|---|---|
| `dl-red-2-3-2-1.svg` | La red 2–3–2–1 del hilo: capas 0 a 3 con su ancho d_l, cada neurona rotulada aᵢ⁽ˡ⁾, todas las flechas de peso, w₁₁⁽¹⁾ y w₃₂⁽¹⁾ rotulados y el tamaño de cada W⁽ˡ⁾ | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
| `dl-peso-wij.svg` | Un peso de cerca: de aⱼ⁽ˡ⁻¹⁾ (origen j, capa l − 1) a zᵢ⁽ˡ⁾ (destino i, capa l), la suma de zᵢ⁽ˡ⁾ y cómo se leen los tres índices de wᵢⱼ⁽ˡ⁾ | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
| `dl-matriz-w.svg` | W⁽¹⁾ en forma general, 3×2, con filas «destino i» y columnas «origen j» rotuladas; la fila 3, la columna 2 y su cruce w₃₂⁽¹⁾ como flechas de la red | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
| `dl-composicion.svg` | La red como cadena de funciones x → f⁽¹⁾ → a⁽¹⁾ → f⁽²⁾ → a⁽²⁾ → f⁽³⁾ → ŷ → ℓ, con W⁽ˡ⁾ y b⁽ˡ⁾ entrando a cada capa | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
| `dl-retropropagacion.svg` | La misma cadena con el pase hacia atrás debajo: δ⁽³⁾ → δ⁽²⁾ → δ⁽¹⁾ con W⁽ˡ⁺¹⁾ᵀ y ⊙ g⁽ˡ⁾′, y los gradientes de W⁽ˡ⁾ y b⁽ˡ⁾ | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
| `dl-ciclo.svg` | El ciclo de entrenamiento en cinco pasos: adelante, pérdida, atrás, gradientes, actualizar θ, con el lote al centro como entrada | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
| `dl-curvas-rmse.svg` | RMSE de entrenamiento y de validación contra época, sin μ y con μ, con el mínimo de validación marcado | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
| `dl-abrir-colab.svg` | El botón «▶ Abrir en Colab» de la clase 2: dos anillos naranjas entrelazados (dibujo propio, no el logo oficial), el triángulo de reproducir y «Notebook 2 · Entender una red entrenándola»; enlaza al notebook `02_entender_una_red.ipynb` | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
| `dl-abrir-colab-3.svg` | El botón «▶ Abrir en Colab» de la clase 3: el mismo dibujo que el de la clase 2 con «Notebook 3 · Fine-tuning de imágenes con LoRA»; enlaza al notebook `03_finetuning_lora.ipynb` | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
| `dl-abrir-colab-4.svg` | El botón «▶ Abrir en Colab» del notebook 4: el mismo dibujo que el de la clase 2 con «Notebook 4 · Fine-tuning de un LLM con LoRA»; enlaza al notebook `04_finetuning_llm.ipynb` | Generado con `tools/gen_deep_learning.py` | Propio, CC BY-SA 4.0 |
