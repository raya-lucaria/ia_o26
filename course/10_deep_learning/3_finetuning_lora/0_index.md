---
id: dl-clase-3-finetuning-lora
title: "Clase 3 · Fine-tuning con LoRA: imágenes y texto"
nav_title: "Clase 3 · Fine-tuning con LoRA"
summary: "La clase son dos notebooks de Colab, uno de imágenes (Stable Diffusion) y otro de texto (un LLM chico). En cada uno subes tu propio dataset en un zip, entrenas un LoRA, ves qué cambió por dentro, entiendes cada métrica y lo pruebas en test una sola vez."
status: ready
estimated_time: 120m
tags: [deep-learning, fine-tuning, lora, colab]
prerequisites: [dl-clase-2-entender-una-red]
---

> [!WARNING]
> **▶▶ ESTA CLASE SON DOS NOTEBOOKS: ABRE EL DE TU DATASET EN COLAB ◀◀**
>
> **¿Trajiste imágenes?** Abre el notebook 3:
>
> [![Abrir el notebook 3 en Colab](../_assets/dl-abrir-colab-3.svg)](https://colab.research.google.com/github/raya-lucaria/ia_o26/blob/main/course/10_deep_learning/_assets/03_finetuning_lora.ipynb)
>
> **¿Trajiste texto?** Abre el notebook 4:
>
> [![Abrir el notebook 4 en Colab](../_assets/dl-abrir-colab-4.svg)](https://colab.research.google.com/github/raya-lucaria/ia_o26/blob/main/course/10_deep_learning/_assets/04_finetuning_llm.ipynb)
>
> **[👉 Notebook 3 · `03_finetuning_lora.ipynb`](https://colab.research.google.com/github/raya-lucaria/ia_o26/blob/main/course/10_deep_learning/_assets/03_finetuning_lora.ipynb)** · **[👉 Notebook 4 · `04_finetuning_llm.ipynb`](https://colab.research.google.com/github/raya-lucaria/ia_o26/blob/main/course/10_deep_learning/_assets/04_finetuning_llm.ipynb)**

# Clase 3 · Fine-tuning con LoRA: imágenes y texto

> [!IMPORTANT]
> **Tarea para el lunes 30 de noviembre:** trae tu propio dataset de imágenes o de texto, en un zip con el formato de [[dl-tarea-dataset|la página de la tarea]], para hacer fine-tuning en clase.

**Esta página no tiene notas: la clase son los notebooks.** En
[[dl-clase-2-entender-una-red|la clase 2]] entrenaste una red desde cero.
Aquí partes de un modelo que ya sabe mucho y le enseñas algo tuyo moviendo
muy pocos números. Es la idea de LoRA.

| | Notebook 3 · imágenes | Notebook 4 · texto |
|---|---|---|
| Modelo | Stable Diffusion 1.5 | Qwen2.5-0.5B-Instruct, un LLM chico |
| Tu zip | `imagenes.zip`: `metadata.csv` + `images/` | `texto.zip`: `datos.jsonl` |
| Aprende | un estilo o un tipo de objeto | a responder de cierta forma |
| Sin zip | usa un demo de caras de anime | usa un demo de texto → SQL |

## Cómo correrlo

1. Abre el notebook que toca con el botón de arriba.
2. En Colab: **Entorno de ejecución → Cambiar tipo de entorno → T4 GPU → Guardar**.
3. **Arrastra tu zip** al panel de archivos 📁, a la izquierda de Colab. Si
   pesa mucho, súbelo a tu Drive; el notebook explica cómo leerlo de ahí.
4. **Entorno de ejecución → Ejecutar todas.** Si no subiste nada, corre con el demo.

> [!TIP]
> **¿Quieres probar con un zip ya armado?** Descarga uno de estos y arrástralo
> al panel 📁 tal cual, sin descomprimirlo ni cambiarle el nombre:
>
> - **[⬇ imagenes_ghibli.zip](../_assets/imagenes_ghibli.zip)** (8 MB), para el
>   notebook 3: 120 fotogramas de películas de Studio Ghibli, de la galería
>   que el estudio publicó para uso libre.
> - **[⬇ imagenes_mariposas.zip](../_assets/imagenes_mariposas.zip)** (8 MB),
>   para el notebook 3: 100 fotos de mariposas de museo, Smithsonian, CC0.
> - **[⬇ texto_anime.zip](../_assets/texto_anime.zip)** (25 KB), para el
>   notebook 4: la ficha de 600 animes de MyAnimeList (estudio, géneros,
>   episodios, estreno), MIT. Sus prompts de prueba piden la ficha de
>   *Frieren*, *Dungeon Meshi* y otros tres que **no** están en los datos:
>   ¿aprende el formato?, ¿se inventa el estudio?
> - **[⬇ texto_sql.zip](../_assets/texto_sql.zip)** (28 KB), para el
>   notebook 4: 400 preguntas sobre tablas con su consulta SQL, CC BY 4.0.
>
> Los dos siguen el formato de [[dl-tarea-dataset|la tarea]]: ábrelos para ver
> cómo debe verse el tuyo.
>
> **O sin descargar nada:** en la primera celda de código del notebook pon
> `ZIP_DE_PRUEBA = True` y la sección 02 baja el zip de prueba sola. Viene
> puesto el de Ghibli (notebook 3) y el de anime (notebook 4); `CUAL_PRUEBA`
> cambia a `"mariposas"` o `"sql"`.

`MODO = "corto"`, en la primera celda de código, deja la corrida en unos 25
minutos en una T4. `MODO = "largo"` entrena más pasos y con más datos.

## Las mismas nueve secciones en los dos

Cada notebook recorre un pipeline de entrenamiento completo: datos →
benchmark del modelo base → entender el modelo → qué adaptamos → receta y
schedule → entrenar → métricas → test una vez → laboratorio. Las celdas
🎮 son para probar el modelo tú mismo; las 📝 son para anotar tus
predicciones y lo que viste.

- **1 · Instalar.** Paquetes, GPU y semillas.
- **2 · Tu zip.** Dónde subirlo, la revisión del formato y la partición en train, validation y test.
- **3 · Antes.** La historia y la arquitectura del modelo preentrenado, dibujada desde el modelo cargado; qué hace con tus `prompts.txt`, y su benchmark en validation antes de entrenar.
- **4 · LoRA por dentro.** $W=W_0+\frac{\alpha}{r}BA$: dónde se inyecta en la arquitectura, qué queda congelado, cuántos parámetros entrenas y cuánto pesa el adaptador.
- **5 · Entrenar.** La receta (optimizer, learning rate, schedule) y la gráfica del learning rate antes de empezar; un solo LoRA, con sus curvas de train y validation.
- **6 · Ver LoRA.** El rango de $\Delta W$, las capas que más cambiaron y la perilla $\lambda$, con un slider, que va del modelo base al tuyo.
- **7 · Las métricas.** Qué mide cada una, qué valor es bueno y su trampa, con barras de antes y después.
- **8 · Testeo.** Base contra LoRA en test, una sola vez: test es un punto ★ junto a las curvas, no una curva. Olvido, y descargar tu adaptador.
- **9 · Laboratorio.** Juega con tu LoRA. Imágenes: cada generación junto a la imagen de train más parecida. Texto: la probabilidad de cada token y los candidatos al siguiente.

> [!CAUTION]
> Todas las decisiones se toman con **validation**. Test se mira **una sola vez, al final**, con el modelo ya elegido.
