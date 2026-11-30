# §4 · LoRA por dentro: la fórmula, y la cuenta de parámetros en TU UNet.
# Define MODULOS (las lineales que recibirán LoRA), CAPAS (una fila por
# capa adaptada: d, k, dk, r(d+k)), N_UNET y N_LORA.

# %% [texto] s04-intro

# %% [codigo] s04-contar
# Las lineales de la atención, como en el notebook 3 y en casi todo LoRA de SD.
MODULOS = ("to_q", "to_k", "to_v", "to_out.0")


def es_objetivo(nombre):
    """La misma regla que peft: el nombre es el módulo o termina en .módulo."""
    return any(nombre == m or nombre.endswith("." + m) for m in MODULOS)


r = P["rango"]
filas = []
for nombre, m in UNET.named_modules():
    nombre = nombre.removesuffix(".base_layer")     # si ya hay adaptador
    if isinstance(m, torch.nn.Linear) and es_objetivo(nombre):
        d, k = m.out_features, m.in_features         # W0 es d × k
        filas.append({"capa": nombre, "d": d, "k": k,
                      "dk": d * k, "r(d+k)": r * (d + k)})
CAPAS = pd.DataFrame(filas).set_index("capa")
N_LORA = int(CAPAS["r(d+k)"].sum())
N_UNET = sum(p.numel() for n, p in UNET.named_parameters() if "lora_" not in n)
N_PIPE = N_UNET + sum(p.numel() for p in PIPE.vae.parameters()) + sum(
    p.numel() for p in PIPE.text_encoder.parameters())

print(f"{len(CAPAS)} capas lineales reciben LoRA. Sus formas (d × k):")
display(CAPAS.groupby(["d", "k"]).size().rename("capas").to_frame())
MB = 1e6
display(pd.DataFrame({
    "parámetros": [N_PIPE, N_UNET, int(CAPAS["dk"].sum()), N_LORA],
    "MB": [2 * N_PIPE / MB, 2 * N_UNET / MB, 2 * CAPAS["dk"].sum() / MB,
           4 * N_LORA / MB],
    "% del UNet": [100 * N_PIPE / N_UNET, 100.0,
                   100 * CAPAS["dk"].sum() / N_UNET, 100 * N_LORA / N_UNET]},
    index=["Stable Diffusion completo (fp16)", "UNet (fp16)",
           "las W0 que se adaptan (fp16)", f"LoRA r={r}: A y B (fp32)"]
).style.format({"parámetros": "{:,.0f}", "MB": "{:,.1f}",
                "% del UNet": "{:.2f} %"}))
print(f"Entrenas {N_LORA:,} números: {100 * N_LORA / N_UNET:.2f} % del UNet.")

# %% [texto] s04-diagrama-explica

# %% [codigo] s04-diagrama
# El diagrama de la sección 03, ahora marcando qué se congela y qué se entrena.
fig, ax = plt.subplots(figsize=(13, 4.6))
dibujar_arquitectura(ax, lora={"capas": len(CAPAS), "n": N_LORA})
ax.set_title("Qué fijamos y qué entrenamos")
plt.show()


def bloque(capa):
    """down_blocks.1.attentions.0…to_q → «down_blocks.1»; mid_block… → «mid_block»."""
    partes = capa.split(".")
    return ".".join(partes[:2]) if partes[0].endswith("_blocks") else partes[0]


# Por bloque del UNet: millones congelados (W0) y millones de LoRA (A y B).
POR_BLOQUE = PARTES[PARTES["pieza"] == "UNet"].set_index("bloque")[["M"]]
POR_BLOQUE["LoRA"] = (CAPAS["r(d+k)"].groupby(CAPAS.index.map(bloque)).sum()
                      .reindex(POR_BLOQUE.index).fillna(0) / 1e6)
fig, ax = plt.subplots(figsize=(8, 0.4 * len(POR_BLOQUE) + 1))
y = np.arange(len(POR_BLOQUE))[::-1]
ax.barh(y + 0.2, POR_BLOQUE["M"], 0.4, color=COLORES["base"],
        label="congelado (W0)")
ax.barh(y - 0.2, POR_BLOQUE["LoRA"].replace(0, np.nan), 0.4,
        color=COLORES["LoRA"], label="LoRA: se entrena (A y B)")
ax.set_xscale("log")
ax.set_yticks(y, POR_BLOQUE.index, fontsize=8)
ax.set(xlabel="millones de parámetros (escala log)",
       title="UNet por bloque: congelado contra entrenable")
ax.legend(fontsize=8, loc="lower right")
plt.tight_layout()
plt.show()
sin = [b for b in POR_BLOQUE.index if POR_BLOQUE.loc[b, "LoRA"] == 0]
print(f"Congelado: {N_PIPE:,} parámetros (todo el pipeline). Entrenable: "
      f"{N_LORA:,} ({100 * N_LORA / N_PIPE:.2f} %).")
print("Bloques sin LoRA (no tienen atención):", ", ".join(sin) or "ninguno")
