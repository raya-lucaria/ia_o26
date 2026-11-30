# §9 · Laboratorio: después del test, para jugar con tu LoRA. Un panel base
# contra LoRA(λ) con sampling, cada token coloreado por su probabilidad y el
# top-5 del siguiente token. No cambia métricas ni toca test.

# %% [texto] s09-intro

# %% [codigo] s09-panel
# 🎮 El panel completo: edita LAB y vuelve a ejecutar, o usa los controles.
LAB = dict(prompt=PROMPTS[0], lam=1.0, semilla_=0, temperatura=0.7,
           top_p=0.9, max_new=P["max_new"])
comparar(**LAB)

# %% [codigo] s09-panel-widgets
try:
    import ipywidgets as W
    _ancho = W.Layout(width="95%")
    # Prompts para elegir: los tuyos y algunos de validation (test, no).
    # Pares (etiqueta numerada, prompt completo): dos prompts que empiezan
    # igual no se pisan.
    _fuentes = ([("prompts.txt", p) for p in PROMPTS]
                + [("validation", e["prompt"]) for e in DATOS["validation"][:5]])
    _lista = W.Dropdown(options=[(f"{j}. {f} · {p[:55]}", p) for j, (f, p)
                                 in enumerate(_fuentes, 1)],
                        description="elegir", layout=_ancho)
    _texto = W.Textarea(value=LAB["prompt"], description="prompt",
                        layout=W.Layout(width="95%", height="80px"))
    # Elegir de la lista solo copia el texto al cuadro: no genera nada.
    _lista.observe(lambda c: setattr(_texto, "value", c["new"]),
                   names="value")
    display(_lista)
    panel({"prompt": _texto,
           "lam": W.FloatSlider(value=1.0, min=0, max=1.5, step=0.05,
                                description="λ", layout=_ancho),
           "semilla_": W.IntSlider(value=0, min=0, max=99,
                                   description="semilla", layout=_ancho),
           "temperatura": W.FloatSlider(value=0.7, min=0, max=1.5, step=0.05,
                                        description="temperatura",
                                        layout=_ancho),
           "top_p": W.FloatSlider(value=0.9, min=0.1, max=1, step=0.05,
                                  description="top_p", layout=_ancho),
           "max_new": W.IntSlider(value=P["max_new"], min=8,
                                  max=max(P["max_new"], 256), step=8,
                                  description="max_new", layout=_ancho)},
          comparar)
except ImportError:
    print("(sin ipywidgets: edita LAB en la celda de arriba)")

# %% [texto] s09-colores-explica

# %% [codigo] s09-colores
@torch.no_grad()
def respuesta_ids(prompt, lora=True, lam=1.0):
    """Los ids de la respuesta greedy (con su marca de fin, si llega)."""
    x = TOK([formatear(prompt)], return_tensors="pt",
            add_special_tokens=False).to(DEVICE)
    with _sin_adaptador(LM, not lora), escala_lora(lam):
        y = LM.generate(**x, max_new_tokens=P["max_new"],
                        pad_token_id=TOK.pad_token_id)
    return y[0, x["input_ids"].shape[1]:].tolist()


@torch.no_grad()
def logp_tokens(prompt, ids, lora=True, lam=1.0):
    """log p(token | prompt y tokens anteriores) de cada token de `ids`:
    lo mismo que la cross_entropy de §05, token por token."""
    p_ids = TOK(formatear(prompt), add_special_tokens=False)["input_ids"]
    n = len(p_ids)
    x = torch.tensor([p_ids + list(ids)], device=DEVICE)
    with _sin_adaptador(LM, not lora), escala_lora(lam):
        # solo los logits de las posiciones que predicen `ids`: poca memoria
        logits = LM(input_ids=x, logits_to_keep=len(ids) + 1).logits[0, :-1]
    logp = logits.float().log_softmax(-1)
    return logp.gather(1, x[0, n:, None])[:, 0].tolist()


def pintar(ids, probs):
    """HTML: cada token con fondo rojo (p ≈ 0) → amarillo → verde (p ≈ 1)."""
    piezas = []
    for i, p in zip(ids, probs):
        txt = "[fin]" if i in TOK.all_special_ids else TOK.decode([i])
        txt = html.escape(txt).replace("\n", "↵<br>")
        piezas.append(f'<span title="p = {p:.3f}" style="background:hsl('
                      f'{120 * p:.0f},80%,78%);color:#000;border:1px solid '
                      f'#fff;padding:0 1px">{txt}</span>')
    return "".join(piezas)

# %% [codigo] s09-colores-usar
def colorear(prompt, referencia="", lam=1.0):
    """Sin referencia: cada modelo colorea SU respuesta greedy. Con ella:
    los dos colorean la referencia (teacher forcing, como la loss)."""
    n_p = len(TOK(formatear(prompt), add_special_tokens=False)["input_ids"])
    if n_p >= P["max_len"]:            # un texto enorme llenaría la GPU
        print(f"El prompt ocupa {n_p} tokens; el límite es max_len = "
              f"{P['max_len']}. Acórtalo.")
        return
    if referencia:   # como en §05: con su marca de fin y recortada a max_len
        t = tokenizar({"prompt": prompt, "completion": referencia})
        ref_ids = t["ids"][t["n_prompt"]:]
        if t["cortado"]:
            print(f"(la referencia se recortó a max_len = {P['max_len']} "
                  "tokens, como en §05)")
    columnas = {}
    for nombre, lora in [("base", False), (f"LoRA · λ = {lam:g}", True)]:
        ids = ref_ids if referencia else respuesta_ids(prompt, lora, lam)
        if not ids:
            columnas[nombre] = ("(respuesta vacía)", float("nan"))
            continue
        logp = logp_tokens(prompt, ids, lora, lam)
        columnas[nombre] = (pintar(ids, np.exp(logp)), -np.mean(logp))
    que = "la referencia" if referencia else "su propia respuesta"
    cifra = ("loss de §05 en este ejemplo" if referencia
             else "−log p medio de su respuesta")
    try:
        from IPython.display import HTML
        display(HTML(
            f"<div style='color:inherit'>Cada modelo puntúa <b>{que}</b>. "
            "Pasa el ratón por un token para ver su p. <span style='background:"
            "hsl(0,80%,78%);color:#000'>&nbsp;p ≈ 0&nbsp;</span><span style="
            "'background:hsl(60,80%,78%);color:#000'>&nbsp;p ≈ 0.5&nbsp;</span>"
            "<span style='background:hsl(120,80%,78%);color:#000'>&nbsp;p ≈ 1"
            "&nbsp;</span></div><div style='display:flex;gap:8px;flex-wrap:"
            "wrap'>" + "".join(
                f"<div style='flex:1;min-width:220px;background:#f6f6f6;color:"
                f"#111;padding:6px 10px;border-left:5px solid "
                f"{COLOR_MODELO[n.split(' ')[0]]}'><b>{n}</b> · {cifra} "
                f"= {v:.3f} nats<div style='font-family:monospace;line-height:"
                f"1.9;margin-top:4px'>{h}</div></div>"
                for n, (h, v) in columnas.items()) + "</div>"))
    except ImportError:
        for n, (_, v) in columnas.items():
            print(f"{n}: {cifra} = {v:.3f} nats")


# Primero, cada modelo con su propia respuesta a tu primer prompt de prueba.
colorear(PROMPTS[0])
# Luego, los dos ante la respuesta esperada de un ejemplo de validation.
colorear(DATOS["validation"][0]["prompt"], DATOS["validation"][0]["completion"])

# %% [codigo] s09-colores-widgets
try:
    import ipywidgets as W
    panel({"prompt": W.Textarea(value=PROMPTS[0], description="prompt",
                                layout=W.Layout(width="95%", height="70px")),
           "referencia": W.Textarea(value="", description="referencia",
                                    placeholder="vacío: cada modelo colorea su "
                                    "propia respuesta",
                                    layout=W.Layout(width="95%", height="70px")),
           "lam": W.FloatSlider(value=1.0, min=0, max=1.5, step=0.05,
                                description="λ", layout=W.Layout(width="95%"))},
          colorear, boton="Colorear")
except ImportError:
    print("(sin ipywidgets: llama colorear(prompt, referencia) arriba)")

# %% [texto] s09-top5-explica

# %% [codigo] s09-top5
def top5(prompt, prefijo="", lam=1.0):
    """El top-5 del siguiente token, base contra LoRA(λ), en barras.
    candidatos y mostrar_top5 vienen de §03."""
    base = candidatos(prompt, prefijo, lora=False)
    with escala_lora(lam):
        con_lora = candidatos(prompt, prefijo, lora=True)
    corto = prefijo if len(prefijo) <= 40 else "…" + prefijo[-40:]
    mostrar_top5({"base": base, f"LoRA · λ = {lam:g}": con_lora},
                 f"después de «{corto}»" if prefijo
                 else "el primer token de la respuesta")


_ej = DATOS["validation"][0]
top5(_ej["prompt"])                                      # el primer token
top5(_ej["prompt"], prefijo=_ej["completion"].split(" ")[0])   # tras 1 palabra

# %% [codigo] s09-top5-widgets
try:
    import ipywidgets as W
    panel({"prompt": W.Textarea(value=_ej["prompt"], description="prompt",
                                layout=W.Layout(width="95%", height="70px")),
           "prefijo": W.Text(value="", description="prefijo",
                             placeholder="lo que la respuesta ya dice",
                             layout=W.Layout(width="95%")),
           "lam": W.FloatSlider(value=1.0, min=0, max=1.5, step=0.05,
                                description="λ", layout=W.Layout(width="95%"))},
          top5, boton="Ver candidatos")
except ImportError:
    print("(sin ipywidgets: llama top5(prompt, prefijo) arriba)")

# %% [texto] s09-cierre
