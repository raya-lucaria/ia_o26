# §7 · Métricas, explicadas: loss y perplexity solo en el completion, exact
# match normalizado y token F1 (estilo SQuAD), base contra LoRA en
# validation. Las funciones (normalizar, exact_match, token_f1, evaluar,
# METRICAS) vienen de §03; aquí se publican por_ejemplo, barras y VAL_TABLA.

# %% [texto] s07-intro

# %% [texto] s07-loss

# %% [texto] s07-em

# %% [texto] s07-f1

# %% [codigo] s07-funciones
# Las funciones viven en §03 (el benchmark del base las usó).
# Un ejemplo a mano, para ver la diferencia entre las dos:
real = "SELECT name FROM students WHERE age > 20"
pred = "select name from students where age >= 20"
print(f"exact match = {exact_match(pred, real):.0f} · "
      f"token F1 = {token_f1(pred, real):.3f}")

# %% [codigo] s07-evaluar
def por_ejemplo(parte, preds, n=5):
    """Las primeras n respuestas, con su exact match y su F1."""
    ejs = DATOS[parte][:min(n, len(preds["base"]))]
    df = respuestas([e["prompt"] for e in ejs],
                    esperado=[e["completion"] for e in ejs],
                    base=preds["base"][:n], LoRA=preds["LoRA"][:n])
    df["EM base / LoRA"] = [
        f"{exact_match(b, e['completion']):.0f} / "
        f"{exact_match(l, e['completion']):.0f}"
        for b, l, e in zip(preds["base"], preds["LoRA"], ejs)]
    df["F1 base / LoRA"] = [
        f"{token_f1(b, e['completion']):.2f} / "
        f"{token_f1(l, e['completion']):.2f}"
        for b, l, e in zip(preds["base"], preds["LoRA"], ejs)]
    return df

# %% [codigo] s07-barras
def barras(tablas, titulo):
    """Una gráfica por métrica (small multiples). En cada una, un par de
    barras por split: base, antes (gris), y LoRA, después (morado)."""
    partes = list(tablas)
    fig, ejes = plt.subplots(1, len(METRICAS), figsize=(12, 3.4))
    x = np.arange(len(partes))
    for eje, (metrica, sentido) in zip(ejes, METRICAS.items()):
        tope = 1.0                            # el eje y empieza en 0
        for j, modelo in enumerate(["base", "LoRA"]):
            vals = [float(tablas[s].loc[modelo, metrica]) for s in partes]
            altos = [v if np.isfinite(v) else 0.0 for v in vals]
            tope = max(tope, *altos)
            pos = x + (j - 0.5) * 0.38
            eje.bar(pos, altos, 0.36, color=COLOR_MODELO[modelo],
                    label=["base · antes", "LoRA · después"][j])
            for xi, v, a in zip(pos, vals, altos):
                eje.annotate(f"{v:.3g}" if abs(v) < 1e4 else f"{v:.1e}", (xi, a),
                             xytext=(0, 2), textcoords="offset points",
                             ha="center", va="bottom", fontsize=7.5)
        eje.set_xticks(x, partes)
        for rotulo, s in zip(eje.get_xticklabels(), partes):
            rotulo.set_color(COLORES[s])
            rotulo.set_fontweight("bold")
        eje.set_title(f"{metrica}  ({sentido})", fontsize=10)
        eje.set_ylim(0, 1.2 * tope)
        eje.grid(axis="x", visible=False)
    ejes[0].legend(fontsize=8, loc="lower left")
    fig.suptitle(titulo)
    plt.tight_layout()
    plt.show()

# %% [codigo] s07-validation
# El base ya se midió en §03 (BENCH_BASE): aquí solo se evalúa el LoRA, con
# las mismas filas y límites. Si cambiaste alguno, el benchmark ya no vale.
_ahora = {k: P[k] for k in BENCH_CONF}
assert BENCH_CONF == _ahora, (
    f"Cambiaste {BENCH_CONF} → {_ahora} después de §03: vuelve a ejecutar "
    "desde §03 para medir de nuevo el base.")
_tabla, _pred = evaluar("validation", modelos=[("LoRA", True)])
VAL_TABLA = pd.concat([BENCH_BASE, _tabla])          # antes → después
VAL_PRED = {"base": BENCH_PRED["base"], "LoRA": _pred["LoRA"]}
display(VAL_TABLA.round(3))
ANTES_DESPUES = VAL_TABLA
barras({"validation": ANTES_DESPUES},
       "Antes → después en validation: benchmark del base (§03) contra LoRA")
mostrar(por_ejemplo("validation", VAL_PRED))

# %% [texto] s07-lee
