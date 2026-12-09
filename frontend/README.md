# Reverse Engineer Everyday Objects

An educational, interactive AI web application (B.Tech Mini-Project) that analyzes photographs of everyday objects—such as a bicycle, desk fan, mechanical clock, or hand tool—to explain their components, likely materials, and step-by-step working principles.

> **Current Project Status:** Phase 1 — Requirement Analysis and Planning  
> Only planning and specification documents exist in this repository at this stage; application code, API integrations, and the PostgreSQL database will be built in Phases 2–4.

---

## Key Planned Features

1. **Image Upload & Preview:** Upload common object photos (`JPG`, `PNG`, `WEBP`) processed with Pillow.
2. **AI Object Identification:** Identify the object, category, functional summary, and overall confidence using a vision-capable LLM.
3. **Component Breakdown & Material Notes:** Explain each part's role and likely material(s).
4. **Confidence & Uncertainty Labels:** Explicitly distinguish **visible components** observed in the photo from **inferred or uncertain internal components** that cannot be verified from an external photograph alone.
5. **Interactive 3D Model Viewer:** Display an interactive `GLB`/`glTF` 3D reference model (rotate, zoom, multi-angle inspection) side-by-side with—and clearly distinguished from—the uploaded reference photograph, using ready-made/demo models initially and designed for future model matching, AI 3D generation, and clickable 3D part selection *(without claiming a single-photo 3D model is an exact reconstruction)*.
6. **Interactive Clickable Component Explorer:** Click components to inspect functions, materials, and visibility/confidence details.
7. **Step-by-Step Working Principle:** Navigate through sequential operating steps using **Previous** and **Next** controls.
8. **Component Comparison:** Compare two or more components side by side.
9. **Ask AI (Object Q&A):** Ask follow-up questions grounded in the analyzed object.
10. **Analysis History:** Browse and reload previously analyzed objects.
11. **PostgreSQL Storage:** Persist analyses, component breakdowns, working steps, Q&A logs, and 3D asset references via SQLAlchemy.

---

## Planned Technology Stack

- **Language & UI:** Python, Streamlit
- **3D Visualization:** `GLB` / `glTF 2.0` rendered via an embedded browser WebGL viewer (`<model-viewer>` or Three.js)
- **Image Processing:** Pillow
- **AI & Output Validation:** Vision-capable LLM API with structured JSON output
- **Database & ORM:** PostgreSQL + SQLAlchemy
- **Version Control:** Git / GitHub

---

## Project Documentation

All planning and requirement specifications live in `docs/`:

- [docs/PROJECT_SCOPE.md](docs/PROJECT_SCOPE.md) — Project overview, problem statement, objectives, in-scope/out-of-scope features, outcomes, and limitations.
- [docs/SRS.md](docs/SRS.md) — Functional requirements (`FR-01` to `FR-11`), UI rules, logical data schemas, and non-functional requirements.
- [docs/TECH_STACK.md](docs/TECH_STACK.md) — Technology choices, including the browser-based `GLB`/`glTF` 3D visualization layer.
- [docs/DEVELOPMENT_PLAN.md](docs/DEVELOPMENT_PLAN.md) — 6-phase development roadmap, including the Phase 2 frontend plan for the Interactive 3D Model Viewer.
- [docs/PHASE_1_REVIEW.md](docs/PHASE_1_REVIEW.md) — Phase 1 deliverable audit, open Phase 2 decisions, and readiness checklist.
