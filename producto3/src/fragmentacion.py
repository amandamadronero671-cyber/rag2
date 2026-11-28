"""
Módulo de fragmentación (chunking).
Divide documentos en fragmentos con solapamiento y metadatos de sección.
"""

from __future__ import annotations

from typing import List, Dict, Any
import re


def detectar_seccion(texto: str) -> str:
    """Intenta identificar el encabezado de sección más cercano."""
    patrones = [
        r"^(RESUMEN|ABSTRACT)",
        r"^(\d+\.\s+[A-ZÁÉÍÓÚÑ ]+)",
        r"^(\d+\.\d+\s+[A-ZÁÉÍÓÚÑa-záéíóúñ ]+)",
        r"^(PALABRAS CLAVE|KEYWORDS|REFERENCIAS|BIBLIOGRAFÍA)",
    ]
    for linea in texto.split("\n")[:5]:
        linea = linea.strip()
        for p in patrones:
            m = re.match(p, linea, re.IGNORECASE)
            if m:
                return m.group(1).strip()[:80]
    return "General"


def fragmentar_texto(
    texto: str,
    doc_meta: Dict[str, Any],
    tamano: int = 900,
    solapamiento: int = 150,
) -> List[Dict[str, Any]]:
    """
    Divide el texto en fragmentos de aproximadamente `tamano` caracteres
    con solapamiento. Cada fragmento conserva metadatos del documento.
    """
    if not texto or len(texto) < 50:
        return []

    # Preferir cortes por párrafo
    paragrafos = re.split(r"\n\s*\n", texto)
    fragmentos = []
    buffer = ""
    idx = 0

    for par in paragrafos:
        par = par.strip()
        if not par:
            continue
        if len(buffer) + len(par) + 2 <= tamano:
            buffer = (buffer + "\n\n" + par).strip()
        else:
            if buffer:
                seccion = detectar_seccion(buffer)
                fragmentos.append({
                    "chunk_id": f"{doc_meta['id']}_{idx:04d}",
                    "doc_id": doc_meta["id"],
                    "doc_nombre": doc_meta["nombre"],
                    "doc_tipo": doc_meta["tipo"],
                    "seccion": seccion,
                    "texto": buffer,
                    "n_caracteres": len(buffer),
                })
                idx += 1
                # Solapamiento: conservar final del buffer anterior
                if solapamiento > 0 and len(buffer) > solapamiento:
                    buffer = buffer[-solapamiento:] + "\n\n" + par
                else:
                    buffer = par
            else:
                # Párrafo muy largo: cortar por fuerza
                for i in range(0, len(par), tamano - solapamiento):
                    trozo = par[i : i + tamano]
                    seccion = detectar_seccion(trozo)
                    fragmentos.append({
                        "chunk_id": f"{doc_meta['id']}_{idx:04d}",
                        "doc_id": doc_meta["id"],
                        "doc_nombre": doc_meta["nombre"],
                        "doc_tipo": doc_meta["tipo"],
                        "seccion": seccion,
                        "texto": trozo,
                        "n_caracteres": len(trozo),
                    })
                    idx += 1
                buffer = ""

    if buffer.strip():
        seccion = detectar_seccion(buffer)
        fragmentos.append({
            "chunk_id": f"{doc_meta['id']}_{idx:04d}",
            "doc_id": doc_meta["id"],
            "doc_nombre": doc_meta["nombre"],
            "doc_tipo": doc_meta["tipo"],
            "seccion": seccion,
            "texto": buffer.strip(),
            "n_caracteres": len(buffer.strip()),
        })

    return fragmentos


def fragmentar_corpus(documentos: List[Dict[str, Any]], **kwargs) -> List[Dict[str, Any]]:
    """Fragmenta una lista de documentos extraídos."""
    todos = []
    for doc in documentos:
        chunks = fragmentar_texto(doc["texto"], doc, **kwargs)
        todos.extend(chunks)
    return todos
