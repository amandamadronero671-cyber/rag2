"""
Módulo de recuperación semántica.
Usa sentence-transformers + FAISS (todo local y gratuito).
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import json
import numpy as np

VECTORSTORE_DIR = Path(__file__).resolve().parent.parent / "vectorstore"


class Recuperador:
    """
    Índice vectorial local con FAISS + embeddings de sentence-transformers.
    Modelo por defecto: paraphrase-multilingual-MiniLM-L12-v2 (soporta español).
    """

    def __init__(self, modelo: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"):
        self.modelo_nombre = modelo
        self.model = None
        self.index = None
        self.chunks: List[Dict[str, Any]] = []
        self.dim = None

    def _cargar_modelo(self):
        if self.model is None:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer(self.modelo_nombre)

    def construir(self, chunks: List[Dict[str, Any]]) -> None:
        """Construye el índice FAISS a partir de los fragmentos."""
        if not chunks:
            raise ValueError("No hay fragmentos para indexar.")
        self._cargar_modelo()
        self.chunks = chunks
        textos = [c["texto"] for c in chunks]
        embeddings = self.model.encode(textos, show_progress_bar=False, convert_to_numpy=True)
        embeddings = np.asarray(embeddings, dtype=np.float32)
        self.dim = embeddings.shape[1]

        import faiss
        self.index = faiss.IndexFlatIP(self.dim)  # producto interno (cosine si normalizamos)
        faiss.normalize_L2(embeddings)
        self.index.add(embeddings)

    def guardar(self, carpeta: Optional[Path] = None) -> Path:
        """Persiste índice y metadatos."""
        carpeta = Path(carpeta or VECTORSTORE_DIR)
        carpeta.mkdir(parents=True, exist_ok=True)

        import faiss
        faiss.write_index(self.index, str(carpeta / "faiss.index"))
        with open(carpeta / "chunks.json", "w", encoding="utf-8") as f:
            json.dump(self.chunks, f, ensure_ascii=False, indent=1)
        meta = {"modelo": self.modelo_nombre, "dim": self.dim, "n_chunks": len(self.chunks)}
        with open(carpeta / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=1)
        return carpeta

    def cargar(self, carpeta: Optional[Path] = None) -> bool:
        """Carga índice existente. Retorna True si tuvo éxito."""
        carpeta = Path(carpeta or VECTORSTORE_DIR)
        idx_path = carpeta / "faiss.index"
        chunks_path = carpeta / "chunks.json"
        meta_path = carpeta / "meta.json"
        if not (idx_path.exists() and chunks_path.exists()):
            return False

        import faiss
        self.index = faiss.read_index(str(idx_path))
        with open(chunks_path, encoding="utf-8") as f:
            self.chunks = json.load(f)
        if meta_path.exists():
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
            self.modelo_nombre = meta.get("modelo", self.modelo_nombre)
            self.dim = meta.get("dim")
        self._cargar_modelo()
        return True

    def buscar(self, consulta: str, k: int = 5) -> List[Tuple[Dict[str, Any], float]]:
        """
        Recupera los k fragmentos más relevantes.
        Retorna lista de (chunk, score).
        """
        if self.index is None or not self.chunks:
            return []
        self._cargar_modelo()
        import faiss
        q_emb = self.model.encode([consulta], convert_to_numpy=True).astype(np.float32)
        faiss.normalize_L2(q_emb)
        scores, indices = self.index.search(q_emb, min(k, len(self.chunks)))
        resultados = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            resultados.append((self.chunks[idx], float(score)))
        return resultados
