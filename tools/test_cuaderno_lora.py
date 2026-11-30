"""El notebook 03 «Fine-tuning de imágenes con LoRA: tu dataset» sale de su
generador y está sano.

course/10_deep_learning/_assets/03_finetuning_lora.ipynb sale de
tools/gen_cuaderno_lora.py (envoltorio del generador del notebook 02) a
partir de las fuentes sNN_* en tools/cuadernos_dl/03_finetuning_lora/. Las
reglas del formato (claves, guiones, `--integrar`) ya las prueba
test_cuaderno_entender_red.py sobre el mismo código; aquí se comprueba lo
propio del 03:

- el envoltorio no toca los globales del generador del 02 (corren en la
  misma sesión de pytest);
- el notebook generado abre como JSON, su primera celda trae el badge con
  la URL del 03, no queda «NOTA PARA SOL» y cada sección NN ≥ 1 abre su
  primera celda de texto con «## NN ·»;
- el notebook comiteado, si existe, tiene las mismas celdas que el
  generador (ignorando salidas) y pesa menos de 11 MB;
- las celdas de código caben (≤ 60 líneas, ≤ 88 columnas), salvo la copia
  literal de `revisar_zip`;
- cada panel de ipywidgets va dentro de `try: import ipywidgets`, y cada
  «🎮 Pruébalo» corre una llamada por defecto sin widgets (el humo no hace
  clic);
- el benchmark del base (§03) y el laboratorio (§09) no tocan test: test
  se mira una sola vez, en §08;
- hay celdas «📝 Anota» en §03, §05 y §08, y §07 muestra el benchmark
  `BENCH_BASE` como antes → después.

Mientras falte alguna sección s00…s09, las pruebas sobre las fuentes reales
se saltan con un mensaje que dice cuáles faltan.
"""
import json
from pathlib import Path

import pytest

import gen_cuaderno_entender_red as gen02
import gen_cuaderno_lora as gen

NB = gen.DESTINO
SECCIONES = range(10)
TOPE = 11 * 1024 * 1024  # mismo tope que el notebook 02; el del repo es 12 MB


def faltantes(base=gen.FUENTES):
    """Las secciones NN sin su par sNN_*.py + sNN_*.texto.md."""
    base = Path(base)
    return [f"s{nn:02d}" for nn in SECCIONES
            if not list(base.glob(f"s{nn:02d}_*.py"))
            or not list(base.glob(f"s{nn:02d}_*.texto.md"))]


@pytest.fixture(scope="module")
def generado(tmp_path_factory):
    faltan = faltantes()
    if faltan:
        pytest.skip("faltan secciones: " + ", ".join(faltan))
    ruta = tmp_path_factory.mktemp("nb03") / "03.ipynb"
    assert gen.main(["--salida", str(ruta)]) == 0   # sin --borrador
    return json.loads(ruta.read_text(encoding="utf-8"))


def test_envoltorio_no_toca_el_generador_del_02():
    assert gen02.FUENTES.name == "02_entender_una_red"
    assert "02_entender_una_red.ipynb" in gen02.BADGE
    assert gen.FUENTES.name == "03_finetuning_lora"
    assert gen.RUTA_NB == "course/10_deep_learning/_assets/03_finetuning_lora.ipynb"
    assert gen.URL_COLAB.endswith(gen.RUTA_NB)
    assert gen.URL_COLAB in gen.BADGE


def test_primera_celda_trae_la_url_del_03(generado):
    primera = generado["cells"][0]
    assert primera["cell_type"] == "markdown"
    texto = gen.fuente(primera)
    assert gen.URL_COLAB in texto
    assert "02_entender_una_red" not in texto


def test_metadata_gpu(generado):
    assert generado["metadata"]["accelerator"] == "GPU"
    assert generado["metadata"]["colab"]["gpuType"] == "T4"


def test_sin_nota_para_sol(generado):
    for celda in generado["cells"]:
        assert gen.g.NOTA not in gen.fuente(celda), celda["metadata"]["id"]


def test_cada_seccion_abre_con_su_encabezado(generado):
    primeras = {}
    for celda in generado["cells"]:
        if celda["cell_type"] != "markdown":
            continue
        nn = int(celda["metadata"]["id"][1:3])
        primeras.setdefault(nn, gen.fuente(celda))
    for nn in SECCIONES:
        if nn == 0:
            continue                           # la portada lleva «# Notebook 3»
        assert nn in primeras, f"s{nn:02d} no tiene celda de texto"
        primera_linea = primeras[nn].lstrip().split("\n")[0]
        assert primera_linea.startswith(f"## {nn:02d} · "), (
            f"s{nn:02d} abre con {primera_linea!r}, no con «## {nn:02d} · …»")


def test_comiteado_igual_al_generador(generado):
    if not NB.exists():
        pytest.skip(f"no existe {gen.RUTA_NB}: corre el generador")
    comiteado = json.loads(NB.read_text(encoding="utf-8"))
    a = [(c["cell_type"], c["metadata"]["id"], gen.fuente(c))
         for c in generado["cells"]]
    b = [(c["cell_type"], c["metadata"].get("id"), gen.fuente(c))
         for c in comiteado["cells"]]
    assert a == b, "el .ipynb no es el que arma el generador hoy"


def test_tamano_menor_11mb():
    if not NB.exists():
        pytest.skip(f"no existe {gen.RUTA_NB}")
    assert NB.stat().st_size <= TOPE, (
        f"{gen.RUTA_NB} pesa {NB.stat().st_size / 2**20:.1f} MB (> 11 MB)")


# La copia literal de la página de la tarea: sus líneas son las de la página.
LARGAS_A_PROPOSITO = {"s02-revisar-funcion"}


def _codigo(generado):
    return [(c["metadata"]["id"], gen.fuente(c)) for c in generado["cells"]
            if c["cell_type"] == "code"]


def test_celdas_de_codigo_caben(generado):
    for clave, texto in _codigo(generado):
        if clave in LARGAS_A_PROPOSITO:
            continue
        lineas = texto.split("\n")
        assert len(lineas) <= 60, f"{clave}: {len(lineas)} líneas (> 60)"
        ancho = max(len(l) for l in lineas)
        assert ancho <= 88, f"{clave}: una línea de {ancho} columnas (> 88)"


def test_widgets_opcionales_y_pruebalo_corre_solo(generado):
    codigo = dict(_codigo(generado))
    con_widgets = [c for c, t in codigo.items() if "ipywidgets" in t
                   and c != "s03-pruebalo"]       # panel() importa al clic
    assert con_widgets, "no hay ningún panel de ipywidgets"
    for clave in con_widgets:
        assert "try:\n    import ipywidgets as W" in codigo[clave], clave
        assert "except ImportError:" in codigo[clave], clave
        assert "interact(" not in codigo[clave], (
            f"{clave}: interact genera en cada movimiento; usa botón")
        # La celda sin widgets que va justo antes corre la llamada por defecto.
        previa = clave.removesuffix("-panel")
        assert previa in codigo and "MI_" in codigo[previa], clave
    for nn in (3, 6, 9):
        assert any(c.startswith(f"s{nn:02d}-") for c in con_widgets), (
            f"s{nn:02d} no tiene panel")


def test_benchmark_y_laboratorio_no_tocan_test(generado):
    for clave, texto in _codigo(generado):
        if clave.startswith(("s03-", "s09-")):
            for prohibido in ('"test"', "TEST", "GEN_TEST", "OLVIDO_TEST"):
                assert prohibido not in texto, f"{clave} usa {prohibido}"


def test_anota_y_benchmark(generado):
    textos = {c["metadata"]["id"]: gen.fuente(c) for c in generado["cells"]}
    for nn in (3, 5, 8):
        assert any(k.startswith(f"s{nn:02d}-") and "📝 Anota" in t
                   for k, t in textos.items()), f"s{nn:02d} sin «📝 Anota»"
    assert "BENCH_BASE = {" in textos["s03-bench"]
    assert "BENCH_BASE" in textos["s07-barras"]
