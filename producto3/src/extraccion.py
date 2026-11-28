"""
Módulo de extracción documental.
Soporta TXT, PDF y DOCX. Conserva metadatos básicos.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Dict, Any
import hashlib


def extraer_texto_txt(ruta: Path) -> str:
    return ruta.read_text(encoding="utf-8", errors="ignore")


def extraer_texto_pdf(ruta: Path) -> str:
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(ruta))
        partes = []
        for i, page in enumerate(reader.pages):
            texto = page.extract_text() or ""
            if texto.strip():
                partes.append(f"[Página {i+1}]\n{texto}")
        return "\n\n".join(partes)
    except Exception as e:
        return f"[Error al leer PDF {ruta.name}: {e}]"


def extraer_texto_docx(ruta: Path) -> str:
    try:
        from docx import Document
        doc = Document(str(ruta))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except Exception as e:
        return f"[Error al leer DOCX {ruta.name}: {e}]"


def extraer_documento(ruta: Path) -> Dict[str, Any]:
    """
    Extrae texto y metadatos de un archivo.
    Retorna dict con: id, nombre, ruta, tipo, texto, n_caracteres.
    """
    ruta = Path(ruta)
    sufijo = ruta.suffix.lower()

    if sufijo == ".txt":
        texto = extraer_texto_txt(ruta)
        tipo = "txt"
    elif sufijo == ".pdf":
        texto = extraer_texto_pdf(ruta)
        tipo = "pdf"
    elif sufijo in {".docx", ".doc"}:
        texto = extraer_texto_docx(ruta)
        tipo = "docx"
    else:
        texto = ""
        tipo = "desconocido"

    doc_id = hashlib.md5(f"{ruta.name}:{len(texto)}".encode()).hexdigest()[:12]

    return {
        "id": doc_id,
        "nombre": ruta.name,
        "ruta": str(ruta),
        "tipo": tipo,
        "texto": texto,
        "n_caracteres": len(texto),
    }


def listar_y_extraer(carpeta: Path) -> List[Dict[str, Any]]:
    """Recorre corpus/ y extrae todos los documentos soportados."""
    carpeta = Path(carpeta)
    documentos = []
    extensiones = {".txt", ".pdf", ".docx"}
    for ruta in sorted(carpeta.rglob("*")):
        if ruta.is_file() and ruta.suffix.lower() in extensiones:
            doc = extraer_documento(ruta)
            if doc["n_caracteres"] > 50:
                documentos.append(doc)
    return documentos
