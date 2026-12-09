# Development Plan — Reverse Engineer Everyday Objects

**Document Status:** Phase 1 — Requirement Analysis and Planning  
**Project Type:** B.Tech Mini-Project  
**Version:** 1.1 (Updated Phase 2 Frontend Plan for Interactive 3D Model Viewer)

---

## 1. Development Strategy

The project follows a structured **6-phase iterative plan** designed to separate UI prototyping, AI integration, and database persistence cleanly. Keeping Phase 2 focused on frontend workflows with mock structured JSON and ready-made demo `.glb`/`.gltf` assets ensures the user experience, layout clarity, and interactive controls are validated before connecting external LLM APIs or PostgreSQL.

---

## 2. Phase Breakdown

### Phase 1: Requirement Analysis and Planning *(Current Phase)*
- **Objective:** Finalize project scope, functional/UI requirements, technology choices, and phased roadmap before writing application code.
- **Deliverables:**
  - `docs/PROJECT_SCOPE.md`
  - `docs/SRS.md`
  - `docs/TECH_STACK.md`
  - `docs/DEVELOPMENT_PLAN.md`
  - `docs/PHASE_1_REVIEW.md`
  - `README.md` (structure initialized)
- **Exit Criteria:** All requirements—including the Interactive 3D Model Viewer and visible-vs-inferred epistemic rules—are documented and reviewed.

---

### Phase 2: Frontend & Interactive UI Development *(Updated Plan)*
- **Objective:** Build the complete interactive Streamlit dashboard using realistic mock JSON fixtures, Pillow image preview, and ready-made demo `.glb`/`.gltf` 3D models—**without** live API keys or database connections yet.
- **Planned Tasks:**
  1. **Application Layout & Navigation:**
     - Create the Streamlit dashboard shell, sidebar (upload + mock analysis history selector), and top disclaimer banner.
     - Implement image upload (`JPG`/`PNG`/`WEBP`) and Pillow preprocessing/preview.
  2. **Side-by-Side Visual Inspection Panel (Reference Photo vs. 3D Model):**
     - Design a two-column visual panel displaying the **Uploaded Reference Photograph** alongside the **Interactive 3D Model Viewer**.
     - Apply unambiguous UI labels, badges, and captions distinguishing the two:
       - Left panel: *Uploaded Reference Photograph (Ground-Truth User Input)*.
       - Right panel: *Interactive 3D Reference Model (Illustrative Model — Not an Exact Reconstruction)*.
  3. **Interactive 3D Model Viewer Integration:**
     - Embed a browser-based GLB/glTF 3D viewer inside Streamlit (via `streamlit.components.v1` / custom component using `<model-viewer>` or Three.js).
     - Bundle at least one ready-made **placeholder/demo `.glb`/`.gltf` model** (e.g., a desk fan or bicycle demo asset) inside a local demo assets folder for Phase 2 testing.
     - Support core camera interactions:
       - Free 360° orbit rotation,
       - Smooth zoom in and zoom out, and
       - Multi-angle inspection (mouse/touch orbit plus camera reset / angle preset controls).
     - Implement a clean fallback state when no 3D asset is matched or WebGL is unavailable.
  4. **Extensible Frontend Architecture for 3D Model Matching / AI Generation & Part Clicking:**
     - Abstract 3D asset resolution behind a dedicated frontend/data interface (`ModelAssetConfig`: `source_type` = `demo_placeholder` | `matched_library` | `ai_generated`, `asset_uri`, `label`, `is_exact_reconstruction=False`) so Phase 3+ can seamlessly plug in curated GLB library matching or future AI-based 3D model generation APIs without rewriting dashboard components.
     - Define a shared `selected_component_id` session-state contract and optional `model_node_ref` / hotspot mapping hook in the 3D viewer wrapper so future updates can enable clicking/selecting components directly on the 3D model to open their explanations in the Component Explorer.
  5. **Interactive Educational Modules (Mocked Data):**
     - **Object Summary & Confidence Header:** Object name, category, and confidence indicator.
     - **Interactive Clickable Component Explorer:** Clickable component cards/buttons displaying function, likely materials, `Visible` vs. `Inferred` badge, and uncertainty notes.
     - **Step-by-Step Working Principle:** Sequential step view with working **Previous** and **Next** buttons and step indicator.
     - **Component Comparison:** Multi-component comparison table/cards contrasting role, material, visibility, and confidence.
     - **Ask AI UI:** Object-scoped Q&A chat/input interface wired to sample responses in Phase 2.
     - **Analysis History UI:** Sidebar/panel listing sample saved sessions for previewing reload behavior.
- **Exit Criteria:** Complete, responsive Streamlit frontend running locally with demo image + mock JSON + interactive demo GLB/glTF 3D model viewer, clear photo-vs-3D distinction, and verified component/step/comparison interactions.

---

### Phase 3: Vision AI & Structured JSON Integration
- **Objective:** Connect the vision-capable LLM API and replace Phase 2 mock fixtures with live multimodal analysis and contextual Q&A.
- **Planned Tasks:**
  - Design system/user prompts enforcing strict separation between directly visible parts and inferred internal components.
  - Implement JSON schema validation (e.g., Pydantic) with safe error handling for malformed AI outputs.
  - Connect **Ask AI** to send object context + analysis summary to the LLM while preserving uncertainty disclaimers.
  - Add an initial object-category matcher (optional local GLB library lookup) that maps the AI-identified object category to a ready-made `.glb`/`.gltf` model when available, falling back cleanly to the placeholder/demo notice when unavailable.

---

### Phase 4: PostgreSQL & SQLAlchemy Persistence
- **Objective:** Implement durable relational storage for analyses, components, working steps, Q&A history, and 3D model metadata.
- **Planned Tasks:**
  - Define SQLAlchemy ORM models (`AnalysisSession`, `ComponentItem`, `WorkingStep`, `QAMessage`), including `model_source_type` and `model_asset_ref`.
  - Implement database connection management via environment variables (`.env`).
  - Persist completed analyses automatically or on save, and wire **Analysis History** to reload historical sessions (including reference image, component breakdown, working steps, Q&A log, and linked 3D model reference) directly from PostgreSQL.

---

### Phase 5: Integration, Testing, and Quality Polish
- **Objective:** Verify end-to-end reliability across UI, 3D viewer, AI pipeline, and PostgreSQL persistence.
- **Planned Tasks:**
  - Test diverse everyday objects (bicycle, desk fan, analog clock, stapler, etc.) and edge cases (blurry photos, occluded objects, unsupported files).
  - Verify WebGL 3D viewer behavior (rotate, zoom, multi-angle, missing-model fallback, desktop/narrow-viewport layout).
  - Audit all UI disclaimers: verify `Visible` vs. `Inferred` badges and confirm no UI copy implies the 3D model is an exact single-photo reconstruction.
  - Optimize image resizing and GLB loading times.

---

### Phase 6: Final Documentation & Academic Presentation
- **Objective:** Finalize repository documentation, user setup instructions, and B.Tech project evaluation materials.
- **Planned Tasks:**
  - Complete `README.md` (installation, `.env` template, running PostgreSQL + Streamlit).
  - Complete `docs/PHASE_1_REVIEW.md` and final architecture notes.
  - Prepare demonstration scenarios and viva presentation material.

---

## 3. Future Extensibility Roadmap (Beyond Initial Release)

The Phase 2 frontend design prepares clean extension points for two advanced enhancements once the core mini-project milestones are complete:
1. **AI-Based 3D Model Generation or Automated Model Matching:** Plugging an image-to-3D generation service or semantic 3D repository search into the `ModelAssetConfig` provider interface—always accompanied by the non-exact reconstruction disclaimer.
2. **Interactive 3D Component Picking:** Enabling click/tap selection directly on named GLB sub-meshes or 3D hotspot pins (`model_node_ref`) to highlight parts and jump straight to their explanation in the Component Explorer.

---

## 4. Review of Plan Changes from Adding the 3D Model Viewer

| Planning Dimension | Impact of Adding Interactive 3D Model Viewer |
| :--- | :--- |
| **Project Scope** | Adds an illustrative GLB/glTF 3D viewer in scope while keeping *exact* single-photo CAD/dimensional 3D reconstruction explicitly out of scope. |
| **Functional & UI Requirements** | Adds `FR-11` and Section 4 side-by-side layout rules (reference photo vs. 3D model distinction, orbit/zoom/angles, demo fallback, non-exact disclaimer, future click hook). |
| **Technology Requirements** | Adds `GLB/glTF 2.0` format, browser-side WebGL rendering inside Streamlit (`<model-viewer>` / Three.js), and a decoupled model-source adapter. |
| **Development Phases** | Primarily expands **Phase 2 (Frontend Development)** with demo GLB viewer integration and extensible interfaces; adds minor metadata fields in **Phases 3 & 4** without delaying core AI or PostgreSQL design. |
