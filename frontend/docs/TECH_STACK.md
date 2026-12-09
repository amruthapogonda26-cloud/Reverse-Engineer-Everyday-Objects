# Technology Stack — Reverse Engineer Everyday Objects

**Document Status:** Phase 1 — Requirement Analysis and Planning  
**Project Type:** B.Tech Mini-Project  
**Version:** 1.1 (Updated for Interactive 3D Model Viewer Extension)

---

## 1. Stack Overview

| Layer | Selected Technology | Role in Application |
| :--- | :--- | :--- |
| **Programming Language** | Python (3.11+) | Core application logic, AI orchestration, schema validation, and ORM integration |
| **Web Frontend / UI** | Streamlit | Interactive dashboard, file upload, component explorer, step navigation, Q&A, and state management |
| **3D Model Format** | GLB / glTF 2.0 | Standard lightweight 3D asset format for ready-made models, future matched models, and future AI-generated meshes |
| **3D Browser Rendering** | Embedded WebGL Viewer (`<model-viewer>` or Three.js via Streamlit component) | Interactive client-side 3D rendering inside Streamlit (rotate, zoom, multi-angle views, and future mesh/hotspot clicking) |
| **Image Processing** | Pillow (PIL) | Image validation, format normalization, thumbnailing, and safe resizing prior to AI analysis |
| **AI / Vision Engine** | Vision-Capable LLM API | Multimodal identification of objects, visible vs. inferred component breakdown, material estimation, and Ask AI Q&A |
| **AI Output Contract** | Structured JSON Output (validated with Pydantic / JSON Schema) | Enforces deterministic fields (`visibility`, `confidence`, `working_steps`, `materials`, optional 3D node refs) |
| **Relational Database** | PostgreSQL | Persistent storage for analysis sessions, component records, working steps, Q&A logs, and 3D model references |
| **ORM / Data Access** | SQLAlchemy | Pythonic schema modeling, database session management, and CRUD queries |
| **Version Control** | Git & GitHub | Source tracking, branching across development phases, and documentation management |

---

## 2. Detailed Justification by Layer

### 2.1 Python & Streamlit (Frontend & Orchestration)
- **Why Python:** Ecosystem strength across AI SDKs, Pillow image processing, Pydantic validation, and SQLAlchemy.
- **Why Streamlit:** Enables rapid, clean educational dashboard construction in pure Python without maintaining a separate React/Node backend, while supporting rich session state (`st.session_state`) for `Previous`/`Next` step navigation, selected component state, and side-by-side layouts (`st.columns`).

### 2.2 Interactive 3D Visualization Layer (New Requirement)
Extending the dashboard with an interactive 3D model viewer introduces three focused technology requirements on the frontend without altering the core backend stack:

1. **GLB / glTF 2.0 Asset Format:**
   - Binary `.glb` files bundle geometry, textures, and PBR materials into a single compact file ideal for web delivery.
   - `.gltf`/`.glb` preserves named scene-graph nodes and hierarchy, which is essential for the planned evolution toward clicking individual 3D parts to inspect them in the Component Explorer.
2. **Embedded WebGL Component in Streamlit:**
   - Native Streamlit widgets do not include an interactive 3D mesh viewport. The frontend will embed a client-side WebGL renderer (using `streamlit.components.v1.html` or a lightweight custom component wrapping `<model-viewer>` or Three.js).
   - **Initial Capabilities (Phase 2):** Orbit rotation, zoom in/out, multi-angle camera inspection/presets, and responsive sizing alongside the uploaded photograph.
   - **Future Interaction Hook:** Three.js / `<model-viewer>` hotspot or mesh-raycasting events can emit a selected `component_id` or `node_name` back into Streamlit session state to synchronize 3D clicks with the Component Explorer.
3. **Decoupled Model-Source Abstraction:**
   - The frontend will accept a normalized model descriptor (e.g., `source_type`: `placeholder_demo`, `matched_library`, or `ai_generated`, plus `asset_uri` and `disclaimer_text`) rather than hardcoding a single static file path.
   - This ensures that switching from Phase 2 demo `.glb` files to a curated object-matching library or an external AI image-to-3D generation API in later stages requires minimal UI changes.

### 2.3 Vision-Capable LLM API & Structured JSON
- A multimodal LLM processes the uploaded Pillow-normalized photograph and returns structured JSON conforming to a strict schema.
- Structured JSON guarantees the UI reliably receives:
  - Object identity and confidence,
  - Explicit `visible` vs. `inferred` flags per component,
  - Purpose, likely material info, and uncertainty notes,
  - Ordered working-principle steps, and
  - Optional category/node hints for pairing with 3D reference assets.
- The same LLM service (with conversation/object context) powers the **Ask AI** feature.

### 2.4 Pillow (Image Processing)
- Validates uploaded file integrity and supported formats (`JPEG`, `PNG`, `WEBP`).
- Strips/normalizes orientation (EXIF rotation) and resizes oversized camera photos before sending them to the Vision LLM or storing preview thumbnails.

### 2.5 PostgreSQL & SQLAlchemy
- **PostgreSQL:** Provides reliable, structured persistence for relational entities (`AnalysisSession`, `ComponentItem`, `WorkingStep`, `QAMessage`) so users can revisit past analyses in the **Analysis History** view without re-incurring LLM API calls.
- **SQLAlchemy:** Cleanly models one-to-many relationships, enforces data integrity, and stores 3D model reference metadata (`model_source_type`, `model_asset_ref`) alongside each analysis.

### 2.6 Git & GitHub
- Supports disciplined phase-by-phase development (`Phase 1` planning -> `Phase 2` frontend/3D viewer -> `Phase 3` AI pipeline -> `Phase 4` PostgreSQL -> `Phase 5` testing).

---

## 3. Technology Impact Summary (3D Viewer Extension)

| Area | Impact Assessment |
| :--- | :--- |
| **Backend & Database** | Minimal change: PostgreSQL + SQLAlchemy remain unchanged, adding only metadata fields (`model_source_type`, `model_asset_ref`) to record which 3D asset was paired with an analysis. |
| **AI Pipeline** | No immediate change required in Phase 2/3; optional category/tag alignment helps match an analyzed object to a GLB library, with room for future AI 3D APIs. |
| **Frontend (Primary Impact)** | Adds a WebGL 3D viewer integration in Streamlit (`<model-viewer>` / Three.js) and a `assets/models/` folder for demo `.glb`/`.gltf` models, plus side-by-side layout and clear photo-vs-3D distinction UI. |
| **Dependencies** | Zero heavy server-side 3D graphics engines (e.g., Blender/Open3D) needed for the initial version because `.glb`/`.gltf` rendering executes directly in the user's browser via WebGL. |
