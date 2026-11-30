# §3 · Antes: el modelo base, sin entrenar, contesta prompts.txt y tres
# ejemplos de validation. Publica TOK, LM, formatear, generar, respuestas,
# liberar y BASE_PROMPTS (las respuestas del base, para comparar en §08), y
# para las celdas 🎮: COLOR_MODELO, lado_a_lado, panel, MI_PROMPT. También
# entiende el modelo (dibujar_arquitectura, parametros_por_tipo, candidatos)
# y lo mide antes de entrenar: tokenizar, TOKS, perdida_val, las métricas,
# evaluar y BENCH_BASE (el benchmark del base en validation).

# %% [texto] s03-intro

# %% [codigo] s03-cargar
import contextlib
import gc
import math
import time

from packaging.version import Version
from transformers import AutoModelForCausalLM, AutoTokenizer

# transformers ≥ 4.56 llama «dtype» a lo que antes era «torch_dtype».
_DT = ("dtype" if Version(transformers.__version__) >= Version("4.56")
       else "torch_dtype")
TOK = AutoTokenizer.from_pretrained(MODELO)
if TOK.pad_token is None:
    TOK.pad_token = TOK.eos_token
LM = AutoModelForCausalLM.from_pretrained(MODELO, **{_DT: DTYPE}).to(DEVICE)
LM.requires_grad_(False)                 # congelado: solo LoRA va a entrenar
LM.eval()
# Generación greedy: sin azar ni penalizaciones (Qwen trae sampling por omisión).
_g = LM.generation_config
_g.do_sample, _g.temperature, _g.top_p, _g.top_k = False, None, None, None
_g.repetition_penalty = None
# Tope de tokens al generar: el completion más largo de train y validation
# (con su marca de fin), + 8 de holgura, sin pasar de max_len. Test no se mira.
P["max_new"] = min(P["max_len"], 8 + max(
    len(TOK(e["completion"], add_special_tokens=False)["input_ids"]) + 1
    for parte in ("train", "validation") for e in DATOS[parte]))
print("max_new =", P["max_new"], "tokens")
n_lm = sum(p.numel() for p in LM.parameters())
print(f"{MODELO}: {n_lm / 1e6:,.0f} M parámetros · "
      f"{n_lm * LM.dtype.itemsize / 1e9:.2f} GB en {LM.dtype}")


def liberar():
    """Suelta lo que ya no se usa de la memoria (GPU y RAM)."""
    gc.collect()
    if CUDA:
        torch.cuda.empty_cache()

# %% [texto] s03-historia

# %% [codigo] s03-arquitectura-piezas
# Dibujos y cuentas a partir de LM.config y de los pesos: nada escrito a mano.
from matplotlib.patches import FancyBboxPatch

GRIS, LILA = "#eeeeee", "#ead9f5"


def lineales_bloque0():
    """{lineal: (salida, entrada)} de las lineales del bloque 0."""
    return {n.split(".")[-1]: tuple(getattr(m, "base_layer", m).weight.shape)
            for n, m in LM.named_modules()
            if ".layers.0." in n and n.split(".")[-1].endswith("_proj")}


def _caja(eje, x, y, texto, ancho=1.65, alto=0.9, borde="#555555",
          fondo=GRIS):
    eje.add_patch(FancyBboxPatch((x - ancho / 2, y - alto / 2), ancho, alto,
                                 boxstyle="round,pad=0.03", fc=fondo,
                                 ec=borde, lw=1.4))
    eje.text(x, y, texto, ha="center", va="center", fontsize=8.5,
             color="#111")


def _flecha(eje, a, b, color="#444444"):
    eje.annotate("", b, a, arrowprops=dict(arrowstyle="->", color=color,
                                           lw=1.1))


def _fila_de_arriba(eje, lora):
    """Texto → tokens → embeddings → N bloques → norma → LM head → p."""
    c = LM.config
    V, d, N = c.vocab_size, c.hidden_size, c.num_hidden_layers
    fijo = "\n(congelado)" if lora else ""
    cajas = ["texto", f"tokenizer\n{len(TOK):,} tokens",
             f"embeddings\n{V:,} × {d}{fijo}", f"{N} × bloque\ndecoder",
             f"RMSNorm\nfinal{fijo}",
             f"LM head\n{d} → {V:,}" + ("\n(= embeddings)"
                                         if c.tie_word_embeddings else fijo),
             "softmax\np(siguiente token)"]
    xs = np.linspace(1.4, 18.1, len(cajas))
    for j, (x, t) in enumerate(zip(xs, cajas)):
        _caja(eje, x, 6.6, t, ancho=2.2, alto=1.25)
        if j:
            _flecha(eje, (xs[j - 1] + 1.1, 6.6), (x - 1.1, 6.6))
    eje.add_patch(plt.Rectangle((0.15, 0.15), 19.2, 4.85, fill=False,
                                ls="--", ec="#888888"))
    for xb, xr in [(xs[3] - 1.1, 0.15), (xs[3] + 1.1, 19.35)]:
        eje.plot([xb, xr], [5.97, 5.0], ls="--", color="#888888", lw=0.8)
    eje.text(0.35, 4.65, f"dentro de cada bloque: los {N} tienen esta forma, "
             "cada uno con sus propios pesos", fontsize=9, style="italic")

# %% [codigo] s03-arquitectura
def dibujar_arquitectura(lora=None, titulo=None):
    """El modelo con las formas reales. lora = {lineal: entrenables} marca
    en morado dónde se inyecta LoRA; el resto queda congelado."""
    c, L, lora = LM.config, lineales_bloque0(), lora or {}
    d, h, kv = c.hidden_size, c.num_attention_heads, c.num_key_value_heads
    fig, eje = plt.subplots(figsize=(15, 6.3))
    eje.set(xlim=(0, 19.5), ylim=(0, 7.4))
    eje.axis("off")
    _fila_de_arriba(eje, lora)
    nodos = {"x": (0.85, 2.3, f"entrada\nd = {d}"), "n1": (2.5, 2.3, "RMSNorm"),
             "q_proj": (4.3, 3.5), "k_proj": (4.3, 2.3), "v_proj": (4.3, 1.1),
             "att": (6.3, 2.3, f"atención\n{h} cabezas q\n{kv} cabezas k, v"),
             "o_proj": (8.3, 2.3), "s1": (9.6, 2.3, "+"),
             "n2": (10.9, 2.3, "RMSNorm"), "gate_proj": (12.8, 3.1),
             "up_proj": (12.8, 1.5), "act": (14.7, 2.3, "SiLU(gate)\n× up"),
             "down_proj": (16.6, 2.3), "s2": (18.4, 2.3, "+")}
    ancho = {k: 0.5 if k[0] == "s" else 1.3 if k in ("x", "n1", "n2")
             else 1.65 for k in nodos}
    for k, (x, y, *t) in nodos.items():
        if k in L:
            s, e = L[k]
            nota = (f"\n+ LoRA {lora[k]:,}" if k in lora
                    else "\ncongelada" if lora else "")
            _caja(eje, x, y, f"{k}\n{e:,} → {s:,}{nota}", alto=1.0,
                  borde=COLOR_MODELO["LoRA"] if k in lora else "#555555",
                  fondo=LILA if k in lora else GRIS)
        else:
            _caja(eje, x, y, t[0], ancho=ancho[k],
                  alto=0.5 if k[0] == "s" else 1.0)
    for a, b in [("x", "n1"), ("n1", "q_proj"), ("n1", "k_proj"),
                 ("n1", "v_proj"), ("q_proj", "att"), ("k_proj", "att"),
                 ("v_proj", "att"), ("att", "o_proj"), ("o_proj", "s1"),
                 ("s1", "n2"), ("n2", "gate_proj"), ("n2", "up_proj"),
                 ("gate_proj", "act"), ("up_proj", "act"),
                 ("act", "down_proj"), ("down_proj", "s2")]:
        (xa, ya, *_), (xb, yb, *_) = nodos[a], nodos[b]
        _flecha(eje, (xa + ancho[a] / 2, ya), (xb - ancho[b] / 2, yb))
    # Las conexiones residuales: la entrada se suma a la salida de cada parte.
    eje.plot([0.85, 0.85, 9.6], [2.8, 4.25, 4.25], color="#2ca02c", lw=1.2)
    _flecha(eje, (9.6, 4.25), (9.6, 2.55), color="#2ca02c")
    eje.plot([9.6, 9.6, 18.4], [2.05, 0.45, 0.45], color="#2ca02c", lw=1.2)
    _flecha(eje, (18.4, 0.45), (18.4, 2.05), color="#2ca02c")
    eje.text(5.0, 4.35, "residual", color="#2ca02c", fontsize=8)
    eje.set_title(titulo or f"{MODELO} · {n_lm / 1e6:,.0f} M parámetros")
    plt.tight_layout()
    plt.show()


dibujar_arquitectura()

# %% [texto] s03-parametros-explica

# %% [codigo] s03-parametros
ORDEN_TIPOS = ["embed_tokens", "q_proj", "k_proj", "v_proj", "o_proj",
               "gate_proj", "up_proj", "down_proj", "RMSNorm", "lm_head"]


def parametros_por_tipo():
    """Parámetros por tipo de capa, sumando los N bloques: congelados y
    entrenables. Un peso compartido cuenta una sola vez."""
    cuenta = {}
    for n, p in LM.named_parameters():
        tipo = next((t for t in n.split(".") if t.endswith("_proj")
                     or t in ("embed_tokens", "lm_head")),
                    "RMSNorm" if "norm" in n else "otro")
        cuenta.setdefault(tipo, [0, 0])[int(p.requires_grad)] += p.numel()
    df = pd.DataFrame(cuenta, index=["congelados", "entrenables"]).T
    return df.loc[sorted(df.index, key=lambda t: ORDEN_TIPOS.index(t)
                         if t in ORDEN_TIPOS else 99)]


def barras_parametros(df, titulo):
    """Barras horizontales por tipo; con LoRA, escala log y su barra morada."""
    fig, eje = plt.subplots(figsize=(9.5, 3.9))
    y, total = np.arange(len(df))[::-1], df.values.sum()
    eje.barh(y, df["congelados"], color="#bbbbbb", label="congelados")
    if df["entrenables"].sum():
        eje.barh(y, df["entrenables"], height=0.45,
                 color=COLOR_MODELO["LoRA"], label="entrenables (LoRA)")
        eje.set_xscale("log")
        eje.set_xlim(left=1)
    for yi, (_, f) in zip(y, df.iterrows()):
        n = f["congelados"]
        txt = (f"{n / 1e6:,.1f} M" if n >= 1e6 else f"{n:,}") + (
            f" ({100 * n / total:.3g} %)")
        if f["entrenables"]:
            txt += f" · LoRA {f['entrenables']:,}"
        eje.text(max(n, f["entrenables"], 1) * 1.15, yi, txt, va="center",
                 fontsize=8)
    eje.set_yticks(y, df.index, fontfamily="monospace")
    eje.set(xlabel="parámetros (sumando los bloques)", title=titulo)
    eje.margins(x=0.35)
    eje.grid(axis="y", visible=False)
    eje.legend(loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2,
               fontsize=8, frameon=False)
    plt.tight_layout()
    plt.show()


PARAMS_BASE = parametros_por_tipo()
barras_parametros(PARAMS_BASE, f"¿Dónde están los {n_lm / 1e6:,.0f} M "
                  "parámetros del base?")

# %% [texto] s03-plantilla-explica

# %% [codigo] s03-plantilla
import html
import re


def formatear(prompt):
    """El prompt dentro de la plantilla de chat del modelo, listo para que
    el asistente conteste."""
    return TOK.apply_chat_template([{"role": "user", "content": prompt}],
                                   tokenize=False, add_generation_prompt=True)


def ver_plantilla(texto):
    """El texto ya formateado, con las marcas especiales resaltadas."""
    marcas = [html.escape(t) for t in TOK.all_special_tokens if t in texto]
    cuerpo = html.escape(texto)
    if marcas:
        cuerpo = re.sub("|".join(map(re.escape, marcas)), lambda m: (
            f"<span style='background:#ffd28a;color:#000'>{m.group(0)}</span>"),
            cuerpo)
    try:
        from IPython.display import HTML
        display(HTML("<pre style='white-space:pre-wrap;overflow-wrap:anywhere;"
                     "background:#f6f6f6;"
                     f"color:#111;padding:6px 10px'>{cuerpo}</pre>"))
    except ImportError:
        print(texto)


ver_plantilla(formatear(PROMPTS[0]))

# %% [texto] s03-generar-explica

# %% [codigo] s03-generar
def _sin_adaptador(modelo, apagar):
    """Contexto que apaga LoRA (si el modelo ya lo tiene y apagar=True)."""
    if apagar and hasattr(modelo, "disable_adapter"):
        return modelo.disable_adapter()
    return contextlib.nullcontext()


@torch.no_grad()
def generar(prompts, lora=True, max_new=None, modelo=None, lote=16,
            **muestreo):
    """Respuestas greedy, una por prompt. lora=False → el modelo base.
    `muestreo` (p. ej. do_sample=True, temperature=0.8) va directo a generate."""
    prompts = [prompts] if isinstance(prompts, str) else list(prompts)
    modelo = LM if modelo is None else modelo
    cfg = dict(max_new_tokens=max_new or P["max_new"],
               pad_token_id=TOK.pad_token_id, **muestreo)
    TOK.padding_side = "left"            # al generar, el relleno va a la izquierda
    salida = []
    with _sin_adaptador(modelo, not lora):
        modelo.eval()
        for i in range(0, len(prompts), lote):
            x = TOK([formatear(p) for p in prompts[i:i + lote]],
                    return_tensors="pt", padding=True,
                    add_special_tokens=False).to(DEVICE)
            y = modelo.generate(**x, **cfg)
            salida += TOK.batch_decode(y[:, x["input_ids"].shape[1]:],
                                       skip_special_tokens=True)
    TOK.padding_side = "right"           # al entrenar, a la derecha
    return [s.strip() for s in salida]


def respuestas(prompts, **columnas):
    """Tabla prompt → una columna por modelo (o por lo que pases)."""
    df = pd.DataFrame({"prompt": [recorta(p, 200) for p in prompts]})
    for nombre, textos in columnas.items():
        df[nombre] = [recorta(t, 400) for t in textos]
    return df

# %% [codigo] s03-lado-a-lado
import html

# Un color fijo por modelo para comparar: gris el base, morado el LoRA.
COLOR_MODELO = {"base": "#8c8c8c", "LoRA": "#9467bd"}


def lado_a_lado(prompt, **columnas):
    """El prompt arriba y una tarjeta por modelo, una junto a otra (HTML)."""
    def tarjeta(nombre, texto):
        color = COLOR_MODELO.get(nombre.split(" ")[0], "#2ca02c")
        return (f'<div style="flex:1;min-width:220px;border-left:5px solid '
                f'{color};background:#f6f6f6;color:#111;padding:6px 10px">'
                f'<b style="color:{color}">{html.escape(nombre)}</b><pre '
                f'style="white-space:pre-wrap;overflow-wrap:anywhere;margin:4px 0;'
                f'color:#111">'
                f"{html.escape(texto)}</pre></div>")
    try:
        from IPython.display import HTML
        display(HTML(
            f'<div style="font-size:13px"><div style="color:#111;background:'
            f'#e8e8e8;padding:4px 10px"><b>prompt</b><pre style="white-space:'
            f'pre-wrap;overflow-wrap:anywhere;margin:2px 0">'
            f'{html.escape(prompt)}</pre></div><div '
            f'style="display:flex;gap:8px;flex-wrap:wrap;margin-top:6px">'
            + "".join(tarjeta(n, t) for n, t in columnas.items())
            + "</div></div>"))
    except ImportError:
        print("prompt:", prompt)
        for nombre, texto in columnas.items():
            print(f"--- {nombre} ---\n{texto}")


def panel(controles, accion, boton="Generar"):
    """Controles + un botón: al dar clic, accion(**valores) en su salida.
    Nada corre al mover un control; solo al dar clic."""
    import ipywidgets as W
    salida = W.Output()
    b = W.Button(description=boton, button_style="primary", icon="play")

    def clic(_):
        salida.clear_output()
        with salida:
            accion(**{k: c.value for k, c in controles.items()})
    b.on_click(clic)
    display(W.VBox([*controles.values(), b, salida]))

# %% [texto] s03-apriori-explica

# %% [codigo] s03-apriori
def visible(token):
    """El token con su espacio (␣) y su salto de línea (↵) a la vista."""
    return token.replace(" ", "␣").replace("\n", "↵") or "∅"


@torch.no_grad()
def candidatos(prompt, prefijo="", lora=False, k=5):
    """Los k tokens más probables justo después de prompt + prefijo."""
    x = TOK([formatear(prompt) + prefijo], return_tensors="pt",
            add_special_tokens=False).to(DEVICE)
    with _sin_adaptador(LM, not lora):
        logits = LM(**x, logits_to_keep=1).logits[0, -1].float()
    p, ids = logits.softmax(-1).topk(k)
    return [("[fin]" if i in TOK.all_special_ids else TOK.decode([i]), q)
            for i, q in zip(ids.tolist(), p.tolist())]


def mostrar_top5(columnas, titulo):
    """Barras en HTML (cualquier alfabeto): una tarjeta por modelo, cada
    barra tan larga como la probabilidad de su token."""
    tarjetas = []
    for nombre, lista in columnas.items():
        color = COLOR_MODELO.get(nombre.split(" ")[0], "#555555")
        filas = "".join(
            f"<tr><td style='font-family:monospace;padding-right:8px;"
            f"white-space:pre'>{html.escape(visible(t))}</td><td style="
            f"'width:100%'><div style='background:{color};height:14px;"
            f"width:{100 * q:.1f}%'></div></td><td style="
            f"'padding-left:6px'>{q:.2f}</td></tr>" for t, q in lista)
        tarjetas.append(
            f"<div style='flex:1;min-width:240px;background:#f6f6f6;color:"
            f"#111;padding:6px 10px;border-left:5px solid {color}'><b style="
            f"'color:{color}'>{nombre}</b><table style='width:100%;color:"
            f"#111;font-size:13px'>{filas}</table></div>")
    try:
        from IPython.display import HTML
        display(HTML(f"<div><b>¿Qué token sigue?</b> {html.escape(titulo)}"
                     "</div><div style='display:flex;gap:8px;flex-wrap:wrap'>"
                     + "".join(tarjetas) + "</div>"))
    except ImportError:
        print(titulo, columnas)


# Lo que el modelo «ya sabe» antes de ver tu dataset:
mostrar_top5({"base": candidatos(PROMPTS[0])},
             f"el primer token de la respuesta a «{recorta(PROMPTS[0], 60)}»")
mostrar_top5({"base": candidatos("¿Cuál es la capital de Francia?",
                                 prefijo="La capital de Francia es")},
             "después de «La capital de Francia es»")
# Una palabra puede ocupar varios tokens: la barra solo muestra el primero.
print("« París» se escribe con estos tokens:", " · ".join(
    visible(TOK.decode([i]))
    for i in TOK(" París", add_special_tokens=False)["input_ids"]))

# %% [codigo] s03-antes
# El modelo base con tus prompts de prueba (los que NO están en el dataset).
t0 = time.perf_counter()
BASE_PROMPTS = generar(PROMPTS, lora=False)
mostrar(respuestas(PROMPTS, base=BASE_PROMPTS))

# Y tres ejemplos de validation, con la respuesta que pide tu dataset.
VAL3 = DATOS["validation"][:3]
mostrar(respuestas([e["prompt"] for e in VAL3],
                   esperado=[e["completion"] for e in VAL3],
                   base=generar([e["prompt"] for e in VAL3], lora=False)))
print(f"({time.perf_counter() - t0:.0f} s generando)")

# %% [texto] s03-lee

# %% [texto] s03-benchmark-explica

# %% [codigo] s03-tokenizar
# Cada ejemplo, listo para medir la loss: ids, labels (-100 en el
# prompt) y si se recortó. La sección 05 lo muestra por dentro.
def tokenizar(ej):
    """ids del prompt + completion y labels con -100 en el prompt."""
    p_txt = formatear(ej["prompt"])
    completo = TOK.apply_chat_template(
        [{"role": "user", "content": ej["prompt"]},
         {"role": "assistant", "content": ej["completion"]}], tokenize=False)
    if completo.startswith(p_txt):       # «completion<|im_end|>»
        c_txt = completo[len(p_txt):].rstrip("\n")
    else:                                # plantilla rara: a mano
        c_txt = ej["completion"] + TOK.eos_token
    p = TOK(p_txt, add_special_tokens=False)["input_ids"]
    c = TOK(c_txt, add_special_tokens=False)["input_ids"]
    return {"ids": (p + c)[:P["max_len"]],
            "labels": ([-100] * len(p) + c)[:P["max_len"]],
            "n_prompt": len(p), "cortado": len(p) + len(c) > P["max_len"]}


def preparar(parte):
    """Tokeniza un split entero y guarda sus ejemplos y su resumen de recortes
    en TOKS[parte] y RESUMEN[parte]."""
    todos = [dict(tokenizar(e), i=i) for i, e in enumerate(DATOS[parte])]
    # sin ningún token de completion (el prompt solo ya llena max_len): fuera
    TOKS[parte] = [t for t in todos if any(l != -100 for l in t["labels"])]
    RESUMEN[parte] = {"ejemplos": len(todos),
                      "cortados": sum(t["cortado"] for t in todos),
                      "descartados": len(todos) - len(TOKS[parte]),
                      "tokens (mediana)": int(np.median(
                          [len(t["ids"]) for t in todos]))}


# Solo train y validation: test se prepara al entrar a §08, para que ni
# siquiera sus recortes influyan en lo que decidas antes.
TOKS, RESUMEN = {}, {}
for parte in ["train", "validation"]:
    preparar(parte)
print({k: len(v) for k, v in TOKS.items()}, "ejemplos tokenizados por split")

# %% [codigo] s03-perdida
import torch.nn.functional as F


def lote(items):
    """Relleno a la derecha: pad en ids, 0 en la máscara, -100 en labels."""
    largo = max(len(t["ids"]) for t in items)
    ids = torch.full((len(items), largo), TOK.pad_token_id)
    labels = torch.full((len(items), largo), -100)
    mascara = torch.zeros((len(items), largo), dtype=torch.long)
    for i, t in enumerate(items):
        n = len(t["ids"])
        ids[i, :n], labels[i, :n] = torch.tensor(t["ids"]), torch.tensor(t["labels"])
        mascara[i, :n] = 1
    return {"ids": ids.to(DEVICE), "mascara": mascara.to(DEVICE),
            "labels": labels.to(DEVICE)}


def perdida_suma(b):
    """(suma de −log p del token correcto, número de tokens que cuentan).
    El logit de la posición i predice el token i + 1: de ahí el corrimiento."""
    logits = LM(input_ids=b["ids"], attention_mask=b["mascara"]).logits
    objetivo = b["labels"][:, 1:]
    suma = F.cross_entropy(logits[:, :-1].float().flatten(0, 1),
                           objetivo.flatten(), ignore_index=-100,
                           reduction="sum")
    return suma, (objetivo != -100).sum()


@torch.no_grad()
def perdida_val(parte="validation", lora=True, n=None):
    """Loss media por token de completion en las filas 0…n−1 de `parte`
    (n = n_val_loss por omisión). NaN si ninguna conserva su completion."""
    n = P["n_val_loss"] if n is None else n
    items, suma, cuenta = [t for t in TOKS[parte] if t["i"] < n], 0.0, 0
    estaba = LM.training
    LM.eval()
    with _sin_adaptador(LM, not lora):
        for i in range(0, len(items), 2 * P["batch"]):
            with torch.autocast("cuda", dtype=torch.float16, enabled=AMP):
                s, k = perdida_suma(lote(items[i:i + 2 * P["batch"]]))
            suma, cuenta = suma + s.item(), cuenta + k.item()
    LM.train(estaba)
    if cuenta == 0:
        print(f"(loss de {parte}: NaN, ninguna de sus primeras {n} filas "
              "conserva tokens de completion dentro de max_len)")
        return float("nan")
    return suma / cuenta

# %% [codigo] s03-metricas
# Las métricas de §07 (allá se explican a fondo).
from collections import Counter


def normalizar(texto):
    """Minúsculas y espacios colapsados (ni puntuación ni artículos se tocan)."""
    return " ".join(texto.lower().split())


def exact_match(pred, real):
    return float(normalizar(pred) == normalizar(real))


def token_f1(pred, real):
    """F1 entre las bolsas de palabras de pred y real (estilo SQuAD)."""
    p, r = normalizar(pred).split(), normalizar(real).split()
    if not p or not r:
        return float(p == r)
    comunes = sum((Counter(p) & Counter(r)).values())
    if comunes == 0:
        return 0.0
    precision, recall = comunes / len(p), comunes / len(r)
    return 2 * precision * recall / (precision + recall)

# %% [codigo] s03-evaluar
def perplexity(loss):
    """e^loss: inf si se desborda; NaN si la loss es NaN."""
    try:
        return math.exp(loss)
    except OverflowError:
        return float("inf")


def evaluar(parte, modelos=(("base", False), ("LoRA", True))):
    """Base y LoRA en los primeros n_eval ejemplos de `parte` (las mismas
    filas para las cuatro métricas) y las respuestas de cada modelo.
    En §03, antes de LoRA, se llama solo con el base."""
    ejs = DATOS[parte][:P["n_eval"]]
    reales = [e["completion"] for e in ejs]
    n_loss = sum(t["i"] < len(ejs) for t in TOKS[parte])
    largas = sum(len(TOK(r, add_special_tokens=False)["input_ids"]) + 1
                 > P["max_new"] for r in reales)
    filas, preds = {}, {}
    for nombre, lora in modelos:
        t0 = time.perf_counter()
        loss = perdida_val(parte, lora=lora, n=len(ejs))
        preds[nombre] = generar([e["prompt"] for e in ejs], lora=lora)
        filas[nombre] = {
            "loss": loss, "perplexity": perplexity(loss),
            "exact match %": 100 * np.mean(
                [exact_match(p, r) for p, r in zip(preds[nombre], reales)]),
            "token F1 %": 100 * np.mean(
                [token_f1(p, r) for p, r in zip(preds[nombre], reales)])}
        print(f"{nombre}: {time.perf_counter() - t0:.0f} s")
    print(f"cobertura en {parte}: exact match y F1 en {len(ejs)} filas; la "
          f"loss en {n_loss} de esas {len(ejs)} (las demás no conservan su "
          "completion dentro de max_len)")
    if largas:
        print(f"¡Ojo! {largas} de {len(ejs)} referencias pasan de max_new = "
              f"{P['max_new']} tokens: su exact match es 0 aunque el modelo "
              "acierte el principio")
    return pd.DataFrame(filas).T, preds


# Las cuatro, y hacia dónde es mejor cada una.
METRICAS = {"loss": "↓ mejor", "perplexity": "↓ mejor",
            "exact match %": "↑ mejor", "token F1 %": "↑ mejor"}

# %% [codigo] s03-benchmark
# El benchmark del base en validation, ANTES de entrenar: las mismas filas
# y métricas que §07 usará con el LoRA. Test no se toca aquí.
BENCH_TABLA, BENCH_PRED = evaluar("validation", modelos=[("base", False)])
BENCH_BASE = BENCH_TABLA.loc[["base"]]
# Con qué se midió: §07 reutiliza el benchmark solo si nada de esto cambió.
BENCH_CONF = {k: P[k] for k in ("n_eval", "max_new", "max_len")}


def tarjeta_metricas(fila, titulo):
    """Las cuatro métricas en mosaicos grandes, cada una con su flecha."""
    mosaicos = "".join(
        f"<div style='flex:1;min-width:130px;background:#f6f6f6;color:#111;"
        f"padding:8px 10px;border-top:5px solid {COLOR_MODELO['base']}'>"
        f"<div style='font-size:12px'>{m} · {s}</div><div style='font-size:"
        f"26px;font-weight:bold'>{fila[m]:.4g}</div></div>"
        for m, s in METRICAS.items())
    try:
        from IPython.display import HTML
        display(HTML(f"<div style='margin:4px 0'><b>{html.escape(titulo)}"
                     "</b></div><div style='display:flex;gap:8px;"
                     f"flex-wrap:wrap'>{mosaicos}</div>"))
    except ImportError:
        print(titulo, fila.to_dict())


n_bench = min(P["n_eval"], len(DATOS["validation"]))
tarjeta_metricas(BENCH_BASE.iloc[0], f"Benchmark del modelo base · "
                 f"validation · {n_bench} filas · antes de entrenar")

# %% [texto] s03-anota

# %% [texto] s03-pruebalo-explica

# %% [codigo] s03-pruebalo
# 🎮 Cambia el texto y vuelve a ejecutar la celda: contesta el modelo BASE.
MI_PROMPT = PROMPTS[0]


def probar_base(prompt, max_new=None):
    """La respuesta greedy del modelo base a tu prompt, y cuánto tardó."""
    t0 = time.perf_counter()
    r = generar(prompt, lora=False, max_new=max_new)[0]
    lado_a_lado(prompt, **{f"base · {time.perf_counter() - t0:.1f} s": r})


probar_base(MI_PROMPT)

# %% [codigo] s03-pruebalo-widgets
# La misma prueba con controles: escribe, mueve el tope y da clic en «Generar».
try:
    import ipywidgets as W
    panel({"prompt": W.Textarea(value=MI_PROMPT, description="prompt",
                                layout=W.Layout(width="95%", height="80px")),
           "max_new": W.IntSlider(value=P["max_new"], min=8,
                                  max=max(P["max_new"], 256), step=8,
                                  description="max_new")},
          probar_base)
except ImportError:
    print("(sin ipywidgets: edita MI_PROMPT en la celda de arriba)")
