# Sustainable Development Goals (SDG) Academic Project Report

---

## 1. Title Page

**Project Title:** How Was It Made? — Reverse Engineer Everyday Objects  
**Document Type:** Sustainable Development Goals (SDG) Alignment & Impact Report  
**Institution Name:** Aditya College of Engineering  
**Department:** Artificial Intelligence & Data Science (AI & DS)  
**Course & Semester:** Bachelor of Technology (B.Tech), 3rd Year — 2nd Semester  

### Team Members

| S. No. | Student Name | Roll Number |
| :---: | :--- | :--- |
| 1 | P. Amrutha | `248P1A3002` |
| 2 | Chethana. T | `248P1A3015` |
| 3 | G. Harshitha | `248P1A3035` |

**Faculty Mentor / Guide:** `[Enter Faculty Mentor / Guide Name]`  
**Academic Year / Date of Submission:** `[Enter Academic Year / Date]`  

---

## 2. Introduction to Sustainable Development Goals

Adopted by all United Nations Member States in 2015 under the *2030 Agenda for Sustainable Development*, the **17 Sustainable Development Goals (SDGs)** provide a shared global blueprint for peace, human dignity, prosperity, justice, equality, and environmental stewardship. Unlike isolated technical benchmarks, the SDGs recognize that technological progress only becomes meaningful when it improves real human lives, widens access to opportunity, respects ecological limits, and leaves no learner or community behind.

For engineering and data science students, connecting software projects to the SDGs encourages thoughtful design beyond writing code. Instead of treating Artificial Intelligence solely as an automation tool, an SDG-oriented perspective asks:

- Does this system help people learn safely and equitably?
- Does it promote responsible use of materials, hardware, and energy?
- Can it inspire practical, hands-on educational activities within the college and surrounding community?

This report evaluates **"How Was It Made? — Reverse Engineer Everyday Objects"** across all 17 SDGs, identifies only the goals with genuine, non-forced connections, and outlines both the **currently implemented software capabilities** and **proposed educational and physical institutional activities** at **Aditya College of Engineering**.

---

## 3. Project Overview

### 3.1 What the Project Does

**How Was It Made? — Reverse Engineer Everyday Objects** is an interactive educational AI web application designed to help students and curious learners understand how common physical devices work from the inside out. A user uploads a photograph of an everyday object—or selects one of the built-in interactive examples—and the system generates a structured engineering breakdown containing:

1. **Object Identification & Plain-English Summary:** Identifies the object, its category, difficulty level, and overall purpose in beginner-friendly language.
2. **Component Breakdown & Material Awareness:** Lists individual components with their functional role, likely materials, material notes, and working principle.
3. **Epistemic Transparency (*Visible* vs. *Hidden/Inferred*):** Explicitly distinguishes parts directly visible in the photograph from hidden internal mechanisms (such as motors, gears, bearings, or circuit boards) inferred from typical designs, accompanied by confidence scores and uncertainty notes.
4. **Side-by-Side 3D Reference Model Viewer:** Displays the uploaded reference photograph alongside an interactive WebGL 3D reference assembly (supporting rotation, zoom, and multi-angle inspection), clearly labeled as an illustrative visual aid rather than an exact 3D scan.
5. **Step-by-Step Working Principle Walkthrough:** Explains how energy and motion flow through the object sequentially using **Previous** and **Next** navigation controls, everyday analogies, and student takeaways.
6. **Interactive Phase 6 AI Features:**
   - **Ask AI (Object-Related Q&A):** Maintains conversation and object analysis context across turns so students can ask follow-up questions (e.g., *"What happens if this part breaks?"* or *"Explain how this works like I'm 12"*), grounded in the selected component and object breakdown.
   - **Component Comparison:** Compares any two selected components side-by-side across visibility, confidence, function, analogy, likely materials, working principle, similarities, and functional relationship.

### 3.2 Implemented Technologies vs. Planned Future Scope

To maintain strict accuracy, the table below separates technologies **currently implemented and running** in the project from **planned future extensions** documented in the project's technical plan:

| Layer | Status | Technologies & Role |
| :--- | :--- | :--- |
| **Backend API** | **Implemented** | **Python & FastAPI** (`app/main.py`, `app/api/routes.py`) serving REST endpoints (`/health`, `/api/v1/detect`, `/api/v1/inspect-model`, `/api/v1/ai/status`, `/api/v1/ai/analyze-context`, `/api/v1/ai/ask`, `/api/v1/ai/compare`, `/api/v1/ai/context/.../clear-chat`) |
| **Multimodal AI Engine** | **Implemented** | **Google Gemini API (`gemini-4-hydrogen`)** via the `google-genai` Interactions API for image analysis, structured JSON output, and stateful multi-turn context (`previous_interaction_id`), paired with a deterministic local fallback when no API key is active |
| **Data Validation** | **Implemented** | **Pydantic & pydantic-settings** (`app/models/schemas.py`, `app/config.py`) for schema enforcement and `.env` configuration |
| **Image Preprocessing** | **Implemented** | **Pillow (PIL)** for EXIF orientation correction, format validation (`JPG`, `JPEG`, `PNG`, `WEBP`), and safe resizing |
| **Frontend Dashboard** | **Implemented** | **Streamlit** (`frontend/app.py`, `app_pages/`, `components/`) with Home, Explore, and History views, wired to FastAPI via `httpx` (`frontend/services/backend_client.py`) |
| **3D Reference Visualization** | **Implemented** | **Interactive 3D GLB / Three.js WebGL Viewer** (`components/viewer_3d.py`, `components/studio/`) bundled with 5 demo `.glb` models and 8 reference object presets |
| **Persistent Database** | **Planned Future Scope** | **PostgreSQL & SQLAlchemy** ORM persistence for long-term multi-session archival across server restarts (currently stored in active session memory) |

---

## 4. Problem Statement and Human Needs

### 4.1 Core Problem Statement

Students, school learners, and everyday citizens use dozens of engineered products daily—fans, bicycles, keyboards, cameras, clocks, coffee makers—yet rarely get safe, clear opportunities to understand how these objects work:

1. **Sealed and Opaque Product Design:** Modern consumer goods enclose internal assemblies inside sealed plastic or metal casings, creating a "black-box" perception of technology that disconnects classroom science from everyday life.
2. **Unsafe or Destructive Physical Disassembly:** Physically opening electrical appliances or spring-loaded mechanisms in a classroom or home setting can damage useful equipment, create e-waste, or expose learners to sharp edges, mains electricity, or mechanical hazards.
3. **Inaccessible or Static Learning Materials:** Textbooks offer fixed diagrams that rarely match the exact object a student is curious about, and do not answer spontaneous follow-up questions in simple language.
4. **Overconfident Generic AI Answers:** Standard chatbots often describe hidden internal components as certainties without distinguishing what can actually be seen in a photo from what is inferred.

### 4.2 Connection to Human Needs, Well-Being, and Values

Addressing this problem directly supports core human values:

- **Human Curiosity, Happiness, and Empowerment:** Understanding how everyday tools work replaces passive consumption with wonder, confidence, and technical agency.
- **Justice and Educational Equality:** Learners at colleges or schools without costly dissection labs or proprietary CAD licenses can explore real-world engineering principles using any standard camera photo and web browser.
- **Safety and Responsible Stewardship (Harmony with Nature):** Exploring internal structure *virtually* before touching hardware prevents accidental breakage, reduces premature throwing away of repairable or understandable items, and encourages mindful material awareness.

---

## 5. Relationship Between the Project and SDGs

### 5.1 Complete 17-SDG Screening Matrix

Every UN Sustainable Development Goal was evaluated honestly against the actual purpose, architecture, and realistic institutional scope of the project. Connections are **not forced** where no genuine link exists.

| SDG | Official Name | Relevance Level | Rationale (Existing & Proposed Scope) |
| :---: | :--- | :--- | :--- |
| **SDG 1** | No Poverty | Not Directly Applicable | Does not directly provide income, financial aid, or poverty-alleviation services. |
| **SDG 2** | Zero Hunger | Not Directly Applicable | No direct link to agriculture, nutrition, or food security. |
| **SDG 3** | Good Health and Well-Being | Indirect Only (Excluded as Core) | Promotes safe virtual inspection instead of hazardous appliance teardown, though it is an educational engineering app rather than a healthcare tool. |
| **SDG 4** | **Quality Education** | **Strongly Relevant (Primary)** | Directly enables accessible, safe, interactive STEM and engineering literacy, visual decomposition, and beginner-friendly AI tutoring. |
| **SDG 5** | Gender Equality | Indirect Only (Excluded as Core) | Open educational tools benefit all students equally, including women in STEM (exemplified by an all-women AI & DS student team), though the software contains no gender-specific intervention. |
| **SDG 6** | Clean Water and Sanitation | Not Directly Applicable | Outside the project's domain. |
| **SDG 7** | Affordable and Clean Energy | Indirect Only (Excluded as Core) | Explains energy flow conceptually (e.g., electricity to kinetic energy in fans), but does not generate or optimize clean energy systems. |
| **SDG 8** | **Decent Work and Economic Growth** | **Moderately Relevant** | Develops practical full-stack AI, data validation, and engineering analysis skills that enhance student employability and technical capability. |
| **SDG 9** | **Industry, Innovation, and Infrastructure** | **Strongly Relevant (Primary)** | Applies multimodal AI, structured JSON pipelines, and 3D WebGL visualization to democratize product-design literacy and foster grassroots engineering innovation. |
| **SDG 10** | **Reduced Inequalities** | **Moderately Relevant** | Bridges the gap between well-funded laboratories and resource-constrained classrooms by turning everyday photos into guided lab-style learning experiences. |
| **SDG 11** | Sustainable Cities and Communities | Not Directly Applicable | No direct urban planning, housing, or civic infrastructure scope. |
| **SDG 12** | **Responsible Consumption and Production** | **Moderately-to-Strongly Relevant** | Builds material literacy (`likely_materials`), teaches why products are designed the way they are, discourages destructive teardown, and supports proposed campus upcycling/e-waste study corners. |
| **SDG 13** | Climate Action | Indirect Only (Excluded as Core) | Only indirectly linked via reduced unnecessary e-waste and material awareness under SDG 12. |
| **SDG 14** | Life Below Water | Not Directly Applicable | Outside the project's domain. |
| **SDG 15** | Life on Land | Not Directly Applicable | Outside the project's domain. |
| **SDG 16** | Peace, Justice, and Strong Institutions | Indirect Only (Excluded as Core) | Models ethical AI transparency (*visible* vs. *inferred* epistemic honesty), but does not target legal, civic, or governance institutions. |
| **SDG 17** | **Partnerships for the Goals** | **Supporting (Proposed Institutional Scope)** | Encourages inter-departmental collaboration (AI & DS with Mechanical/ECE) and local school STEM outreach using shared open educational resources. |

### 5.2 Summary of Selected Relevant SDGs

Based on the screening above, the **six genuinely connected SDGs** analyzed in depth are:
1. **SDG 4 — Quality Education** *(Primary)*
2. **SDG 9 — Industry, Innovation, and Infrastructure** *(Primary)*
3. **SDG 12 — Responsible Consumption and Production** *(Core Sustainability Link)*
4. **SDG 10 — Reduced Inequalities** *(Accessibility & Equity Link)*
5. **SDG 8 — Decent Work and Economic Growth** *(Skill & Career Readiness Link)*
6. **SDG 17 — Partnerships for the Goals** *(Proposed Institutional & Community Collaboration)*

---

## 6. Detailed Explanation of Each Relevant SDG

---

### 6.1 SDG 4 — Quality Education

- **Main Objective of the SDG:** Ensure inclusive and equitable quality education and promote lifelong learning opportunities for all.
- **Problem or Human Need Addressed:** Learners often memorize theory without seeing how physics, materials, and mechanics operate inside real objects around them. Physical lab demonstrations are limited by time, safety, and equipment availability.
- **How the Project Contributes:**
  - *Existing features:* Converts any uploaded photo into an interactive learning module with plain-English explanations, analogies, a step-by-step **How It Works** walkthrough, side-by-side **Compare Two Parts** tables, and context-aware **Ask Questions** AI tutoring. Explicit *Visible* vs. *Hidden inside* tags teach critical scientific honesty.
  - *Proposed future activities:* Integrating PostgreSQL history so students and faculty can curate verified classroom case studies.
- **Educational Component:** Students learn functional decomposition (breaking a complex system into subsystems), energy-flow tracing, material-to-function reasoning, and prompt/schema engineering for reliable educational AI.
- **Physical Facility / Labour Component *(Proposed)*:** Students can collaboratively set up a **"Curiosity & Reverse-Engineering Display Corner"** in the department lab—cleaning, labeling, photographing, and cataloging safely decommissioned everyday items (e.g., old keyboards, non-working desk fans, bicycle hubs) alongside printed QR codes linking to the web app's digital walkthroughs.
- **Practical Examples at Aditya College of Engineering:**
  - First-year engineering orientation demos comparing a real disassembled dead desk fan on a lab table with the app's live AI and 3D view.
  - Student-led peer tutoring sessions where 3rd-year AI & DS students guide school visitors through "How Everyday Objects Work."
- **Expected Benefits:**
  - *Students:* Stronger conceptual clarity, higher curiosity, and safer practical learning.
  - *Institution:* Reusable, low-cost digital teaching aid across multiple engineering branches.
  - *Society:* Better-educated graduates and scientifically curious youth.
- **Measurable Outcomes:**
  - Number of object presets/case studies validated by faculty.
  - Pre- and post-session comprehension quiz score improvements during pilot student workshops.
  - Average number of follow-up questions asked per learning session (indicating active inquiry).

---

### 6.2 SDG 9 — Industry, Innovation, and Infrastructure

- **Main Objective of the SDG:** Build resilient infrastructure, promote inclusive and sustainable industrialization, and foster innovation.
- **Problem or Human Need Addressed:** Early-stage engineering students need practical exposure both to how industrial products are engineered (materials, mechanisms, tolerances) and to modern AI software architecture (APIs, structured outputs, fallback reliability).
- **How the Project Contributes:**
  - *Existing features:* Implements a modular FastAPI + Streamlit architecture, schema-validated multimodal AI (`ObjectAnalysisSummary`, `ComponentInfo`, `ComponentComparisonResponse`), heuristic region-detection fallback (`HeuristicRegionDetector`), safe static model inspection (`/api/v1/inspect-model`), and a Three.js/GLB 3D assembly matcher (`utils/model_matcher.py`).
  - *Proposed future activities:* Expanding the curated `.glb` assembly library and persisting design comparisons in PostgreSQL.
- **Educational Component:** AI & DS students gain hands-on mastery of REST API design, Pydantic schema contracts, stateful LLM interaction chaining (`previous_interaction_id`), automated testing (`pytest` and Streamlit `AppTest`), and human-centered UI engineering.
- **Physical Facility / Labour Component *(Proposed)*:** Students can organize a **"Campus Mini-Fab & Teardown Bench"** using existing department workbenches, basic hand tools, and recycled/donated non-functional household hardware to measure real part dimensions, verify AI-inferred internals against physical reality, and model improved reference `.glb` assemblies.
- **Practical Examples at Aditya College of Engineering:**
  - Cross-branch mini-hackathons where AI & DS students pair with Mechanical/ECE students to verify AI material/mechanism predictions against real dismantled parts.
  - Maintaining an internal department repository of verified 3D `.glb` reference models for campus projects.
- **Expected Benefits:**
  - *Students:* Real-world software + hardware systems thinking rather than isolated toy scripts.
  - *Institution:* Strengthened applied AI & prototyping culture inside the AI & DS department.
  - *Society:* Graduates capable of building trustworthy, transparent AI engineering tools.
- **Measurable Outcomes:**
  - Automated test pass rate across backend and frontend modules (currently 12 backend/bridge tests + 9 frontend tests passing).
  - Number of new validated object categories and `.glb` reference assemblies contributed by student teams.
  - AI JSON schema validation success rate across diverse uploaded test images.

---

### 6.3 SDG 12 — Responsible Consumption and Production

- **Main Objective of the SDG:** Ensure sustainable consumption and production patterns.
- **Problem or Human Need Addressed:** Throwaway consumer culture thrives when people view products as disposable magic boxes—ignorant of the metals, polymers, and simple mechanical parts inside them—and when learners destroy working devices just to see what is inside.
- **How the Project Contributes:**
  - *Existing features:* Encourages **non-destructive virtual exploration** before touching hardware, highlights `likely_materials` and `material_notes` for every part (e.g., ABS plastic vs. copper windings vs. hardened steel), and includes safety/care notes discouraging hazardous DIY tampering.
  - *Proposed future activities:* Tagging recyclable vs. hazardous component materials (e.g., Li-ion batteries, copper coils, FR-4 PCBs) in future analysis schemas to teach proper e-waste sorting.
- **Educational Component:** Students develop material literacy (understanding *why* certain plastics, alloys, or rubbers are chosen for durability, weight, or safety) and learn the environmental impact of mixed-material assemblies and e-waste.
- **Physical Facility / Labour Component *(Proposed)*:** Students can run a **"Dead-Device Recovery & Educational Reuse Drive"** on campus—collecting broken, unplugged, and safely discharged devices (old keyboards, mechanical clocks, bicycle parts, faulty fans) from students/staff so they are **reused as supervised educational teardown specimens** instead of going straight into landfills, followed by proper certified e-waste recycling once study value is exhausted.
- **Practical Examples at Aditya College of Engineering:**
  - Hosting a semester-end "Know Your Materials & E-Waste Awareness" exhibition displaying recovered parts alongside the app's material breakdown cards.
  - Using existing college lab computers and browser-based WebGL rendering (requiring no high-end GPUs) to minimize hardware upgrade waste.
- **Expected Benefits:**
  - *Students:* Greater respect for product craftsmanship, material value, and safe e-waste handling.
  - *Institution:* Productive educational reuse of obsolete campus electronics/mechanical items.
  - *Society:* Reduced avoidable breakage and stronger consumer awareness toward repairability and recycling.
- **Measurable Outcomes:**
  - Number of non-working everyday items diverted into supervised educational study kits before recycling.
  - Addition and accuracy of material-category / recyclability notes in student-tested analyses.
  - Student awareness survey scores on material identification and e-waste sorting before vs. after lab demos.

---

### 6.4 SDG 10 — Reduced Inequalities

- **Main Objective of the SDG:** Reduce inequality within and among countries.
- **Problem or Human Need Addressed:** Hands-on STEM learning often favors well-funded urban institutions with expensive lab kits, commercial CAD licenses, and physical cutaway models, leaving students in smaller towns or budget-constrained environments with purely theoretical instruction.
- **How the Project Contributes:**
  - *Existing features:* Runs on standard hardware with a lightweight browser UI, includes an offline/local fallback mode when live cloud APIs or paid quotas are unavailable, uses plain-English explanations (`plain_english_intro`, everyday analogies, *"like I'm 12"* Q&A mode) that welcome non-specialist learners, and works across 8 built-in presets with zero setup friction.
  - *Proposed future activities:* Multilingual explanation toggles (e.g., Telugu/Hindi alongside English) via Gemini prompting so regional-medium learners can also explore engineering concepts comfortably.
- **Educational Component:** Students learn inclusive design principles—writing accessible UI text, building graceful offline fallbacks, and avoiding exclusionary technical jargon unless explained with analogies.
- **Physical Facility / Labour Component *(Proposed)*:** Setting up a **Shared Open Access Demo Kiosk** on an existing college lab workstation (available during free lab hours for students from any branch or visiting local government school students), maintained by student volunteers.
- **Practical Examples at Aditya College of Engineering:**
  - Allowing non-CS/non-Mechanical students or visiting high-school students from nearby rural/semi-urban schools to use the college's browser-based kiosk to inspect objects they bring from home.
- **Expected Benefits:**
  - *Students:* Equal exposure to visual 3D and AI-assisted STEM learning regardless of financial background.
  - *Institution:* Positions Aditya College of Engineering as an inclusive community learning hub.
  - *Society:* Broadens STEM participation across diverse socioeconomic and linguistic backgrounds.
- **Measurable Outcomes:**
  - Number of students from non-CS branches or partner local schools participating in open-lab demo sessions.
  - Accessibility & readability checks on plain-English explanations and UI contrast/navigation.

---

### 6.5 SDG 8 — Decent Work and Economic Growth

- **Main Objective of the SDG:** Promote sustained, inclusive, and sustainable economic growth, full and productive employment, and decent work for all.
- **Problem or Human Need Addressed:** Employers increasingly expect engineering graduates to build reliable, testable, end-to-end AI systems rather than standalone notebooks, while vocational/technical learners benefit from stronger diagnostic and product-understanding skills.
- **How the Project Contributes:**
  - *Existing features:* Demonstrates production-style engineering practices: separated FastAPI backend and Streamlit frontend, environment-variable secret management (`.env`), Pydantic contracts, graceful error handling, and automated unit/integration testing.
- **Educational Component:** The student developers (and peers studying the codebase) acquire employable competencies in Python API engineering, LLM integration, full-stack debugging, technical documentation, and collaborative software testing.
- **Physical Facility / Labour Component *(Proposed)*:** Students can conduct peer **Code Review & Testing Clinics** in the department computer lab—maintaining documentation, writing test cases for edge inputs, and organizing hands-on setup guides so junior batches can extend the platform.
- **Practical Examples at Aditya College of Engineering:**
  - Including this project as a live architecture case study during AI & DS departmental mini-project workshops for 2nd-year juniors.
- **Expected Benefits:**
  - *Students:* Stronger portfolios, practical engineering confidence, and job-ready technical literacy.
  - *Institution:* Higher quality of student mini-projects and technical placement readiness.
  - *Society:* Better-prepared young engineers contributing constructively to industry.
- **Measurable Outcomes:**
  - Completion of documented phases (Phase 1 planning through Phase 6 interactive AI + testing).
  - Number of junior students trained in building API-backed AI apps using this repository as a reference template.

---

### 6.6 SDG 17 — Partnerships for the Goals *(Proposed Supporting Scope)*

- **Main Objective of the SDG:** Strengthen the means of implementation and revitalize global and local partnerships for sustainable development.
- **Problem or Human Need Addressed:** Academic departments often work in silos—computer science students build software without domain feedback from mechanical/electrical peers, and colleges rarely share practical tools with nearby schools.
- **How the Project Contributes:**
  - *Existing features:* Open, modular codebase (`docs/`, `app/`, `frontend/`, `tests/`) ready for collaborative extension.
  - *Proposed future activities:* Cross-department faculty/student collaboration and local school STEM outreach.
- **Educational Component:** Students practice interdisciplinary communication—translating mechanical/electrical faculty feedback into better AI prompts, validation rules, and 3D part mappings.
- **Physical Facility / Labour Component *(Proposed)*:** Joint student volunteer teams from AI & DS, Mechanical, and ECE departments co-curating physical reference specimens and verifying AI breakdowns during scheduled college club hours.
- **Practical Examples at Aditya College of Engineering:**
  - A half-day inter-departmental review session where Mechanical/ECE faculty audit AI-generated breakdowns of motors, gears, and circuits for technical accuracy.
- **Expected Benefits:**
  - *Students:* Interdisciplinary teamwork reflecting real-world engineering teams.
  - *Institution:* Stronger collaboration across departments and local community visibility.
  - *Society:* Shared educational knowledge extending beyond a single classroom.
- **Measurable Outcomes:**
  - Number of inter-departmental review sessions or school outreach demos conducted per semester.
  - Number of domain-expert corrections incorporated into prompt templates and demo datasets.

---

## 7. Educational Activities

To ensure the project delivers deep educational value rather than serving solely as a software demonstration, the following structured learning activities are organized into **Implemented** and **Proposed** categories:

| Activity | Status | Learning Focus | Target Participants |
| :--- | :--- | :--- | :--- |
| **1. Structured AI Prompting & Schema Design** | Implemented | Enforcing deterministic JSON outputs (`visibility`, `confidence`, `working_steps`) and preventing hallucinated certainty | AI & DS Project Team |
| **2. End-to-End Software Engineering & Testing** | Implemented | Connecting FastAPI, Gemini Interactions API, Streamlit UI, and automated `pytest` / `AppTest` verification | AI & DS Project Team |
| **3. Visible vs. Inferred Critical Thinking Exercise** | Proposed | Students photograph an unfamiliar object, compare AI *inferred* guesses against teacher-supervised reference internals, and discuss limits of 2D vision | 1st–3rd Year B.Tech Students |
| **4. Component & Material Comparison Lab** | Proposed | Using the **Compare Two Parts** tab to analyze why different materials (e.g., ABS plastic vs. copper vs. steel) are paired in one machine | STEM / Engineering Students |
| **5. Junior Mentoring & Architecture Walkthrough** | Proposed | Explaining REST APIs, `.env` security, and graceful fallbacks to 2nd-year students using the live codebase | 2nd-Year AI & DS Students |

---

## 8. Physical Facilities and Meaningful Labour Activities

Technology achieves lasting impact when paired with **meaningful physical participation** using realistic, low-cost institutional resources. All physical activities below are **proposed institutional initiatives** utilizing existing campus spaces rather than assuming new construction:

1. **Departmental "Everyday Engineering" Specimen Shelf *(Proposed)*:**
   - *Physical Resource Used:* One existing shelf/table in an AI & DS or Basic Engineering lab.
   - *Student Labour / Participation:* Students collect safely decommissioned, unplugged, non-hazardous household items (broken keyboards, mechanical clocks, bicycle chains/gears, dead tabletop fans), clean and label outer parts, and attach QR cards linking to digital breakdowns.
   - *Safety Rule:* No live mains-powered testing, no lithium battery puncturing, and faculty sign-off before any physical item is placed on display.

2. **Shared Student Demo Workstation *(Proposed)*:**
   - *Physical Resource Used:* Existing college lab PC during designated free hours.
   - *Student Labour / Participation:* Student volunteers maintain the local server setup, verify `.env` API limits, and assist peers or visiting school students in uploading photos and exploring 3D models.

3. **E-Waste Sorting & Material Tagging Drive *(Proposed)*:**
   - *Physical Resource Used:* Labeled collection bins in the department corridor.
   - *Student Labour / Participation:* Students sort retired campus peripherals (mice, cables, keyboards) for educational display first and route unusable items to the institution's authorized e-waste disposal partner.

4. **Maintenance & Resource Reuse Principles:**
   - Reuse existing college computers—WebGL `.glb` rendering runs in standard browsers without dedicated GPUs.
   - Store verified analyses in PostgreSQL *(planned Phase 4)* to avoid repeated paid LLM API calls for commonly studied objects, conserving both compute energy and API budget.

---

## 9. Practical Implementation Plan

This phased roadmap integrates both the completed software work and proposed institutional rollout at **Aditya College of Engineering**:

| Phase | Focus Area | Status | Key Deliverables & Activities |
| :---: | :--- | :--- | :--- |
| **Phase 1** | Requirement Analysis & Documentation | Completed | `PROJECT_SCOPE.md`, `SRS.md`, `TECH_STACK.md`, `DEVELOPMENT_PLAN.md`, `PHASE_1_REVIEW.md` |
| **Phase 2** | Interactive Frontend & 3D Viewer | Completed | Streamlit multi-page UI, 8 demo presets, 5 `.glb` models, Three.js WebGL viewer, 9 frontend tests |
| **Phase 3** | AI & Backend API Pipeline | Completed | FastAPI endpoints, `google-genai` (`gemini-4-hydrogen`) vision & structured JSON, `.env` config |
| **Phase 4** | PostgreSQL Persistence | Planned | SQLAlchemy ORM models (`AnalysisSession`, `ComponentItem`, `WorkingStep`, `QAMessage`) & persistent History |
| **Phase 5** | Interactive AI (Phase 6 Features) | Completed | Stateful Ask AI Q&A (`previous_interaction_id`), Component Comparison (`left_id`/`right_id`), Clear Chat, 12 backend/bridge tests |
| **Phase 6** | Institutional Pilot & SDG Activities | Proposed | Faculty review (AI & DS + Mechanical/ECE), 1 pilot classroom workshop, specimen shelf setup, student feedback survey |

---

## 10. Expected Outcomes and Impact

### 10.1 Benefits for Students
- Practical understanding of how everyday devices convert energy, combine materials, and integrate mechanical/electrical parts.
- Hands-on engineering skills in full-stack Python (FastAPI + Streamlit), multimodal Gemini AI, and automated testing.
- Healthy scientific skepticism—learning to distinguish observable evidence (*visible*) from probabilistic inference (*inferred*).

### 10.2 Benefits for the Institution (Aditya College of Engineering)
- A reusable, locally runnable interactive teaching aid requiring minimal infrastructure cost.
- Stronger interdisciplinary collaboration between AI & DS and core engineering branches (Mechanical/ECE).
- A concrete, documented B.Tech mini-project aligned with UN SDGs and outcome-based education (OBE).

### 10.3 Benefits for Society
- Safer, non-destructive engineering curiosity for school and college learners.
- Improved material awareness and reduced premature disposal/breakage of everyday household items.
- Accessible STEM exploration for learners without access to specialized physical lab kits.

---

## 11. Monitoring and Evaluation

Because no institutional pilot workshops have been conducted yet, the metrics below define an **honest evaluation framework** to measure impact once deployed:

| Evaluation Dimension | Measurable Indicator | Verification Method | Current Baseline / Target |
| :--- | :--- | :--- | :--- |
| **Software Reliability** | Automated test pass rate & crash-free UI flows | `pytest` (backend + bridge) and `AppTest` (frontend) | Currently **12/12** backend/bridge tests & **9/9** frontend tests passing |
| **Epistemic Transparency** | Percentage of analyses displaying *Visible* vs. *Inferred* badges & 3D non-exact disclaimers | Manual UI & JSON schema audit | Schema enforces `visibility` field on every component |
| **Learning Effectiveness** *(Proposed)* | Pre-test vs. post-test conceptual score gain | Short 5-question quiz in pilot workshop | Target: >= 25% average score improvement in pilot cohort |
| **Interactive Engagement** *(Proposed)* | Average Q&A turns and component comparisons per session | Backend session logs / PostgreSQL metrics (planned) | Target: >= 2 follow-up interactions per analyzed object |
| **Sustainability & Reuse** *(Proposed)* | Number of decommissioned objects cataloged for safe study | Inventory sheet maintained by student volunteers | Target: 10+ safe study specimens in initial semester pilot |

---

## 12. Sustainability and Future Scope

### 12.1 Technical, Economic, and Environmental Sustainability
- **Technical:** Decoupled FastAPI backend and Streamlit frontend with graceful local fallback ensures the application remains usable even without internet access or paid API credits.
- **Economic:** Relies entirely on open-source Python frameworks (`FastAPI`, `Streamlit`, `Pillow`, `Pydantic`, `Three.js`) and existing college computers, avoiding expensive licensing fees.
- **Environmental:** Adding **PostgreSQL & SQLAlchemy persistence** *(planned)* will cache completed object analyses so repeated classroom demos do not re-trigger redundant cloud LLM calls, reducing energy and API overhead.

### 12.2 Ethical, Accessibility, and Safety Considerations
- **Epistemic Honesty:** Never presenting inferred internal parts as guaranteed facts, and never claiming an illustrative 3D model is an exact scan.
- **Physical Safety:** Explicitly excluding live electrical repair or hazardous teardown instructions from system scope.
- **Privacy:** User-uploaded images are processed transiently in memory without third-party public sharing; API keys remain isolated in `.env` (excluded via `.gitignore`).
- **Accessibility & Inclusiveness:** Future iterations can add **regional language explanations** (e.g., Telugu/Hindi summaries), **keyboard/screen-reader accessibility refinements**, and **e-waste recyclability tags** per component material.

---

## 13. Conclusion

**"How Was It Made? — Reverse Engineer Everyday Objects"** demonstrates how a B.Tech AI & Data Science mini-project can go beyond technical novelty to serve real human and educational needs. By combining **Python FastAPI, Google Gemini (`gemini-4-hydrogen`), Streamlit, Pillow, Pydantic, and an interactive 3D GLB/Three.js viewer**, the system turns ordinary photographs into safe, transparent, interactive engineering lessons—and honestly communicates what is visible versus what is inferred.

Through a disciplined screening of all 17 UN Sustainable Development Goals, the project shows genuine alignment with **SDG 4 (Quality Education)**, **SDG 9 (Industry, Innovation, and Infrastructure)**, **SDG 12 (Responsible Consumption and Production)**, **SDG 10 (Reduced Inequalities)**, **SDG 8 (Decent Work and Economic Growth)**, and **SDG 17 (Partnerships for the Goals)**. Paired with realistic, student-led institutional activities at **Aditya College of Engineering**—such as a safe specimen study shelf, cross-department verification reviews, and planned PostgreSQL caching—the project offers a practical, ethical, and sustainable model for human-centered engineering education.
