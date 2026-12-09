# Software Requirements Specification (SRS) — Reverse Engineer Everyday Objects

**Document Status:** Phase 1 — Requirement Analysis and Planning  
**Project Type:** B.Tech Mini-Project  
**Version:** 1.1 (Updated for Interactive 3D Model Viewer Extension)

---

## 1. Introduction

### 1.1 Purpose
This Software Requirements Specification (SRS) defines the functional, user interface, data, and non-functional requirements for **Reverse Engineer Everyday Objects**, an educational interactive AI web application. It serves as the engineering baseline for frontend prototyping (Phase 2), AI/backend integration (Phases 3–4), and verification (Phase 5).

### 1.2 Scope
The application accepts a user-uploaded photograph of an everyday physical object (e.g., bicycle, desk fan, mechanical clock, hand tool), analyzes it using a vision-capable Large Language Model (LLM) to generate a structured JSON breakdown, and presents the results in an interactive Streamlit dashboard. The dashboard combines:
- Side-by-side display of the **uploaded reference photograph** and an **interactive 3D model viewer** (using ready-made GLB/glTF models in the initial version, architected for future model matching or AI-based 3D generation),
- A clickable component explorer with likely materials and purposes,
- Explicit distinction between **visible** and **inferred/uncertain** components,
- A step-by-step working-principle walkthrough (`Previous` / `Next`),
- Side-by-side component comparison,
- Contextual Ask AI Q&A, and
- Persistent analysis history backed by PostgreSQL.

### 1.3 Definitions and Acronyms
- **Visible Component:** A part directly observable in the uploaded photograph.
- **Inferred / Uncertain Component:** An internal or occluded part (e.g., motor winding, spring, PCB, internal gear) deduced from typical engineering designs of the object class rather than directly seen in the photo.
- **GLB / glTF:** Binary GL Transmission Format (`.glb`) and JSON-based `.gltf` 2.0 standard for lightweight web 3D models.
- **Illustrative 3D Model:** A ready-made, matched, or future AI-generated 3D model shown for spatial learning; **not** an exact dimensional or geometric reconstruction of the photographed item.
- **LLM:** Large Language Model (vision-capable for multimodal image + text analysis).
- **ORM:** Object-Relational Mapping (implemented via SQLAlchemy).

---

## 2. Overall Description

### 2.1 Product Perspective
The system is a modular Python web application built with Streamlit:
- **Presentation Layer:** Streamlit UI with an embedded WebGL 3D model viewer component for GLB/glTF assets.
- **AI Processing Layer:** Vision-capable LLM API returning schema-validated structured JSON and handling object-scoped Q&A.
- **Persistence Layer:** PostgreSQL relational database accessed through SQLAlchemy ORM.
- **Media & Asset Layer:** Pillow for image ingestion/preprocessing and local/configured asset storage for GLB/glTF 3D models.

### 2.2 User Classes
1. **Learners / Engineering Students:** Primary users exploring object breakdowns, 3D views, working steps, and AI Q&A.
2. **Educators / Instructors:** Users demonstrating mechanical or electromechanical principles using uploaded object photos and stored history.

### 2.3 Epistemic & Accuracy Constraints
- The system **must never** present inferred internal components as verified facts from the photograph.
- The system **must never** claim that a 3D model—whether a ready-made GLB/glTF asset, a matched library model, or a future AI-generated 3D model derived from a single photograph—is an exact geometric, dimensional, or internal reconstruction of the uploaded object.

---

## 3. Functional Requirements

### FR-01: Image Upload and Preview
- **FR-01.1:** The system shall allow users to upload a photograph of an everyday object in standard raster formats (`JPG`, `JPEG`, `PNG`, `WEBP`).
- **FR-01.2:** The system shall validate, decode, and normalize/resize uploaded images using Pillow while preserving aspect ratio for display and API submission.
- **FR-01.3:** The system shall display the uploaded photograph as a clearly labeled reference input before and alongside analysis results.

### FR-02: AI Object Identification
- **FR-02.1:** Upon user trigger, the system shall submit the uploaded image to a vision-capable LLM API and request structured JSON output.
- **FR-02.2:** The output shall identify the object's common name, category/domain (e.g., mechanical, electrical, electromechanical), brief functional summary, and overall identification confidence.

### FR-03: Component Breakdown and Material Estimation
- **FR-03.1:** The system shall generate a structured list of components associated with the identified object.
- **FR-03.2:** Each component record shall include: name, functional purpose, role in the overall mechanism, likely material(s) with brief rationale, visibility classification (`visible` vs. `inferred`), and confidence level.

### FR-04: Interactive Clickable Component Explorer
- **FR-04.1:** The dashboard shall render an interactive list/grid of identified components that users can click or select.
- **FR-04.2:** Selecting a component shall dynamically display its detailed explanation, likely material information, visibility status, and confidence/uncertainty notes.

### FR-05: Step-by-Step Working Principle
- **FR-05.1:** The system shall present the object's operating principle as an ordered sequence of steps from energy/user input to final mechanical or functional output.
- **FR-05.2:** Users shall be able to navigate steps sequentially using **Previous** and **Next** buttons, as well as observe current step progress (e.g., *Step 2 of 5*).

### FR-06: Ask AI (Object-Related Q&A)
- **FR-06.1:** The system shall provide a question input area where users can ask follow-up questions about the currently loaded or analyzed object.
- **FR-06.2:** AI responses shall reference the current object's analysis context and maintain the distinction between visible evidence and inferred engineering assumptions.

### FR-07: Component Comparison
- **FR-07.1:** Users shall be able to select two or more components from the active analysis to compare side by side.
- **FR-07.2:** The comparison view shall contrast functional purpose, likely materials, visibility classification, and confidence level.

### FR-08: Confidence and Uncertainty Labels
- **FR-08.1:** Every component shall carry a clear visibility tag (`Visible in Photo` vs. `Inferred / Not Directly Visible`) and a confidence tier (e.g., `High`, `Medium`, `Low`).
- **FR-08.2:** The UI shall surface an explicit disclaimer noting that internal/occluded parts inferred by the AI cannot be verified from an external photograph alone.

### FR-09: Analysis History
- **FR-09.1:** The system shall display a browsable list of previously saved analyses (showing object name, timestamp, and reference thumbnail/preview).
- **FR-09.2:** Selecting a history entry shall reload its stored structured breakdown, reference image, working steps, Q&A history, and associated 3D model reference without requiring a fresh LLM API call.

### FR-10: PostgreSQL Storage
- **FR-10.1:** The system shall persist uploaded object metadata/image reference, structured JSON analysis results, component records, working-principle steps, Q&A logs, and 3D model source metadata in PostgreSQL via SQLAlchemy.

### FR-11: Interactive 3D Model Viewer
- **FR-11.1 (Dashboard Display):** The system shall render an interactive 3D model of the analyzed object inside the main analysis dashboard.
- **FR-11.2 (Side-by-Side Reference Layout):** The 3D model viewer shall be displayed alongside the uploaded reference photograph so learners can visually cross-reference the 2D photo and 3D structure.
- **FR-11.3 (Camera Manipulation):** Users shall be able to interactively:
  - Rotate the 3D model freely (360° orbit),
  - Zoom in and zoom out, and
  - Inspect the model from different viewing angles (including optional camera reset / angle preset controls).
- **FR-11.4 (GLB/glTF & Placeholder Support):** The initial version shall load ready-made 3D models in `GLB` / `glTF` format, including a bundled placeholder/demo 3D model for frontend development and as a fallback when no object-specific 3D asset is available.
- **FR-11.5 (Extensible Model-Source Architecture):** The frontend 3D viewer component shall consume a decoupled model-source descriptor (e.g., `source_type`: `demo_placeholder` | `matched_library` | `ai_generated`) so future phases can integrate curated model matching or AI-based image-to-3D generation without redesigning the dashboard.
- **FR-11.6 (Eventual 3D Component Selection):** The viewer and component data schema shall support an optional component-to-3D-node/hotspot mapping (`mesh_node_id` / `hotspot_label`) so users can eventually click or select components directly on the 3D model to open their details in the Component Explorer (`FR-04`).
- **FR-11.7 (Non-Exact Reconstruction Rule):** The system shall explicitly label the 3D model as an illustrative model and shall never claim that a ready-made, matched, or single-photo AI-generated 3D model is an exact reconstruction of the photographed object.

---

## 4. User Interface (UI) Requirements

### 4.1 Dashboard Structure
1. **Header & Disclaimer Banner:** Project title, concise educational purpose statement, and persistent epistemic notice.
2. **Input & History Panel (Sidebar / Top Bar):** Image uploader, sample/demo mode toggle (for Phase 2 prototyping), and Analysis History list.
3. **Side-by-Side Visual Inspection Section:**
   - **Left Column — Uploaded Reference Photograph:** Displays the user's photo with a clear badge/heading: *Uploaded Reference Photograph (Ground-Truth Input)*.
   - **Right Column — Interactive 3D Model Viewer:** Displays the interactive GLB/glTF viewport with a distinct badge/heading: *Interactive 3D Reference Model (Illustrative — Not an Exact Reconstruction)*, plus source indicator (e.g., `Demo Model`, `Matched Library Model`), camera reset/angle controls, and brief interaction hint (drag to rotate, scroll to zoom).
4. **Object Summary Bar:** Object name, category, and overall confidence indicator.
5. **Interactive Exploration Tabs / Sections:**
   - **Component Explorer:** Clickable component selector + detail card with visibility (`Visible` / `Inferred`), confidence, function, and material breakdown. (Prepared to synchronize selection state with 3D model clicks.)
   - **Working Principle:** Step card with `Previous` and `Next` navigation buttons and step indicator.
   - **Compare Components:** Multi-select dropdown/checkboxes rendering a side-by-side comparison table/cards.
   - **Ask AI:** Chat/Q&A input and response history scoped to the active object.

### 4.2 Visual Distinction & Clarity Rules
- The uploaded photograph and the 3D model **must** remain visually separated into distinct labeled containers so users never confuse the 3D render with the actual photographed unit.
- `Visible` components and `Inferred / Uncertain` components **must** use distinct color-coded badges and text labels (not relying solely on color for accessibility).
- When a placeholder/demo 3D model is displayed (during Phase 2 or fallback), a visible banner/caption inside the 3D panel must inform the user that a demo or generic category model is shown.

---

## 5. Data & Interface Requirements

### 5.1 Structured Analysis JSON (Logical Contract)
The AI analysis output (and Phase 2 mock fixture) shall conform to a validated JSON structure containing:
- `object_name` (string)
- `category` (string)
- `summary` (string)
- `identification_confidence` (`high` | `medium` | `low`)
- `components` (array of objects):
  - `id` (string)
  - `name` (string)
  - `visibility` (`visible` | `inferred`)
  - `confidence` (`high` | `medium` | `low`)
  - `purpose` (string)
  - `likely_materials` (array of strings)
  - `material_notes` (string)
  - `uncertainty_note` (string, optional/required when inferred)
  - `model_node_ref` (string, optional — reserved for future 3D mesh/hotspot selection)
- `working_steps` (array of objects): `step_number`, `title`, `description`, `involved_component_ids`
- `model_3d_hint` (optional metadata object): `suggested_category`, `source_type`, `asset_path_or_url`, `is_exact_reconstruction: false`

### 5.2 Database Entities (PostgreSQL / SQLAlchemy)
- **AnalysisSession:** `id`, `object_name`, `category`, `summary`, `confidence`, `image_path_or_blob_ref`, `raw_json`, `model_source_type`, `model_asset_ref`, `created_at`
- **ComponentItem:** `id`, `analysis_id` (FK), `name`, `visibility`, `confidence`, `purpose`, `likely_materials`, `uncertainty_note`, `model_node_ref`
- **WorkingStep:** `id`, `analysis_id` (FK), `step_number`, `title`, `description`
- **QAMessage:** `id`, `analysis_id` (FK), `question`, `answer`, `created_at`

---

## 6. Non-Functional Requirements

- **NFR-01 (Usability):** All core dashboard interactions (upload, inspect photo + 3D model, click components, step `Previous`/`Next`, compare, Ask AI) shall be intuitive without requiring technical training.
- **NFR-02 (Responsiveness & Asset Size):** Demo/matched GLB files should be lightweight (recommended `< 10 MB`) so the browser WebGL viewer loads smoothly inside Streamlit without freezing the tab.
- **NFR-03 (Graceful Degradation):** If WebGL or a 3D model fails to load (or no category match exists), the dashboard shall display a clean fallback notice while keeping the reference photograph and all text/component features fully functional.
- **NFR-04 (Schema Reliability):** All LLM JSON responses shall be validated before rendering or storing; malformed responses shall trigger safe error handling or retry logic.
- **NFR-05 (Security & Configuration):** API keys and PostgreSQL credentials shall be managed via environment variables / `.env` files and never hardcoded in source control.
- **NFR-06 (Extensibility):** The 3D viewer wrapper shall isolate rendering logic from model resolution (`demo` vs. `matched` vs. future `AI-generated`) and expose a clean selection-state interface for future 3D component clicking.
