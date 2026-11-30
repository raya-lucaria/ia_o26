# §9 · Laboratorio: jugar con el LoRA ya entrenado y ya evaluado. Panel con
# prompt, λ, semilla, pasos y guía (base vs LoRA, cada una con su vecino
# CLIP en train) y la tira de λ. Solo genera y mira train: no cambia
# ninguna métrica ni toca test.

# %% [texto] s09-intro

# %% [codigo] s09-lab
@torch.no_grad()
def generar_una(prompt, semilla0, lora=False, lam=1.0, pasos=None, guia=7.5):
    """Una imagen con todos los parámetros a la vista. lam = λ (solo LoRA)."""
    usar_lora(lora)
    extra = {"cross_attention_kwargs": {"scale": lam}} if lora else {}
    return PIPE(prompt, generator=torch.Generator("cpu").manual_seed(semilla0),
                num_inference_steps=pasos or P["pasos_inferencia"],
                guidance_scale=guia, height=P["res"], width=P["res"],
                **extra).images[0]


def vecino_train(img):
    """La imagen de train más parecida según CLIP, y su coseno."""
    cos = (emb_imagenes([img]) @ EMB_TRAIN.T)[0]
    j = int(cos.argmax())
    return IMGS["train"][j], float(cos[j])


def laboratorio(prompt, lam=1.0, semilla0=7, pasos=None, guia=7.5):
    """Base y LoRA(λ) con el mismo ruido; junto a cada una, su vecino en train."""
    imgs, etiquetas = [], []
    for quien, lora in (("base", False), (f"LoRA λ={lam:g}", True)):
        img = generar_una(prompt, semilla0, lora, lam, pasos, guia)
        cerca, cos = vecino_train(img)
        imgs += [img, cerca]
        etiquetas += [quien, f"vecino en train · cos {cos:.3f}"]
    malla(imgs, filas=1, titulo=f"«{prompt}» · semilla {semilla0} · "
          f"{pasos or P['pasos_inferencia']} pasos · guía {guia:g}",
          etiquetas=etiquetas)
    ref = VAL["vecino en train"]["referencia"]
    print(f"Referencia: una imagen REAL de validation queda, en promedio, a "
          f"cos {ref:.3f} de su vecino en train.")


MI_PROMPT = PROMPTS[0]        # escribe aquí lo que quieras probar
MI_LAMBDA = 1.0               # 0 → 1.5
MI_SEMILLA = 7
MI_PASOS = P["pasos_inferencia"]   # más pasos: más detalle, más tiempo
MI_GUIA = 7.5                 # cuánto obedece al prompt (1 = poco, 12 = mucho)
laboratorio(MI_PROMPT, MI_LAMBDA, MI_SEMILLA, MI_PASOS, MI_GUIA)

# %% [codigo] s09-lab-panel
# El panel del laboratorio. Nada se genera hasta que presionas «Generar».
try:
    import ipywidgets as W
except ImportError:
    W = None
if W is None:
    print("Sin ipywidgets: cambia las variables MI_… arriba y vuelve a correr.")
else:
    ancho = W.Layout(width="95%")
    panel({"prompt": W.Text(value=MI_PROMPT, description="prompt",
                            layout=ancho),
           "lam": W.FloatSlider(value=MI_LAMBDA, min=0.0, max=1.5, step=0.05,
                                description="λ"),
           "semilla0": W.IntSlider(value=MI_SEMILLA, min=0, max=999,
                                   description="semilla"),
           "pasos": W.IntSlider(value=MI_PASOS, min=2, max=50,
                                description="pasos"),
           "guia": W.FloatSlider(value=MI_GUIA, min=1.0, max=12.0, step=0.5,
                                 description="guía")},
          laboratorio)

# %% [texto] s09-tira-explica

# %% [codigo] s09-tira
LAMBDAS_TIRA = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5]


def tira_lambda(prompt, semilla0=7):
    """El mismo prompt y la misma semilla con λ de 0 a 1.5, en una fila."""
    imgs = [generar_una(prompt, semilla0, lora=True, lam=lam)
            for lam in LAMBDAS_TIRA]
    malla(imgs, filas=1, titulo=f"Tira de λ · «{prompt}» · semilla {semilla0}",
          etiquetas=[f"λ = {lam:g}" for lam in LAMBDAS_TIRA])


# 7 imágenes: no se generan con «Ejecutar todo». Usa el panel de abajo o
# pon CORRER_TIRA = True. (La prueba rápida en CPU, RAPIDO, sí la corre.)
CORRER_TIRA = False
if CORRER_TIRA or RAPIDO:
    tira_lambda(MI_PROMPT, MI_SEMILLA)

# %% [codigo] s09-tira-panel
try:
    import ipywidgets as W
except ImportError:
    W = None
if W is None:
    print("Sin ipywidgets: cambia MI_PROMPT o MI_SEMILLA y corre la celda de arriba.")
else:
    panel({"prompt": W.Text(value=MI_PROMPT, description="prompt",
                            layout=W.Layout(width="95%")),
           "semilla0": W.IntSlider(value=MI_SEMILLA, min=0, max=999,
                                   description="semilla")},
          tira_lambda, texto="Generar la tira")

# %% [texto] s09-cierre
