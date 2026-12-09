# Project Scope — Reverse Engineer Everyday Objects

**Document Status:** Phase 1 — Requirement Analysis and Planning  
**Project Type:** B.Tech Mini-Project  
**Application Category:** Educational Interactive AI Web Application  

---

## 1. Project Overview

**Reverse Engineer Everyday Objects** is an educational, interactive AI web application designed to help learners understand how common physical devices work from the inside out. Users upload a photograph of an everyday object—such as a bicycle, desk fan, mechanical clock, toaster, or hand tool—and a vision-capable Large Language Model (LLM) analyzes the image to identify the object, break down its component structure, explain each part's role, estimate likely materials, and walk through its step-by-step operating principle.

Built with Python, Streamlit, and PostgreSQL, the application presents structured AI insights through an interactive user interface featuring a clickable component explorer, an interactive 3D model viewer (using ready-made GLB/glTF models in the initial version) displayed alongside the uploaded reference photograph, a guided working-principle walkthrough, contextual Q&A, component comparison, and persistent analysis history. Crucially, the system explicitly separates **visible components** directly observed in the photograph from **inferred or uncertain components** (such as enclosed motors, springs, or internal gears) that cannot be visually verified from an external photo alone, and clearly distinguishes the uploaded photograph from any illustrative 3D reference model.

---

## 2. Problem Statement

Students and curious learners encounter complex mechanical, electrical, and electromechanical devices every day, yet rarely have the opportunity or tools to inspect how those devices function internally:

- **Opaque Design:** Modern everyday products conceal their internal mechanisms behind housings and casings, making it difficult to connect external appearance to internal engineering principles.
- **Static Learning Resources:** Traditional textbooks, static diagrams, and generic web searches rarely match the exact object a student has in front of them and do not support interactive exploration or follow-up questioning.
- **Risk of Physical Disassembly:** Taking apart household appliances or mechanical devices is often impractical, irreversible, or unsafe without proper tools and supervision.
- **Lack of Epistemic Clarity in Generic AI Tools:** General-purpose chatbots often present guesses about hidden internal parts as definitive facts without indicating confidence levels or distinguishing what is actually visible in an image from what is inferred.

There is a need for a safe, accessible, and transparent educational tool that turns a simple photograph of any everyday object into a structured, interactive engineering breakdown while remaining honest about visual uncertainty.

---

## 3. Proposed Solution

The proposed solution is a web-based interactive AI assistant that performs structured "visual reverse engineering" on user-uploaded photographs:

1. **Structured Visual Analysis:** Upon image upload, a vision-capable LLM inspects the photograph and outputs a validated, structured JSON representation containing the object's identity, visible and likely internal components, estimated materials, functions, and working steps.
2. **Transparent Visibility & Confidence Tagging:** Every identified component is labeled to indicate whether it is *directly visible* in the photograph or *inferred* based on typical engineering designs for that class of object, alongside confidence/uncertainty indicators.
3. **Interactive Learning & 3D Exploration Interface:** Rather than displaying a static wall of text, the Streamlit application transforms the analysis into an interactive workspace—pairing the uploaded reference photograph with a clearly distinguished interactive 3D model viewer (rotate, zoom, multi-angle inspection using ready-made GLB/glTF models initially, designed for future model matching or AI-based 3D generation and 3D component selection), alongside clickable component breakdowns, step-by-step working-principle navigation, side-by-side component comparison, and object-specific Q&A.
4. **Persistent Knowledge History:** Completed analyses are stored in a PostgreSQL database via SQLAlchemy so learners can revisit, review, and compare past reverse-engineering sessions.

---

## 4. Project Objectives

The primary objectives of this B.Tech mini-project are:

- **Promote Applied Engineering Literacy:** Help students connect everyday physical objects to core mechanical, electrical, and material science concepts.
- **Deliver Structured AI Explanations:** Produce consistent, machine-validated JSON breakdowns from vision-capable LLMs rather than unstructured prose.
- **Ensure Honest Uncertainty Communication:** Clearly distinguish observable external parts from inferred internal components that cannot be verified from a single photograph.
- **Provide Engaging 2D & 3D Interactivity:** Enable hands-on exploration through an interactive 3D model viewer (rotate, zoom, multi-angle view, and future 3D component selection), clickable component views, step-by-step working-principle navigation, component comparisons, and contextual AI Q&A, while clearly distinguishing illustrative 3D models from the uploaded photograph.
- **Maintain Persistent Records:** Implement reliable relational storage using PostgreSQL and SQLAlchemy to archive and retrieve past object analyses.
- **Demonstrate Clean Software Engineering Practices:** Follow a phased development lifecycle with clear documentation, modular architecture, and version control via Git/GitHub.

---

## 5. Target Users

The application is tailored for:

- **Undergraduate Engineering & B.Tech Students:** Learners studying mechanical, electrical, electronics, or mechatronics fundamentals who want real-world examples of assemblies, mechanisms, and materials.
- **High School & STEM Students:** Curious learners exploring how household gadgets and machines operate without needing specialized lab equipment.
- **Educators & Lab Instructors:** Teachers looking for quick visual aids and structured breakdowns to explain functional decomposition in classrooms or workshops.
- **Hobbyists & Makers:** Self-learners interested in understanding product design, material choices, and basic operating principles before undertaking DIY projects.

---

## 6. In-Scope Features

The following features are explicitly within the scope of this project:

1. **Image Upload and Preview:** Support for uploading common image formats (e.g., JPEG, PNG) processed with Pillow, displaying a clean preview before and alongside analysis.
2. **AI Object Identification:** Automated recognition of the uploaded everyday object, including category/domain context and an overall identification summary.
3. **Component Breakdown and Explanation:** Structured listing of parts with each component's functional purpose, role in the system, and likely material information where inferable.
4. **Interactive Clickable Component Explorer:** A UI mechanism allowing users to select individual components to inspect detailed explanations, material notes, and visibility/confidence metadata.
5. **Step-by-Step Working Principle:** A sequential explanation of how the object operates from input to output, equipped with **Previous** and **Next** navigation controls.
6. **Ask AI (Object-Related Q&A):** An interactive question-and-answer feature allowing users to ask follow-up questions grounded in the currently analyzed object and its breakdown.
7. **Component Comparison:** A side-by-side comparison view enabling users to compare two or more components (e.g., function, likely material, visibility status, and role).
8. **Confidence and Uncertainty Labels:** Explicit visual indicators distinguishing *visible* components from *inferred/uncertain* internal components, along with AI confidence levels and clear caveats when parts cannot be verified from the photograph.
9. **Analysis History:** A browsable log of previously analyzed objects so users can reload and inspect earlier results without re-running the AI model.
10. **PostgreSQL Storage:** Persistent relational database storage managed through SQLAlchemy for saving object metadata, structured analysis outputs, component details, and session history.
11. **Interactive 3D Model Viewer:** An interactive dashboard viewer displaying a 3D model of the analyzed object in GLB/glTF format alongside—and visually distinguished from—the uploaded reference photograph. Supports rotation, zoom in/out, and multi-angle inspection; uses placeholder/demo or ready-made GLB/glTF models initially; and is architected for future integration of model matching, AI-based 3D model generation, and clickable 3D component selection, without claiming any 3D model is an exact reconstruction from a single photo.

---

## 7. Out-of-Scope Features

To keep the B.Tech mini-project focused, achievable, and academically sound, the following items are excluded from scope:

- **Physical Repair or Disassembly Instructions:** Step-by-step repair manuals, wiring schematics for live mains appliances, or instructions encouraging unsafe physical teardown.
- **Exact 3D Reconstruction & CAD Modeling:** Photogrammetry, dimensionally accurate 3D mesh reconstruction, exploded manufacturing CAD assemblies, or engineering blueprints derived from a single 2D photograph. (Illustrative GLB/glTF reference models are in scope, but are not claimed to be exact reconstructions.)
- **Custom Deep Learning Model Training:** Training or fine-tuning proprietary computer vision or segmentation models from scratch (the project relies on an existing vision-capable LLM API).
- **Real-Time Video or Augmented Reality (AR):** Live camera-feed object tracking, AR overlays, or mobile native applications.
- **Exact Material or Structural Certification:** Laboratory-grade material identification (e.g., exact alloy grades, polymer formulations) or engineering safety/compliance verification.
- **Multi-Tenant Enterprise Features:** Complex role-based access control (RBAC), payment gateways, cloud billing systems, or collaborative team workspaces.
- **Automated Parts Procurement:** E-commerce integration, spare-part pricing lookup, or supplier inventory matching.

---

## 8. Expected Outcomes

Upon successful completion, the project is expected to deliver:

- A functional, user-friendly Streamlit web application demonstrating end-to-end visual reverse engineering of everyday objects, including side-by-side reference photo and interactive GLB/glTF 3D model viewing.
- Reliable structured JSON generation from a vision-capable LLM API, validated and cleanly rendered into interactive educational components.
- Clear, consistent distinction between directly observable components and inferred internal mechanisms across all analyzed objects.
- Persistent storage and retrieval of object analyses and Q&A context backed by PostgreSQL and SQLAlchemy.
- Complete project documentation (`SRS.md`, `PROJECT_SCOPE.md`, `TECH_STACK.md`, `DEVELOPMENT_PLAN.md`, `PHASE_1_REVIEW.md`, and `README.md`) suitable for academic evaluation and demonstration.

---

## 9. Limitations

Users and evaluators should account for the following inherent limitations of the system:

- **Inability to Verify Internal Components:** A standard external photograph cannot reveal enclosed or occluded internals (such as sealed gearboxes, internal PCBs, springs, or motor windings). The AI infers these components based on typical designs for similar objects, and they cannot be guaranteed to exist in the specific photographed unit.
- **Probabilistic AI Outputs:** Vision-capable LLMs can misidentify unusual objects, confuse visually similar parts, or overestimate material accuracy; therefore, outputs represent educational approximations rather than authoritative engineering specifications.
- **Image Quality Sensitivity:** Blurry photos, poor lighting, extreme angles, heavy clutter, or partial views of an object reduce identification accuracy and component coverage.
- **Material Estimation Constraints:** Surface finishes, coatings, and painted plastics or metals often look identical in photographs, making material identification a best-effort estimate rather than a definitive determination.
- **External API & Network Dependency:** Analysis and Q&A features depend on internet connectivity and third-party vision LLM API availability, rate limits, and latency.
- **Illustrative 3D Models (Non-Exact Reconstruction):** Any 3D model shown in the dashboard—whether a ready-made GLB/glTF demo/matched asset or a future AI-generated 3D model derived from a single photograph—is an illustrative spatial aid only. It may differ in proportions, sub-assemblies, and hidden geometry from the exact photographed object and must not be treated as an exact geometric or CAD reconstruction.
- **Educational Use Only:** The system is designed purely as a learning aid and must not be relied upon for equipment repair, structural analysis, safety inspection, or commercial manufacturing decisions.
