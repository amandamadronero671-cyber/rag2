# ASISTENTE INTELIGENTE DE INVESTIGACIÓN ECONÓMICA Y VIAL DE NARIÑO

**Producto 3 – Sistema RAG sobre el corpus documental**

Artículo fuente:  
Madroñero Muñoz, A. L., & Muñoz López, J. A. (2026).  
*Estado de la infraestructura vial y crecimiento económico del departamento de Nariño, 2015–2025*.  
Universidad de Nariño – Programa de Economía.

---

## ¿Qué es?

Un asistente de inteligencia artificial especializado que responde preguntas sobre el artículo de investigación y los documentos que se incorporen al corpus, usando arquitectura **RAG** (Retrieval-Augmented Generation).

---

## Características

- Carga de documentos **TXT, PDF y DOCX**
- Extracción de texto y metadatos
- Fragmentación con detección de secciones
- Embeddings locales (sentence-transformers, multilingüe)
- Base vectorial **FAISS** (gratuita, local)
- Recuperación semántica de fragmentos relevantes
- Generación de respuestas:
  - **Modo extractivo** (por defecto, sin API de pago)
  - **Modo LLM** opcional (si se configura `OPENAI_API_KEY` o compatible)
- Citas de fuentes y secciones
- Interfaz Streamlit con historial y carga de documentos

---

## Cómo ejecutar

```bash
cd producto3
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run rag_app.py
```

La primera ejecución descargará el modelo de embeddings (~120 MB) y construirá el índice a partir del artículo incluido en `corpus/`.

---

## Corpus incluido

| Documento | Descripción |
|-----------|-------------|
| `corpus/articulo_narino_2015_2025.txt` | Artículo completo (secciones en español) |

Puede añadir informes DANE, INVÍAS, Plan de Desarrollo 2024–2027, artículos citados, etc. en la carpeta `corpus/` (o desde la interfaz) y pulsar **Reconstruir índice**.

---

## Preguntas de ejemplo

- ¿Cuál es el objetivo general de la investigación?
- ¿Cuál es la hipótesis H1?
- ¿Qué diferencia existe entre inversión, cobertura y estado vial?
- ¿Cuántos kilómetros tiene la red vial de Nariño?
- ¿Qué porcentaje corresponde a la red terciaria?
- ¿Qué participación tiene Nariño en el PIB nacional?
- ¿Cuáles son las limitaciones de la información de INVÍAS?
- ¿Por qué no se estimó el efecto de la infraestructura vial?
- ¿Qué métodos econométricos contempla el artículo?
- ¿Por qué no se puede afirmar causalidad?
- ¿Cuáles son los cuatro lineamientos de política?
- ¿Qué información se necesita para completar las estimaciones?

---

## Reglas de respuesta (respetadas por el sistema)

- Responde en español
- Se basa solo en documentos recuperados
- Muestra referencias documentales
- Diferencia resultados verificados de propuestas metodológicas
- Identifica cifras preliminares
- **No inventa** autores, referencias ni estadísticas
- **No afirma** que H1 fue comprobada
- **No presenta** salidas pendientes como resultados definitivos
- Reconoce cuando el corpus no contiene información suficiente

---

## Modo LLM opcional (sin claves en el código)

```bash
export OPENAI_API_KEY="su-clave"
# o para Groq / otros compatibles:
export OPENAI_API_KEY="su-clave"
export OPENAI_BASE_URL="https://api.groq.com/openai/v1"
```

Si no hay clave, el sistema usa **modo extractivo** (gratuito y local).

---

## Estructura

```
producto3/
├── rag_app.py              # Interfaz Streamlit
├── requirements.txt
├── README.md
├── corpus/                 # Documentos fuente
├── vectorstore/            # Índice FAISS + metadatos
└── src/
    ├── extraccion.py
    ├── fragmentacion.py
    ├── recuperacion.py
    └── generacion.py
```

---

## Limitación fundamental del estudio

Las series armonizadas de estado vial y PIB real departamental 2015–2025 **no están cerradas**.  
El asistente **no inventa** coeficientes ni afirma que se haya estimado el efecto de las vías.

---

Equipo interdisciplinario de reproducción científica · Noviembre 2026
