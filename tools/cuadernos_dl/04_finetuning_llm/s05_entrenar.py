# §5 · Entrenar un LoRA r = 8 con la loss solo en los tokens del completion.
# Usa tokenizar, TOKS, lote, perdida_suma, perdida_val (de §03). Publica
# programa, entrenar, HIST y curvas. Deja LM con el adaptador entrenado.

# %% [texto] s05-intro

# %% [codigo] s05-tokenizar
from transformers import get_cosine_schedule_with_warmup

# tokenizar() y TOKS vienen de §03. El resumen de test espera a §08: aquí
# todavía puedes cambiar max_len (y volver a ejecutar desde §03).
display(pd.DataFrame({k: RESUMEN[k] for k in ["train", "validation"]}).T)
assert TOKS["train"], "ningún ejemplo de train cabe en max_len: acorta prompts"

# %% [texto] s05-mascara-explica

# %% [codigo] s05-mascara
def ver_mascara(t, antes=40, despues=60):
    """El ejemplo token por token: gris = prompt (label -100, no cuenta en la
    loss), verde = completion (sí cuenta)."""
    i0 = max(0, t["n_prompt"] - antes)
    piezas = [] if i0 == 0 else ["… "]
    for i, l in zip(t["ids"][i0:t["n_prompt"] + despues],
                    t["labels"][i0:t["n_prompt"] + despues]):
        txt = html.escape(TOK.decode([i])).replace("\n", "↵")
        fondo = "#dddddd" if l == -100 else "#a8e6b4"
        piezas.append(f'<span style="background:{fondo};color:#000;'
                      f'border:1px solid #fff;padding:0 1px">{txt}</span>')
    try:
        from IPython.display import HTML
        display(HTML("<div style='font-family:monospace;line-height:1.9'>"
                     + "".join(piezas) + "</div>"))
    except ImportError:
        pass
    n = t["n_prompt"]
    filas = [{"posición": j, "token": repr(TOK.decode([t["ids"][j]])),
              "id": t["ids"][j], "label": t["labels"][j],
              "¿cuenta en la loss?": "sí" if t["labels"][j] != -100 else "no"}
             for j in range(max(0, n - 4), min(len(t["ids"]), n + 4))]
    display(pd.DataFrame(filas).set_index("posición"))
    print(f"{len(t['ids'])} tokens: {n} de prompt (no cuentan) y "
          f"{len(t['ids']) - n} de completion (sí cuentan)")


ver_mascara(TOKS["train"][0])

# %% [texto] s05-entrenar-explica

# %% [codigo] s05-entrenar
WARMUP = max(1, round(0.05 * P["pasos"]))   # el 5 % de los pasos


def programa(opt):
    """El schedule del learning rate: sube lineal durante WARMUP pasos y
    luego baja en coseno hasta 0 en el último paso."""
    return get_cosine_schedule_with_warmup(
        opt, num_warmup_steps=WARMUP, num_training_steps=P["pasos"])


def _preparar():
    """Adaptador nuevo, checkpointing, AdamW, cosine con warmup, GradScaler."""
    lora_nuevo()
    liberar()
    if CUDA:
        torch.cuda.reset_peak_memory_stats()
    LM.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False})
    LM.enable_input_require_grads()
    LM.config.use_cache = False           # el caché no sirve al entrenar
    entrenables = [p for p in LM.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(entrenables, lr=P["lr"], weight_decay=0.0)
    sched = programa(opt)
    return entrenables, opt, sched, torch.amp.GradScaler("cuda", enabled=AMP)


def _batches(semilla_=0):
    """Batches de train sin fin: cada época, un orden nuevo (y fijo)."""
    g, train = np.random.default_rng(semilla_), TOKS["train"]
    n = min(P["batch"], len(train))
    while True:
        orden = g.permutation(len(train))
        for i in range(0, len(orden) - n + 1, n):     # batches completos
            yield lote([train[j] for j in orden[i:i + n]])

# %% [codigo] s05-bucle
_DESBORDE = ("paso {}: {} (inf/NaN). Me detengo en vez de contar "
             "un paso que no actualizó nada. Baja P['lr'] (p. ej. 1e-4) o "
             "P['max_len'] y vuelve a correr §05.")


def entrenar():
    """Un LoRA desde cero. Devuelve el historial de loss train/validation."""
    semilla(0)
    entrenables, opt, sched, escalador = _preparar()
    hist = {"train": [], "validation": [(0, perdida_val())], "seg": []}
    fuente, paso, intentos = _batches(), 0, 0
    LM.train()
    while paso < P["pasos"] and intentos < 2 * P["pasos"]:
        intentos += 1
        t0 = time.perf_counter()
        lotes = [next(fuente) for _ in range(P["acum"])]
        n_tok = sum((b["labels"][:, 1:] != -100).sum() for b in lotes)
        opt.zero_grad(set_to_none=True)
        total = 0.0
        for b in lotes:                   # acumula acum gradientes
            with torch.autocast("cuda", dtype=torch.float16, enabled=AMP):
                s, _ = perdida_suma(b)
            perdida = s / n_tok           # media sobre TODOS los tokens del paso
            if not torch.isfinite(perdida):
                raise FloatingPointError(_DESBORDE.format(paso + 1,
                                                        "la loss no es finita"))
            escalador.scale(perdida).backward()
            total += perdida.item()
        escalador.unscale_(opt)
        norma = torch.nn.utils.clip_grad_norm_(entrenables, 1.0)
        if not AMP and not torch.isfinite(norma):   # fp32: nada que reescalar
            raise FloatingPointError(_DESBORDE.format(paso + 1,
                                                    "el gradiente no es finito"))
        escala_previa = escalador.get_scale()
        escalador.step(opt)
        escalador.update()
        if AMP and escalador.get_scale() == 0:      # ya no hay a dónde bajar
            raise FloatingPointError(_DESBORDE.format(paso + 1,
                                                    "la escala llegó a 0"))
        if escalador.get_scale() < escala_previa:   # inf/NaN: paso saltado
            continue
        paso += 1
        sched.step()
        if CUDA:
            torch.cuda.synchronize()
        hist["seg"].append(time.perf_counter() - t0)
        hist["train"].append((paso, total))
        if paso % P["val_cada"] == 0 or paso == P["pasos"]:
            hist["validation"].append((paso, perdida_val()))
    if paso < P["pasos"]:
        print(f"¡Ojo! solo {paso} pasos válidos de {P['pasos']} (inf/NaN)")
    if hist["validation"][-1][0] != paso:  # que la curva cierre en el final
        hist["validation"].append((paso, perdida_val()))
    LM.eval()
    LM.config.use_cache = True            # para generar rápido
    return hist

# %% [texto] s05-receta-explica

# %% [codigo] s05-receta
# La receta de esta corrida, leída de P y de la configuración: nada a mano.
_ejemplos = P["batch"] * P["acum"]
RECETA = pd.DataFrame([
    ("optimizer", "AdamW, weight_decay = 0",
     "Ajusta el paso de cada parámetro con sus momentos; el adaptador es "
     "chico y no se regulariza con weight decay."),
    ("learning rate", f"{P['lr']:g}",
     "LoRA aguanta un lr mayor que el fine-tuning completo: entrena pocas "
     "matrices que parten de ΔW = 0."),
    ("warmup", f"{WARMUP} pasos (5 %)",
     "Al inicio, los momentos de Adam son ruidosos: el lr sube poco a poco."),
    ("schedule", f"coseno hasta 0 en el paso {P['pasos']}",
     "Pasos grandes al principio y pequeños al final, para asentar."),
    ("pasos", f"{P['pasos']}", "Actualizaciones del adaptador."),
    ("ejemplos por paso", f"batch {P['batch']} × acum {P['acum']} = {_ejemplos}",
     "batch cabe en memoria; acum suma gradientes para un paso más estable."),
    ("épocas (aprox.)", f"{P['pasos'] * _ejemplos / len(TOKS['train']):.1f}",
     "Cuántas veces ve el modelo cada ejemplo de train."),
    ("rango y escala", f"r = {P['rango']}, α = {P['alfa']} "
     f"(α/r = {P['alfa'] / P['rango']:g})",
     "r limita las direcciones de ΔW; α/r fija cuánto pesa (§04)."),
    ("dónde", ", ".join(P["modulos"]), "Las lineales que llevan LoRA (§04)."),
    ("LoRA dropout", f"{CONFIG_LORA.lora_dropout:g}",
     "Apaga al azar parte de la entrada a la rama LoRA: regulariza."),
    ("precisión", f"{str(DTYPE).replace('torch.', '')}, AMP = {AMP}",
     "fp32 si cabe; fp16 con GradScaler en el modo largo (§01)."),
    ("gradient clipping", "norma ≤ 1.0",
     "Recorta un gradiente enorme antes de que desestabilice un paso."),
    ("max_len", f"{P['max_len']} tokens", "Más largo, más memoria por ejemplo."),
], columns=["ingrediente", "valor", "por qué"]).set_index("ingrediente")
mostrar(RECETA)

# %% [codigo] s05-schedule
# El lr de cada paso, sacado del MISMO programa() que usará entrenar(), con
# un optimizador de juguete (un parámetro que no aprende nada).
_opt = torch.optim.AdamW([torch.zeros(1, requires_grad=True)], lr=P["lr"])
_sched, LRS = programa(_opt), []
for _ in range(P["pasos"]):
    LRS.append(_sched.get_last_lr()[0])   # el lr con que se da este paso
    _opt.step()
    _sched.step()
fig, eje = plt.subplots(figsize=(8, 3.2))
pasos_lr = np.arange(1, P["pasos"] + 1)
eje.plot(pasos_lr, LRS, color="black", lw=2)
eje.axvspan(0.5, WARMUP + 1, color=COLORES["validation"], alpha=0.15)
eje.text(WARMUP + 1, max(LRS) * 0.5, "  ← warmup", fontsize=9)
eje.text(P["pasos"] * 0.6, max(LRS) * 0.75, "coseno →", fontsize=9)
eje.set(xlabel="paso", ylabel="learning rate", ylim=(0, max(LRS) * 1.12),
        title=f"Schedule del learning rate: pico {max(LRS):g} en el paso "
              f"{pasos_lr[int(np.argmax(LRS))]}; llega a 0 tras el último")
plt.tight_layout()
plt.show()

# %% [codigo] s05-correr
inicio = time.perf_counter()
HIST = entrenar()
seg = HIST["seg"][3:] or HIST["seg"]
print(f"✓ {len(HIST['train'])} pasos en {time.perf_counter() - inicio:.0f} s "
      f"({np.mean(seg):.2f} s/paso)")
print(f"loss de validation: {HIST['validation'][0][1]:.3f} (base) → "
      f"{HIST['validation'][-1][1]:.3f} (LoRA)")
if CUDA:
    print(f"memoria pico de la GPU: {torch.cuda.max_memory_allocated() / 1e9:.1f} GB")

# %% [codigo] s05-curvas
def curvas(hist, titulo="Curvas de train y validation", eje=None):
    """Train delgada y tenue (un batch por punto); validation gruesa, con su
    primer punto (el base, B = 0) y el último rotulados. Con `eje`, dibuja
    ahí y no muestra (así §08 le agrega el test)."""
    solo = eje is None
    if solo:
        _, eje = plt.subplots(figsize=(8, 3.8))
    eje.plot(*zip(*hist["train"]), color=COLORES["train"], lw=0.8,
             alpha=0.5, label="train (el batch de cada paso)")
    eje.plot(*zip(*hist["validation"]), color=COLORES["validation"], lw=2.5,
             marker="o", ms=4, label=f"validation ({P['n_val_loss']} filas, "
             f"cada {P['val_cada']} pasos)")
    (x0, y0), (x1, y1) = hist["validation"][0], hist["validation"][-1]
    for x, y, rotulo in [(x0, y0, "base"), (x1, y1, "LoRA")]:
        if np.isfinite(y):
            eje.annotate(f"{rotulo}: {y:.3f}", (x, y), xytext=(0, 9),
                         textcoords="offset points", ha="center", fontsize=9,
                         color=COLORES["validation"], weight="bold")
    eje.set(xlabel="paso (actualizaciones del adaptador)",
            ylabel="loss por token (nats) · ↓ mejor", title=titulo)
    eje.margins(y=0.15)
    eje.legend(loc="upper right")
    if solo:
        plt.tight_layout()
        plt.show()
    return eje


curvas(HIST, "Curvas de train y validation · loss solo en el completion")

# %% [texto] s05-lee

# %% [texto] s05-anota
