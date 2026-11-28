"""
Módulo de generación de respuestas.
Prioriza modo extractivo (sin API de pago).
Opcionalmente soporta OpenAI-compatible si existe OPENAI_API_KEY en el entorno.
"""

from __future__ import annotations

from typing import List, Dict, Any, Tuple, Optional
import os
import re


# ---------------------------------------------------------------------------
# Plantillas y reglas de respuesta alineadas con el artículo
# ---------------------------------------------------------------------------

REGLAS_SISTEMA = """
Eres el Asistente Inteligente de Investigación Económica y Vial de Nariño.
Respondes ÚNICAMENTE con base en los fragmentos recuperados del corpus.
Reglas obligatorias:
- Responde en español.
- No inventes autores, referencias, estadísticas ni coeficientes.
- No afirmes que H1 fue comprobada.
- No presentes salidas "Pendiente" como resultados definitivos.
- Distingue cifras verificadas de propuestas metodológicas.
- Identifica cifras preliminares (pr) cuando aplique.
- Si el corpus no contiene información suficiente, dilo explícitamente.
- Cita las fuentes (nombre del documento y sección cuando esté disponible).
"""


def _limpiar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


def respuesta_extractiva(
    pregunta: str,
    resultados: List[Tuple[Dict[str, Any], float]],
) -> Dict[str, Any]:
    """
    Genera una respuesta fundamentada sin llamar a un LLM de pago.
    Sintetiza los fragmentos más relevantes y adjunta las fuentes.
    """
    if not resultados:
        return {
            "respuesta": (
                "No encontré información suficiente en el corpus documental para "
                "responder esa pregunta. Puede cargar documentos adicionales "
                "(informes DANE, INVÍAS, Plan de Desarrollo, etc.) en la carpeta corpus/ "
                "y reconstruir el índice."
            ),
            "fuentes": [],
            "modo": "sin_resultados",
        }

    # Construir respuesta a partir de los mejores fragmentos
    partes = []
    fuentes = []
    vistos = set()

    for chunk, score in resultados:
        key = (chunk["doc_nombre"], chunk.get("seccion", ""))
        if key in vistos:
            continue
        vistos.add(key)
        texto = _limpiar(chunk["texto"])
        # Tomar un extracto razonable
        if len(texto) > 600:
            texto = texto[:600] + "…"
        seccion = chunk.get("seccion") or "General"
        partes.append(f"**[{chunk['doc_nombre']} · {seccion}]**\n{texto}")
        fuentes.append({
            "documento": chunk["doc_nombre"],
            "seccion": seccion,
            "score": round(score, 3),
            "chunk_id": chunk["chunk_id"],
            "extracto": texto[:200] + ("…" if len(texto) > 200 else ""),
        })

    respuesta = (
        "Con base en los documentos del corpus, la información más pertinente es:\n\n"
        + "\n\n".join(partes)
        + "\n\n---\n"
        + "_Respuesta generada en modo extractivo (sin modelo generativo externo). "
        "Las cifras y afirmaciones provienen exclusivamente de los fragmentos recuperados._"
    )

    return {
        "respuesta": respuesta,
        "fuentes": fuentes,
        "modo": "extractivo",
    }


def respuesta_con_llm(
    pregunta: str,
    resultados: List[Tuple[Dict[str, Any], float]],
    modelo: str = "gpt-4o-mini",
) -> Optional[Dict[str, Any]]:
    """
    Intenta generar respuesta con API compatible OpenAI (si hay clave).
    Retorna None si no está disponible.
    """
    api_key = os.environ.get("OPENAI_API_KEY") or os.environ.get("GROQ_API_KEY")
    base_url = os.environ.get("OPENAI_BASE_URL")  # para Groq u otros

    if not api_key:
        return None

    try:
        from openai import OpenAI
        client_kwargs = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        client = OpenAI(**client_kwargs)

        contexto = ""
        fuentes = []
        for i, (chunk, score) in enumerate(resultados, 1):
            seccion = chunk.get("seccion") or "General"
            contexto += (
                f"\n[Fragmento {i} | Doc: {chunk['doc_nombre']} | Sección: {seccion}]\n"
                f"{chunk['texto']}\n"
            )
            fuentes.append({
                "documento": chunk["doc_nombre"],
                "seccion": seccion,
                "score": round(score, 3),
                "chunk_id": chunk["chunk_id"],
                "extracto": chunk["texto"][:200] + "…",
            })

        messages = [
            {"role": "system", "content": REGLAS_SISTEMA},
            {
                "role": "user",
                "content": (
                    f"Pregunta: {pregunta}\n\n"
                    f"Fragmentos recuperados del corpus:\n{contexto}\n\n"
                    "Responde de forma clara, precisa y fundamentada. "
                    "Al final indica las fuentes utilizadas."
                ),
            },
        ]

        resp = client.chat.completions.create(
            model=modelo,
            messages=messages,
            temperature=0.2,
            max_tokens=800,
        )
        texto = resp.choices[0].message.content

        return {
            "respuesta": texto,
            "fuentes": fuentes,
            "modo": f"llm:{modelo}",
        }
    except Exception as e:
        return {
            "respuesta": f"[Error al llamar al modelo generativo: {e}]. Se usará modo extractivo.",
            "fuentes": [],
            "modo": "error_llm",
        }


def generar_respuesta(
    pregunta: str,
    resultados: List[Tuple[Dict[str, Any], float]],
    preferir_llm: bool = True,
) -> Dict[str, Any]:
    """
    Punto de entrada: intenta LLM si hay clave; si no, modo extractivo.
    """
    if preferir_llm:
        res_llm = respuesta_con_llm(pregunta, resultados)
        if res_llm and res_llm.get("modo", "").startswith("llm"):
            return res_llm
        if res_llm and res_llm.get("modo") == "error_llm":
            # Caer a extractivo pero avisar
            extractivo = respuesta_extractiva(pregunta, resultados)
            extractivo["respuesta"] = res_llm["respuesta"] + "\n\n" + extractivo["respuesta"]
            return extractivo

    return respuesta_extractiva(pregunta, resultados)
