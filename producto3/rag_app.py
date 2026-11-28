"""
ASISTENTE INTELIGENTE DE INVESTIGACIÓN ECONÓMICA Y VIAL DE NARIÑO
Sistema RAG – Producto 3

Artículo: Estado de la infraestructura vial y crecimiento económico
          del departamento de Nariño, 2015–2025
Autores: Madroñero Muñoz & Muñoz López – Universidad de Nariño
"""

from __future__ import annotations

import sys
from pathlib import Path

# Asegurar imports del paquete src
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

import streamlit as st
import pandas as pd

from src.extraccion import listar_y_extraer, extraer_documento
from src.fragmentacion import fragmentar_corpus
from src.recuperacion import Recuperador
from src.generacion import generar_respuesta

CORPUS_DIR = ROOT / "corpus"
VECTORSTORE_DIR = ROOT / "vectorstore"
CORPUS_DIR.mkdir(exist_ok=True)
VECTORSTORE_DIR.mkdir(exist_ok=True)

# =============================================================================
# CONFIGURACIÓN DE PÁGINA
# =============================================================================
st.set_page_config(
    page_title="Asistente Nariño | RAG Investigación Vial",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

# =============================================================================
# ESTADO DE LA SESIÓN
# =============================================================================
if "historial" not in st.session_state:
    st.session_state.historial = []
if "recuperador" not in st.session_state:
    st.session_state.recuperador = None
if "indice_listo" not in st.session_state:
    st.session_state.indice_listo = False
if "docs_info" not in st.session_state:
    st.session_state.docs_info = []


# =============================================================================
# FUNCIONES DE ÍNDICE
# =============================================================================

def construir_indice(mostrar_progreso: bool = True) -> Recuperador:
    """Extrae, fragmenta e indexa todo el corpus."""
    if mostrar_progreso:
        barra = st.progress(0, text="Extrayendo documentos…")
    docs = listar_y_extraer(CORPUS_DIR)
    st.session_state.docs_info = [
        {"nombre": d["nombre"], "tipo": d["tipo"], "caracteres": d["n_caracteres"]}
        for d in docs
    ]
    if not docs:
        if mostrar_progreso:
            barra.empty()
        st.error("No hay documentos en corpus/. Añada al menos un TXT, PDF o DOCX.")
        return None

    if mostrar_progreso:
        barra.progress(30, text=f"Fragmentando {len(docs)} documento(s)…")
    chunks = fragmentar_corpus(docs, tamano=900, solapamiento=150)

    if mostrar_progreso:
        barra.progress(50, text=f"Generando embeddings de {len(chunks)} fragmentos…")
    rec = Recuperador()
    rec.construir(chunks)

    if mostrar_progreso:
        barra.progress(85, text="Guardando índice vectorial…")
    rec.guardar(VECTORSTORE_DIR)

    if mostrar_progreso:
        barra.progress(100, text="Índice listo")
        barra.empty()

    st.session_state.recuperador = rec
    st.session_state.indice_listo = True
    return rec


def cargar_o_construir() -> Recuperador:
    """Intenta cargar índice existente; si no, construye."""
    if st.session_state.recuperador is not None and st.session_state.indice_listo:
        return st.session_state.recuperador

    rec = Recuperador()
    if rec.cargar(VECTORSTORE_DIR):
        st.session_state.recuperador = rec
        st.session_state.indice_listo = True
        # Actualizar info de docs desde chunks
        nombres = sorted({c["doc_nombre"] for c in rec.chunks})
        st.session_state.docs_info = [
            {"nombre": n, "tipo": "indexado", "caracteres": "—"} for n in nombres
        ]
        return rec

    return construir_indice()


# =============================================================================
# SIDEBAR
# =============================================================================
st.sidebar.title("🧠 Asistente Nariño")
st.sidebar.markdown("**Investigación Económica y Vial**")
st.sidebar.caption("Sistema RAG · Producto 3")
st.sidebar.markdown("---")

# Estado del índice
with st.sidebar.expander("📚 Corpus e índice", expanded=True):
    if st.session_state.docs_info:
        st.write(f"**Documentos:** {len(st.session_state.docs_info)}")
        for d in st.session_state.docs_info:
            st.caption(f"• {d['nombre']} ({d['tipo']})")
    else:
        st.caption("Índice aún no cargado.")

    if st.button("🔄 Reconstruir índice", use_container_width=True):
        with st.spinner("Reconstruyendo…"):
            construir_indice()
        st.success("Índice reconstruido.")
        st.rerun()

# Carga de nuevos documentos
with st.sidebar.expander("➕ Cargar documento"):
    uploaded = st.file_uploader(
        "PDF, DOCX o TXT",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
    )
    if uploaded:
        for f in uploaded:
            destino = CORPUS_DIR / f.name
            destino.write_bytes(f.getvalue())
            st.success(f"Guardado: {f.name}")
        st.info("Pulse **Reconstruir índice** para incorporarlos.")

st.sidebar.markdown("---")
st.sidebar.info(
    "**Limitación del estudio**\n\n"
    "Las series armonizadas 2015–2025 no están cerradas. "
    "El asistente no inventa coeficientes ni afirma que H1 fue comprobada."
)

# Preguntas de ejemplo
st.sidebar.markdown("### Preguntas de ejemplo")
ejemplos = [
    "¿Cuál es el objetivo general de la investigación?",
    "¿Cuál es la hipótesis H1?",
    "¿Qué diferencia existe entre inversión, cobertura y estado vial?",
    "¿Cuántos kilómetros tiene la red vial de Nariño?",
    "¿Qué porcentaje corresponde a la red terciaria?",
    "¿Qué participación tiene Nariño en el PIB nacional?",
    "¿Cuáles son las limitaciones de la información de INVÍAS?",
    "¿Por qué no se estimó el efecto de la infraestructura vial?",
    "¿Qué métodos econométricos contempla el artículo?",
    "¿Por qué no se puede afirmar causalidad?",
    "¿Cuáles son los cuatro lineamientos de política?",
    "¿Qué información se necesita para completar las estimaciones?",
]
for i, ej in enumerate(ejemplos):
    if st.sidebar.button(ej, key=f"ej_{i}", use_container_width=True):
        st.session_state["pregunta_ejemplo"] = ej

# =============================================================================
# CUERPO PRINCIPAL
# =============================================================================
st.title("Asistente Inteligente de Investigación Económica y Vial de Nariño")
st.markdown(
    "Consulte el artículo *Estado de la infraestructura vial y crecimiento económico "
    "del departamento de Nariño, 2015–2025* y los documentos del corpus."
)

# Cargar índice al inicio
with st.spinner("Preparando índice vectorial…"):
    recuperador = cargar_o_construir()

if recuperador is None:
    st.stop()

# Entrada de pregunta
pregunta_default = st.session_state.pop("pregunta_ejemplo", "")
pregunta = st.text_area(
    "Escriba su pregunta",
    value=pregunta_default,
    height=90,
    placeholder="Ej.: ¿Cuántos kilómetros tiene la red vial de Nariño y cómo se distribuye?",
)

col_btn, col_k, col_modo = st.columns([1, 1, 2])
with col_btn:
    consultar = st.button("🔍 Consultar", type="primary", use_container_width=True)
with col_k:
    k_frag = st.selectbox("Fragmentos a recuperar", [3, 5, 7, 10], index=1)
with col_modo:
    preferir_llm = st.checkbox(
        "Usar LLM si hay API key configurada",
        value=False,
        help="Por defecto usa modo extractivo (gratuito). Active si configuró OPENAI_API_KEY o compatible.",
    )

# Ejecutar consulta
if consultar and pregunta.strip():
    with st.spinner("Recuperando fragmentos relevantes…"):
        resultados = recuperador.buscar(pregunta.strip(), k=k_frag)

    with st.spinner("Generando respuesta…"):
        salida = generar_respuesta(pregunta.strip(), resultados, preferir_llm=preferir_llm)

    # Guardar en historial
    st.session_state.historial.insert(0, {
        "pregunta": pregunta.strip(),
        "respuesta": salida["respuesta"],
        "fuentes": salida["fuentes"],
        "modo": salida["modo"],
    })

# Mostrar última respuesta
if st.session_state.historial:
    ultimo = st.session_state.historial[0]

    st.markdown("---")
    st.markdown("### Respuesta")
    st.markdown(ultimo["respuesta"])

    st.caption(f"Modo de generación: `{ultimo['modo']}`")

    if ultimo["fuentes"]:
        st.markdown("### Fuentes documentales")
        for i, f in enumerate(ultimo["fuentes"], 1):
            with st.expander(f"{i}. {f['documento']} · {f['seccion']}  (score: {f['score']})"):
                st.write(f.get("extracto", ""))
                st.caption(f"chunk_id: {f.get('chunk_id', '—')}")

# Historial
if len(st.session_state.historial) > 1:
    st.markdown("---")
    st.markdown("### Historial de consultas")
    for i, h in enumerate(st.session_state.historial[1:], 1):
        with st.expander(f"{i}. {h['pregunta'][:80]}…"):
            st.markdown(h["respuesta"])
            if h["fuentes"]:
                st.caption("Fuentes: " + ", ".join(
                    f"{f['documento']} ({f['seccion']})" for f in h["fuentes"]
                ))

# Pie
st.markdown("---")
st.caption(
    "Asistente construido sobre el artículo de Madroñero Muñoz & Muñoz López (2026) · "
    "Universidad de Nariño · Producto 3 RAG · "
    "Respuestas fundamentadas en el corpus. No se inventan datos ni se afirma que H1 fue comprobada."
)
