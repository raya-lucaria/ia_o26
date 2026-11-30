# §3 · Antes: el modelo base tal como viene. Su historia y su arquitectura
# (dibujada desde la configuración cargada), cómo va de ruido a imagen, tus
# prompts.txt, la TARJETA DE BENCHMARK del base en validation (las métricas
# de §07) y un «Pruébalo». Define PIPE, UNET, usar_lora, tiene_lora,
# combinar, generar, ANTES, dibujar_arquitectura, PARTES, CLIP y las
# funciones de métricas (m_clip, m_estilo, m_memoria, m_olvido), BENCH_BASE
# y panel(). No toca test.

# %% [texto] s03-intro

# %% [codigo] s03-pipeline
import gc

from diffusers import (AutoencoderKL, DPMSolverMultistepScheduler,
                       StableDiffusionPipeline, UNet2DConditionModel)
from transformers import CLIPTextModel, CLIPTokenizer


def pesos(clase, sub):
    """En la GPU baja la variante fp16 (la mitad de GB); si el repo no la
    tiene, baja los pesos normales y los convierte."""
    if CUDA:
        try:
            return clase.from_pretrained(MODELO, subfolder=sub,
                                         torch_dtype=DTYPE, variant="fp16")
        except (OSError, ValueError) as e:
            print(f"{sub}: sin variante fp16 ({type(e).__name__}); bajo la normal")
    return clase.from_pretrained(MODELO, subfolder=sub, torch_dtype=DTYPE)


def cargar_pipe():
    """StableDiffusionPipeline armado pieza por pieza (fp16 en la GPU)."""
    piezas = dict(
        vae=pesos(AutoencoderKL, "vae"),
        text_encoder=pesos(CLIPTextModel, "text_encoder"),
        tokenizer=CLIPTokenizer.from_pretrained(MODELO, subfolder="tokenizer"),
        unet=pesos(UNet2DConditionModel, "unet"),
        scheduler=DPMSolverMultistepScheduler.from_pretrained(
            MODELO, subfolder="scheduler"))
    pipe = StableDiffusionPipeline(**piezas, safety_checker=None,
                                   feature_extractor=None,
                                   requires_safety_checker=False).to(DEVICE)
    pipe.set_progress_bar_config(disable=True)
    pipe.vae.enable_slicing()          # decodifica de una en una: menos VRAM
    for pieza in (pipe.vae, pipe.text_encoder, pipe.unet):
        pieza.requires_grad_(False)    # nada del modelo base se entrena
    return pipe


PIPE = cargar_pipe()
UNET = PIPE.unet                       # el que recibirá el adaptador LoRA
for nombre in ("unet", "vae", "text_encoder"):
    n = sum(p.numel() for p in getattr(PIPE, nombre).parameters())
    print(f"{nombre:13s}{n / 1e6:8.1f} M parámetros")

# %% [texto] s03-historia

# %% [codigo] s03-arquitectura
from matplotlib.patches import FancyBboxPatch, Patch


def millones(m):
    """Parámetros de un módulo en millones (sin contar adaptadores LoRA)."""
    return sum(p.numel() for n, p in m.named_parameters()
               if "lora_" not in n) / 1e6


def caja(ax, x, y, texto, color, ancho=2.0, alto=1.5):
    ax.add_patch(FancyBboxPatch((x - ancho / 2, y - alto / 2), ancho, alto,
                                boxstyle="round,pad=0.05", fc=color,
                                ec="black", lw=1))
    ax.text(x, y, texto, ha="center", va="center", fontsize=8)


def flecha(ax, x0, y0, x1, y1, texto="", **kw):
    ax.annotate("", (x1, y1), (x0, y0),
                arrowprops=dict(arrowstyle="->", lw=1.3, **kw))
    ax.text((x0 + x1) / 2, (y0 + y1) / 2 + 0.1, texto, ha="center",
            va="bottom", fontsize=7)


# Todo sale de la configuración del modelo cargado: nada escrito a mano.
cu, ct, cv = UNET.config, PIPE.text_encoder.config, PIPE.vae.config
FACTOR_VAE = 2 ** (len(cv.block_out_channels) - 1)
LATENTE = (cu.in_channels, P["res"] // FACTOR_VAE, P["res"] // FACTOR_VAE)
N_TOKENS = PIPE.tokenizer.model_max_length

# %% [codigo] s03-arquitectura-dibujo
def dibujar_arquitectura(ax, lora=None):
    """Prompt → CLIP → UNet (× pasos) → VAE → imagen. Con lora={"capas",
    "n"} marca qué queda congelado y dónde entra el adaptador (sección 04)."""
    frio = "#d9d9d9" if lora else "#dbe9f6"
    nota = "\ncongelado" if lora else ""
    nota_unet = "\nW0 congelado" if lora else ""
    caja(ax, 0, 0, "prompt\n(texto)", "white", ancho=1.3)
    caja(ax, 2.6, 0, f"CLIP text encoder\n{ct.num_hidden_layers} capas · dim "
         f"{ct.hidden_size}\n{millones(PIPE.text_encoder):.1f} M{nota}", frio)
    caja(ax, 6.0, 0, f"UNet · {millones(UNET):.1f} M\n"
         f"{len(cu.down_block_types)} down → mid → {len(cu.up_block_types)} up"
         f"\ncross-attention mira al texto{nota_unet}",
         "#e6dcf2" if lora else frio, ancho=2.7, alto=1.9)
    caja(ax, 9.8, 0, f"VAE decoder\n×{FACTOR_VAE} por lado\n"
         f"{millones(PIPE.vae.decoder):.1f} M{nota}", frio)
    caja(ax, 12.3, 0, f"imagen\n{P['res']}×{P['res']}×3", "white", ancho=1.4)
    caja(ax, 6.0, -2.2, f"ruido inicial\nx_T: {LATENTE}", "white", alto=1.0)
    flecha(ax, 0.65, 0, 1.6, 0, f"{N_TOKENS} tokens")
    flecha(ax, 3.6, 0, 4.65, 0, f"c: ({N_TOKENS}, {ct.hidden_size})")
    flecha(ax, 7.35, 0, 8.8, 0, f"x_0: {LATENTE}")
    flecha(ax, 10.8, 0, 11.6, 0)
    flecha(ax, 6.0, -1.7, 6.0, -0.95)
    flecha(ax, 7.0, 1.0, 5.0, 1.0, connectionstyle="arc3,rad=0.7")
    ax.text(6.0, 1.95, f"× {P['pasos_inferencia']} pasos: x_t → x_(t−1)",
            ha="center", va="bottom", fontsize=8)
    if lora:
        ax.text(6.0, -3.1, f"LoRA (se entrena): {', '.join(MODULOS)} de cada "
                f"atención · {lora['capas']} capas · {lora['n']:,} parámetros",
                ha="center", fontsize=8, color="#5b2c83", fontweight="bold")
        ax.legend(handles=[Patch(fc="#d9d9d9", ec="k", label="congelado"),
                           Patch(fc="#e6dcf2", ec="k", label="recibe LoRA")],
                  loc="upper left", fontsize=8)
    ax.set(xlim=(-0.9, 13.2), ylim=(-3.4, 2.6))
    ax.axis("off")


fig, ax = plt.subplots(figsize=(13, 4.2))
dibujar_arquitectura(ax)
ax.set_title("Stable Diffusion por dentro (cifras de la configuración cargada)")
plt.show()

# %% [texto] s03-parametros-explica

# %% [codigo] s03-parametros
def partes():
    """Millones de parámetros por pieza y por bloque, en el orden del flujo."""
    filas = [("CLIP", "text encoder", millones(PIPE.text_encoder))]
    for nombre in ("conv_in", "time_embedding", "down_blocks", "mid_block",
                   "up_blocks", "conv_out"):
        hijo = getattr(UNET, nombre, None)
        if isinstance(hijo, torch.nn.ModuleList):
            filas += [("UNet", f"{nombre}.{i}", millones(h))
                      for i, h in enumerate(hijo)]
        elif hijo is not None:
            filas.append(("UNet", nombre, millones(hijo)))
    filas += [("VAE", "encoder", millones(PIPE.vae.encoder)),
              ("VAE", "decoder", millones(PIPE.vae.decoder))]
    return pd.DataFrame(filas, columns=["pieza", "bloque", "M"])


PARTES = partes()
COLOR_PIEZA = {"CLIP": "#ff7f0e", "UNet": "#1f77b4", "VAE": "#2ca02c"}
fig, ax = plt.subplots(figsize=(8, 0.32 * len(PARTES) + 1))
y = np.arange(len(PARTES))[::-1]
ax.barh(y, PARTES["M"], color=PARTES["pieza"].map(COLOR_PIEZA))
ax.set_yticks(y, PARTES["pieza"] + " · " + PARTES["bloque"], fontsize=8)
for yi, m in zip(y, PARTES["M"]):
    ax.text(m, yi, f" {m:.1f} M", va="center", fontsize=7)
ax.set(xlabel="millones de parámetros",
       title="¿Dónde están los parámetros? (en el orden en que fluye el dato)")
ax.set_xlim(0, PARTES["M"].max() * 1.15)
plt.tight_layout()
plt.show()

# %% [texto] s03-generar-explica

# %% [codigo] s03-generar
def tiene_lora():
    """¿Ya tiene el UNet un adaptador? (antes de la sección 05, no)."""
    return bool(getattr(UNET, "peft_config", None))


def usar_lora(si):
    """Prende (si=True) o apaga el adaptador. W0 nunca se toca."""
    if tiene_lora():
        (UNET.enable_adapters if si else UNET.disable_adapters)()
    elif si:
        raise RuntimeError("Aún no hay adaptador: corre la sección 05.")


def combinar(prompts, semillas):
    """Todas las parejas (prompt, semilla), prompt por prompt."""
    return [(p, s) for p in prompts for s in semillas]


@torch.no_grad()
def generar(pares, lora=False, escala=1.0):
    """Una imagen por pareja (prompt, semilla). lora=False → el modelo base.
    escala = λ multiplica a ΔW (solo con lora=True)."""
    usar_lora(lora)
    UNET.eval()
    # sin adaptador no se pasa scale: diffusers lo exige solo con LoRA
    extra = {"cross_attention_kwargs": {"scale": escala}} if lora else {}
    salida = []
    for i in range(0, len(pares), 2):  # de 2 en 2: cabe en la T4
        lote = pares[i:i + 2]
        gens = [torch.Generator("cpu").manual_seed(s) for _, s in lote]
        salida += PIPE([p for p, _ in lote], generator=gens,
                       num_inference_steps=P["pasos_inferencia"],
                       height=P["res"], width=P["res"], **extra).images
    return salida

# %% [texto] s03-apriori-explica

# %% [codigo] s03-apriori
@torch.no_grad()
def ver_denoising(prompt, semilla0=0, cuadros=5):
    """La misma generación vista a medio camino: decodifica con el VAE el
    latent x_t después de algunos pasos del scheduler."""
    usar_lora(False)
    total = P["pasos_inferencia"]
    elegidos = sorted({int(i) for i in np.linspace(0, total - 1, cuadros)})
    latentes = {}

    def guardar(pipe, i, t, kw):          # diffusers la llama tras cada paso
        if i in elegidos:
            latentes[i] = kw["latents"].clone()
        return kw

    PIPE(prompt, generator=torch.Generator("cpu").manual_seed(semilla0),
         num_inference_steps=total, height=P["res"], width=P["res"],
         callback_on_step_end=guardar,
         callback_on_step_end_tensor_inputs=["latents"])
    imgs = []
    for i in elegidos:
        x = PIPE.vae.decode(latentes[i] / cv.scaling_factor).sample
        imgs += PIPE.image_processor.postprocess(x, output_type="pil")
    malla(imgs, filas=1,
          titulo=f"De ruido a imagen · «{textwrap.shorten(prompt, 40)}»",
          etiquetas=[f"tras el paso {i + 1} de {total}" for i in elegidos])


ver_denoising(PROMPTS[0])

# %% [texto] s03-prompts-explica

# %% [codigo] s03-prompts
ANTES = generar(combinar(PROMPTS, P["semillas"]))
malla(ANTES, filas=len(PROMPTS), titulo="ANTES · el modelo base con tus prompts",
      etiquetas=PROMPTS)                   # una etiqueta por fila

# %% [texto] s03-validation-explica

# %% [codigo] s03-validation
# Tres imágenes reales de validation (arriba) y lo que el base genera con
# su mismo caption (abajo). Semillas 1000, 1001, … : ninguna otra celda las usa.
k = min(3, len(IMGS["validation"]))
pares_val = [(TEXTOS["validation"][i], 1000 + i) for i in range(k)]
base_val = generar(pares_val)
malla(IMGS["validation"][:k] + base_val, filas=2,
      titulo="validation: real (arriba) y el base con el mismo caption (abajo)",
      etiquetas=[f"real · {t}" for t, _ in pares_val]
      + [f"base · {t}" for t, _ in pares_val])

# %% [texto] s03-bench-explica

# %% [codigo] s03-bench-clip
# Las herramientas de medir: las mismas que usarán las secciones 07 y 08.
import torch.nn.functional as F
from transformers import CLIPModel, CLIPProcessor

CLIP = CLIPModel.from_pretrained(MODELO_CLIP).to(DEVICE).eval()
PROC = CLIPProcessor.from_pretrained(MODELO_CLIP)


def _vector(salida):
    """get_*_features devuelve un tensor o (versiones nuevas) un objeto."""
    if torch.is_tensor(salida):
        return salida
    for campo in ("image_embeds", "text_embeds", "pooler_output"):
        if getattr(salida, campo, None) is not None:
            return getattr(salida, campo)
    raise TypeError(type(salida))


@torch.no_grad()
def emb_imagenes(imgs):
    """(N, D) con norma 1: el coseno entre dos imágenes es su producto punto."""
    out = []
    for i in range(0, len(imgs), 32):
        x = PROC(images=imgs[i:i + 32], return_tensors="pt").to(CLIP.device)
        out.append(_vector(CLIP.get_image_features(**x)).float().cpu())
    return F.normalize(torch.cat(out), dim=-1)


@torch.no_grad()
def emb_textos(textos):
    x = PROC(text=list(textos), return_tensors="pt", padding=True,
             truncation=True, max_length=77).to(CLIP.device)
    return F.normalize(_vector(CLIP.get_text_features(**x)).float().cpu(), dim=-1)


def clip_score(imgs, textos, emb=None):
    """100 · coseno(imagen_i, texto_i), promediado sobre las parejas."""
    emb = emb_imagenes(imgs) if emb is None else emb
    return float(100 * (emb * emb_textos(textos)).sum(-1).mean())


def generadas(conjunto, semilla0, modelos=("base", "LoRA")):
    """P["n_gen"] imágenes con los captions de `conjunto` (en ciclo), con
    cada modelo y las MISMAS parejas (caption, semilla), y sus embeddings."""
    textos = TEXTOS[conjunto]
    pares = [(textos[i % len(textos)], semilla0 + i) for i in range(P["n_gen"])]
    gen = {"textos": [t for t, _ in pares], "emb": {}}
    for k in modelos:
        gen[k] = generar(pares, lora=k == "LoRA")
        gen["emb"][k] = emb_imagenes(gen[k])
    return gen


EMB_TRAIN = emb_imagenes(IMGS["train"])        # para estilo y memorización

# %% [codigo] s03-bench-metricas
def m_clip(gen):
    return {k: clip_score(None, gen["textos"], gen["emb"][k]) for k in gen["emb"]}


def m_estilo(conjunto, gen):
    """Coseno medio entre las generadas y el centroide CLIP de las reales
    de `conjunto`. Referencia: las reales de train contra ese centroide."""
    centro = F.normalize(emb_imagenes(IMGS[conjunto]).mean(0), dim=-1)
    salida = {k: float((e @ centro).mean()) for k, e in gen["emb"].items()}
    salida["referencia"] = float((EMB_TRAIN @ centro).mean())
    return salida


def vecino(emb):
    """Coseno CLIP del vecino más cercano en train, para cada fila."""
    return (emb @ EMB_TRAIN.T).max(dim=1).values


def m_memoria(conjunto, gen):
    """Media del coseno al vecino de train: generadas y, como referencia,
    imágenes reales de `conjunto` que el modelo nunca vio."""
    salida = {k: float(vecino(e).mean()) for k, e in gen["emb"].items()}
    salida["referencia"] = float(vecino(emb_imagenes(IMGS[conjunto])).mean())
    return salida


# Prompts que no tienen nada que ver con el dataset demo. Si tu dataset ES
# de perros, ciudades o fruta, cambia esta lista por otros temas ajenos.
PROMPTS_AJENOS = ["a photo of a dog", "a city street at night",
                  "a bowl of fruit"]


def m_olvido(semillas, modelos=("base", "LoRA")):
    """CLIP score de cada prompt ajeno por modelo, mismas semillas.
    Devuelve la tabla por prompt y las imágenes (prompt por prompt)."""
    pares = combinar(PROMPTS_AJENOS, semillas)
    imgs = {k: generar(pares, lora=k == "LoRA") for k in modelos}
    n, filas = len(semillas), []
    for j, prompt in enumerate(PROMPTS_AJENOS):
        filas.append({"prompt": prompt, **{
            k: clip_score(v[j * n:(j + 1) * n], [prompt] * n)
            for k, v in imgs.items()}})
    return pd.DataFrame(filas).set_index("prompt"), imgs

# %% [codigo] s03-bench
# La tarjeta de benchmark del BASE en validation. Las mismas parejas
# (caption, semilla 1000, 1001, …) que medirá la sección 07 con LoRA.
CLIP.to(DEVICE)                     # por si vuelves a correr la tarjeta
GEN_BENCH = generadas("validation", 1000, modelos=("base",))
OLVIDO_BENCH, _ = m_olvido(P["semillas"], modelos=("base",))
BENCH_BASE = {"CLIP score": m_clip(GEN_BENCH),
              "parecido al estilo": m_estilo("validation", GEN_BENCH),
              "vecino en train": m_memoria("validation", GEN_BENCH),
              "olvido": OLVIDO_BENCH.mean().to_dict()}
# (la loss de difusión del base se mide en la sección 05: LOSS_BASE_VAL)
display(pd.DataFrame(BENCH_BASE).T.style.format("{:.4f}", na_rep="—")
        .set_caption("BENCHMARK DEL MODELO BASE · validation · antes de entrenar"))

# Tus prompts.txt: cada imagen de ANTES contra su prompt, según CLIP.
n = len(P["semillas"])
POR_PROMPT = pd.DataFrame(
    {"prompt": PROMPTS,
     f"CLIP medio ({n} semillas)": [clip_score(ANTES[j * n:(j + 1) * n], [p] * n)
                                    for j, p in enumerate(PROMPTS)]},
    index=pd.RangeIndex(1, len(PROMPTS) + 1, name="#"))
display(POR_PROMPT.round(2))
malla(ANTES[::n], filas=1, titulo="Benchmark · el base con tus prompts "
      f"(semilla {P['semillas'][0]}), con su CLIP score",
      etiquetas=[f"#{i} · CLIP medio {s:.1f}"
                 for i, s in POR_PROMPT.iloc[:, 1].items()])
# CLIP no se usa hasta la sección 07: fuera de la GPU mientras se entrena.
CLIP.to("cpu")
if CUDA:
    torch.cuda.empty_cache()

# %% [texto] s03-bench-leer

# %% [texto] s03-pruebalo-explica

# %% [codigo] s03-pruebalo
# 🎮 Pruébalo: escribe tu prompt y mira qué hace el modelo BASE.
MI_PROMPT = PROMPTS[0]        # p. ej. "a lighthouse on a cliff, watercolor"
MI_SEMILLA = 7                # otra semilla = otro ruido inicial


def probar_base(prompt, semilla0=7, n=2):
    """n imágenes del modelo base con `prompt`, semillas semilla0, semilla0+1…"""
    pares = [(prompt, semilla0 + i) for i in range(n)]
    malla(generar(pares), filas=1, titulo=f"BASE · «{prompt}»",
          etiquetas=[f"semilla {s}" for _, s in pares])


def panel(controles, accion, texto="Generar"):
    """Controles + botón + salida. Al hacer clic corre accion(**valores)
    dentro de la salida. Nada corre solo al mover un control."""
    import ipywidgets as W
    boton = W.Button(description=texto, button_style="primary", icon="play")
    salida = W.Output()

    def al_clic(_):
        boton.disabled, boton.description = True, "Generando…"
        with salida:
            salida.clear_output(wait=True)
            try:
                accion(**{k: c.value for k, c in controles.items()})
            finally:
                boton.disabled, boton.description = False, texto

    boton.on_click(al_clic)
    display(W.VBox([*controles.values(), boton, salida]))


probar_base(MI_PROMPT, MI_SEMILLA)

# %% [codigo] s03-pruebalo-panel
# La misma prueba con controles: escribe, elige semilla y presiona «Generar».
try:
    import ipywidgets as W
except ImportError:
    W = None
if W is None:
    print("Sin ipywidgets: cambia MI_PROMPT arriba y vuelve a correr esa celda.")
else:
    ancho = W.Layout(width="95%")
    panel({"prompt": W.Text(value=MI_PROMPT, description="prompt",
                            layout=ancho),
           "semilla0": W.IntSlider(value=MI_SEMILLA, min=0, max=999,
                                   description="semilla")},
          probar_base)

# %% [texto] s03-anota
