# §7 · Métricas, explicadas y medidas en VALIDATION (base vs LoRA). Las
# funciones (clip_score, generadas, m_clip, m_estilo, m_memoria, m_olvido)
# vienen de la sección 03, donde midieron el benchmark del base; aquí se
# define m_loss, resumen y barras, que s08 reusa tal cual sobre test.

# %% [texto] s07-intro

# %% [codigo] s07-generadas
# CLIP y las funciones de métricas se definieron en la sección 03 (benchmark).
# El base ya se generó ahí con las mismas parejas (caption, semilla 1000, …):
# aquí solo se genera LoRA y se reutilizan las imágenes del base.
CLIP.to(DEVICE)                       # salió de la GPU durante el entrenamiento
solo_lora = generadas("validation", 1000, modelos=("LoRA",))
GEN_VAL = {"textos": GEN_BENCH["textos"], "base": GEN_BENCH["base"],
           "LoRA": solo_lora["LoRA"],
           "emb": {"base": GEN_BENCH["emb"]["base"],
                   "LoRA": solo_lora["emb"]["LoRA"]}}
print(f"{P['n_gen']} imágenes de validation con LoRA (las del base vienen de §03)")

# %% [texto] s07-loss-explica

# %% [codigo] s07-loss
def m_loss(conjunto):
    """Loss de difusión con (t, ε) fijos, sin y con el adaptador."""
    return {"base": perdida(conjunto, lora=False),
            "LoRA": perdida(conjunto, lora=True)}


VAL = {"loss de difusión": m_loss("validation")}
print(pd.Series(VAL["loss de difusión"]).round(4).to_string())

# %% [texto] s07-clipscore-explica

# %% [codigo] s07-clipscore
VAL["CLIP score"] = m_clip(GEN_VAL)            # m_clip: sección 03
print(pd.Series(VAL["CLIP score"]).round(2).to_string())

# %% [texto] s07-estilo-explica

# %% [codigo] s07-estilo
VAL["parecido al estilo"] = m_estilo("validation", GEN_VAL)   # sección 03
print(pd.Series(VAL["parecido al estilo"]).round(3).to_string())

# %% [texto] s07-memoria-explica

# %% [codigo] s07-memoria
VAL["vecino en train"] = m_memoria("validation", GEN_VAL)     # sección 03
print(pd.Series(VAL["vecino en train"]).round(3).to_string())

# %% [texto] s07-olvido-explica

# %% [codigo] s07-olvido
# PROMPTS_AJENOS y m_olvido viven en la sección 03. Si tu dataset ES de
# perros, ciudades o fruta, cambia PROMPTS_AJENOS allá y vuelve a correr.
olvido_lora, _ = m_olvido(P["semillas"], modelos=("LoRA",))
OLVIDO_VAL = OLVIDO_BENCH[["base"]].join(olvido_lora)     # el base, de §03
VAL["olvido"] = OLVIDO_VAL.mean().to_dict()
display(OLVIDO_VAL.assign(**{"LoRA − base": OLVIDO_VAL["LoRA"] -
                             OLVIDO_VAL["base"]}).round(2))

# %% [texto] s07-resumen-explica

# %% [codigo] s07-resumen
BUENO = {"loss de difusión": "más baja",
         "CLIP score": "alto; que LoRA no caiga mucho",
         "parecido al estilo": "LoRA más alto que base",
         "vecino en train": "cerca de la referencia",
         "olvido": "LoRA ≈ base"}


def resumen(medidas):
    """Una fila por métrica: base, LoRA, referencia y qué es bueno."""
    tabla = pd.DataFrame(medidas).T.reindex(columns=["base", "LoRA",
                                                     "referencia"])
    tabla["LoRA − base"] = tabla["LoRA"] - tabla["base"]
    tabla["qué es bueno"] = pd.Series(BUENO)
    return tabla


display(resumen(VAL).style.format(
    {c: "{:.4f}" for c in ("base", "LoRA", "referencia", "LoRA − base")},
    na_rep="—").set_caption("VALIDATION · base vs LoRA"))
k = min(4, len(IMGS["validation"]), P["n_gen"])
malla(IMGS["validation"][:k] + GEN_VAL["base"][:k] + GEN_VAL["LoRA"][:k],
      filas=3, titulo="validation · real / base / LoRA (mismo caption y semilla)",
      etiquetas=["real", "base", "LoRA"])

# %% [texto] s07-barras-explica

# %% [codigo] s07-barras
SENTIDO = {"loss de difusión": "↓ mejor", "CLIP score": "↑ mejor",
           "parecido al estilo": "↑ mejor", "vecino en train": "≈ referencia",
           "olvido": "≈ base"}
FORMATO = {"loss de difusión": "{:.4f}", "CLIP score": "{:.1f}"}


def barras(por_split, titulo):
    """Una gráfica por métrica (small multiples). En cada una, base y LoRA
    por split; la referencia, si la hay, como raya negra punteada."""
    splits = list(por_split)
    fig, ejes = plt.subplots(1, len(SENTIDO), figsize=(15, 3.6))
    ancho, leyenda = 0.38, {}
    for eje, m in zip(ejes, SENTIDO):
        valores = []
        for j, sp in enumerate(splits):
            d = por_split[sp][m]
            hay = [k for k in ("base", "LoRA") if k in d]   # uno o los dos
            for dx, k in zip((np.arange(len(hay)) - (len(hay) - 1) / 2) * ancho,
                             hay):
                b = eje.bar(j + dx, d[k], ancho, color=COLORES[k], label=k)
                eje.bar_label(b, fmt=FORMATO.get(m, "{:.3f}"), fontsize=7)
                valores.append(d[k])
            ref = d.get("referencia")
            if ref is not None and np.isfinite(ref):
                eje.hlines(ref, j - ancho, j + ancho, colors="black",
                           linestyles="--", lw=1.3, label="referencia")
                valores.append(ref)
        # Zoom (no empieza en 0), pero el rango mide al menos el 2 % del valor:
        # una diferencia diminuta se ve diminuta.
        bajo, alto = min(valores), max(valores)
        margen = 0.3 * max(alto - bajo, 0.02 * max(abs(bajo), abs(alto)), 1e-6)
        eje.set_ylim(bajo - margen, alto + 1.5 * margen)
        eje.ticklabel_format(axis="y", useOffset=False)
        # El olvido no usa ejemplos de test: solo prompts ajenos y otras semillas.
        eje.set_xticks(range(len(splits)), [
            "semillas\nnuevas" if m == "olvido" and sp == "test" else sp
            for sp in splits])
        eje.set_title(f"{m}\n{SENTIDO[m]}", fontsize=9)
        eje.tick_params(labelsize=8)
        manijas, nombres = eje.get_legend_handles_labels()
        leyenda.update(zip(nombres, manijas))     # sin repetir etiquetas
    fig.legend(leyenda.values(), leyenda.keys(), loc="upper right", ncol=3,
               fontsize=8)
    fig.suptitle(titulo, fontsize=11, x=0.02, ha="left")
    plt.tight_layout(rect=(0, 0, 1, 0.93))
    plt.show()


def solo(medidas, quien):
    """De cada métrica, solo el modelo `quien` y la referencia."""
    return {m: {k: v for k, v in d.items() if k in (quien, "referencia")}
            for m, d in medidas.items()}


# La tarjeta de §03 más la loss del base que midió §05.
ANTES_BENCH = {**BENCH_BASE, "loss de difusión": {"base": LOSS_BASE_VAL}}
barras({"ANTES\nbase · benchmark §03": solo(ANTES_BENCH, "base"),
        "DESPUÉS\nLoRA": solo(VAL, "LoRA")},
       "VALIDATION · antes → después, una gráfica por métrica")
