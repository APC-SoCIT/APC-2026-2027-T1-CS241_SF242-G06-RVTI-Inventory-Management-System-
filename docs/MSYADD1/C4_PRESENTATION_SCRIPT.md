# RVTI Inventory Management System
## C4 Architecture Diagrams — Presentation & Defense Script

> **Diagram Version:** v4 (Current)
> **Framework:** C4 Model by Simon Brown
> **Reference Files:** `c4v4_level1.png` through `c4v4_level4.png`

---

## What is the C4 Model? *(Speaker Primer — say this before showing diagrams)*

> *"Before we walk through our architecture, let us first explain the C4 Model we used to document it.*
>
> *The **C4 Model**, created by Simon Brown, is a hierarchical framework for visualizing software architecture using four progressively detailed levels: **Context, Containers, Components, and Code**. Think of it like zooming into a map — you start at the country level, then the city, then the street, and finally the building floor plan.*
>
> *For the RVTI Inventory Management System, we present four levels. Each level reveals greater technical depth while remaining aligned with our Use Case and Swimlane diagrams. We are currently on **version 4** of our C4 documentation, which introduced key refinements — most notably restoring all four internal actors across every level to precisely align with our Use Case Diagram."*

---

## Level 1 — System Context Diagram
**Diagram Reference:** `c4v4_level1.png`

### 🎙️ Presentation Script

> **[Visual Cue: Display Level 1 — System Context Diagram]**
>
> *"We begin at the highest level of abstraction — the **System Context Diagram**.*
>
> *This diagram answers one fundamental question: **Who interacts with the RVTI system, and how?** We intentionally do not show any internal technical details here. This is purely about people and systems.*
>
> **[Point to the four Actor boxes at the top]**
>
> *We have four internal human actors — all of whom are RVTI employees who access the system via a web browser over **HTTPS**:*
>
> - *The **Head of Purchasing** is our primary power user. They manage the full inventory lifecycle: creating purchase orders, recording goods received, and monitoring stock levels.*
> - *The **Head of Sales** has a read-oriented role — they view current stock availability and review invoice-related data to support customer fulfillment.*
> - *The **Head of Accounting** accesses inventory valuation reports and PAS 2 compliance reports for financial auditing purposes.*
> - *The **Warehousing Officer** receives physical goods at the dock, reconciles them against purchase orders, and logs stock movement transactions.*
>
> **[Point to the central blue RVTI System box]**
>
> *At the center is the **RVTI Inventory Management System** itself — described here simply as a Frappe/ERPNext-based system with AI-assisted stock monitoring, duplicate purchase order detection, and human-in-the-loop purchasing recommendations. We intentionally do not detail what is inside it at this level.*
>
> **[Point to the Supplier box at the bottom]**
>
> *Finally, we have one external system: the **Supplier**. The RVTI system communicates outward to suppliers by sending purchase orders via Email. The Supplier has no direct login or access into our system — they are modeled as external to mark this boundary clearly.*
>
> **[Summarize]**
>
> *In summary, Level 1 establishes the **operational boundary** of our system — who can enter it, from which direction, using which protocol, and which entities are outside that boundary."*

### 💡 Defense Highlights
- All four actors are classified as **internal persons** — not external — because they are all RVTI employees with direct system access.
- The Supplier is the **only external party** and only receives outbound email; they have no inbound access, enforcing clear security boundaries.
- HTTPS is the uniform access protocol for all internal users, consistent with the deployment on Port 8000.

---

## Level 2 — Container Diagram
**Diagram Reference:** `c4v4_level2.png`

### 🎙️ Presentation Script

> **[Visual Cue: Display Level 2 — Container Diagram]**
>
> *"Now we zoom in one level deeper. The **Container Diagram** opens the black box of the RVTI system and shows the major **deployable units** — or containers — that make up the application. A 'container' in C4 terms is not necessarily a Docker container; it refers to any independently deployable unit such as a web application, database, or background service.*
>
> **[Trace the dashed boundary box labeled 'RVTI Inventory Management System (Docker / Cloud)']**
>
> *Everything enclosed in this dashed boundary represents what we own and deploy. All four internal actors — Purchasing, Sales, Accounting, and Warehousing — connect from outside this boundary via browser over HTTPS to the first container inside.*
>
> **[Point to Web Application]**
>
> *The **Web Application** — built on Frappe Framework v15 / ERPNext — is the entry point. It hosts the full user interface and core business logic for inventory management, purchasing, and reporting. This is what our users interact with in their browsers.*
>
> **[Point to AI Service on the left]**
>
> *To its left is the **AI Service** — a standalone Python microservice. The Web Application calls this service via **REST/HTTP** whenever it needs AI-powered analysis: identifying slow-moving stock, detecting duplicate purchase orders, and generating human-in-the-loop purchasing recommendations. It operates as a separate container so that AI processing does not block the main application.*
>
> **[Point to Redis and Background Worker on the right]**
>
> *On the right side, we have two supporting containers:*
> - ***Redis** acts as a dual-purpose layer: it caches active user sessions for fast retrieval and manages the background task queue.*
> - *The **Background Worker** — a Frappe Worker process — consumes tasks dispatched from Redis. This handles long-running operations like scheduled report generation and batch jobs, ensuring the Web Application remains responsive to users.*
>
> **[Point to the Database at the bottom]**
>
> *At the foundation is the **Database** — running on **MariaDB**. Every container that needs persistent data reads from or writes to this single database store: the Web Application, Background Worker, and AI Service all communicate via SQL queries over the internal Docker network.*
>
> **[Summarize]**
>
> *Level 2 reveals our **containerized microservice architecture**. Each container has a clear responsibility, and all internal communication is isolated within the Docker network — only Port 8000 is exposed to end users."*

### 💡 Defense Highlights
- **Separation of Concerns:** The AI Service is completely decoupled from the Web Application — it can be updated, scaled, or replaced independently.
- **Async Design:** The Redis + Background Worker pattern ensures heavy operations (report generation, AI batch analysis) never degrade the real-time user experience.
- **Network Security:** All inter-container communication runs over the internal Docker network. Only the Web Application is reachable from the public browser.

---

## Level 3 — Component Diagram
**Diagram Reference:** `c4v4_level3.png`

### 🎙️ Presentation Script

> **[Visual Cue: Display Level 3 — Component Diagram]**
>
> *"Level 3 is our most detailed architectural view. The **Component Diagram** opens the Web Application container and maps out the individual **modules — or components — inside it**, showing precisely which actor uses which component and how each component interacts with external containers like the Database and AI Service.*
>
> **[Point to the seven component boxes inside the Web Application boundary]**
>
> *There are seven functional components within the Web Application:*
>
> **[Point to User Account Module]**
>
> *First — the **User Account Module**, built on Frappe Auth. This is the foundational security layer. Every single one of our four actors — Purchasing, Warehousing, Accounting, and Sales — must pass through this component to log in, manage their session, and receive their role-based access permissions. It validates credentials directly against the MariaDB database.*
>
> **[Point to Inventory & Pricing Module]**
>
> *Second — the **Inventory & Pricing Module**, implemented using Frappe Stock and Price Rules. This is exclusively accessed by the **Head of Purchasing**. It manages the item master catalog, including SKU assignments, product prices, standard stock levels, and reorder threshold configurations. It reads and writes directly to the database.*
>
> **[Point to Procurement & Receiving Module]**
>
> *Third — the **Procurement & Receiving Module**, built on Frappe Buying and Stock Entry. Again accessed by the **Head of Purchasing** for creating and managing purchase orders, and by the **Warehousing Officer** for Goods Receipt Note processing. This component also handles duplicate PO detection flags before a purchase order is committed.*
>
> **[Point to Stock Monitoring Module]**
>
> *Fourth — the **Stock Monitoring Module**, powered by the Frappe Stock Ledger. This is the **Warehousing Officer's** primary tool. It provides real-time visibility into stock levels across all warehouse locations, maintains a full movement history, and triggers threshold-based stock alerts when inventory falls below reorder points.*
>
> **[Point to AI Assistant Connector (HITL)]**
>
> *Fifth — the **AI Assistant Connector (HITL)**, implemented as a Python REST Client. This is the internal bridge between the Web Application and the external AI Service container. When the Head of Purchasing requests AI-powered recommendations, this component fetches relevant stock data from the database and submits it to the AI Service via REST/HTTP. The recommendations returned are then presented to the user for human review and approval — this is the essence of our **Human-in-the-Loop** design.*
>
> **[Point to Inventory & Stock Availability Inquiry]**
>
> *Sixth — the **Inventory & Stock Availability Inquiry** module, a read-only Frappe Stock Module view. This is specifically scoped to the **Head of Sales**, giving them access to current stock availability and the item catalog — but with no write permissions. This enforces strict role separation between purchasing operations and sales coordination.*
>
> **[Point to Stock Analysis & Reporting]**
>
> *And seventh — **Stock Analysis & Reporting**, built on Frappe Reports. The **Head of Accounting** uses this component to generate inventory status reports, identify non- and slow-moving items, and produce PAS 2 inventory valuation outputs for financial compliance. It queries the database and produces exportable report files.*
>
> **[Step back and summarize the actor-to-module mapping]**
>
> *To summarize who accesses what — here is the full actor-to-module mapping this diagram encodes:*
>
> | Actor | Components Accessed |
> |:---|:---|
> | Head of Purchasing | User Account, Inventory & Pricing, Procurement & Receiving, AI Connector |
> | Warehousing Officer | User Account, Stock Monitoring, Procurement & Receiving (GRN) |
> | Head of Accounting | User Account, Stock Analysis & Reporting |
> | Head of Sales | User Account, Inventory & Stock Availability Inquiry |
>
> *This actor-module mapping is what makes RBAC enforceable — each role is explicitly wired to only the components they need."*

### 💡 Defense Highlights
- **HITL Architecture:** The AI Connector is deliberately a component *inside* the Web Application that calls an *external* AI Service container. This maintains the human review step as a required application workflow, not an optional bypass.
- **Read-Only Sales Access:** The Head of Sales is wired only to the Inventory & Stock Availability Inquiry (read-only) — they cannot modify stock, pricing, or purchase orders by design.
- **PAS 2 Compliance at Component Level:** Valuation logic is enforced in the Inventory & Pricing Module and surfaces in the Stock Analysis & Reporting component, creating an end-to-end audit-safe pipeline.

---

## Level 4 — Deployment Diagram
**Diagram Reference:** `c4v4_level4.png`

### 🎙️ Presentation Script

> **[Visual Cue: Display Level 4 — Deployment Diagram]**
>
> *"Finally, Level 4 — the **Deployment Diagram** — maps our containers onto their real-world physical and virtual infrastructure. This answers the question: **where does everything actually run?***
>
> **[Point to the top box: Client Device]**
>
> *At the top, we have the **Client Device** — an office workstation running any standard browser: Chrome, Edge, or Firefox. This is where all four of our internal users sit. They open their browser and connect to the system. The only required configuration on their end is network access — there is no desktop application to install.*
>
> **[Trace the HTTPS arrow downward to Port 8000]**
>
> *Their browser connects via **HTTPS on Port 8000** — the single, controlled entry point into our system. All user traffic flows through this single port.*
>
> **[Point to the outer server boundary: Cloud / RVTI Office Server — Linux Server]**
>
> *That connection arrives at the **Cloud / RVTI Office Server**, running on a Linux operating system. This server hosts our entire application stack.*
>
> **[Point to the inner boundary: Docker Environment]**
>
> *Inside the server, all of our containers run within a **Docker Environment**. This means every service is isolated, portable, and reproducible. Let us walk through what is deployed inside Docker:*
>
> - *The **Web Application** — Frappe/ERPNext — receives browser traffic on Port 8000 and serves the UI and all business logic. This is the central hub of our deployment.*
> - *The **AI Service** — a Python FastAPI microservice — is called by the Web Application via REST/HTTP over the internal Docker network. It is never directly reachable from the browser or external internet.*
> - *The **Redis** container — version 7 — handles session caching and background task queuing via TCP on the internal Docker network.*
> - *The **Background Worker** — a Frappe Worker process — consumes tasks from Redis over TCP and commits results and generated reports back to the database via SQL.*
> - *At the base sits the **Database** — **MariaDB version 10.6** — which stores all persistent application data: inventory records, stock entries, purchase orders, GRNs, user accounts, audit logs, and generated reports.*
>
> **[Summarize networking]**
>
> *From a networking perspective, note the clean separation:*
> - *Only **Port 8000** is externally exposed for browser traffic.*
> - *All container-to-container communication — AI Service, Redis, Background Worker, Database — runs strictly over the **internal Docker network**, never exposed to the outside world.*
>
> **[Close Level 4]**
>
> *This deployment architecture ensures our application is secure, containerized, and infrastructure-agnostic — it can run equally in a cloud environment or on a dedicated on-premises RVTI office server with minimal configuration changes."*

### 💡 Defense Highlights
- **Single Exposed Port:** Only Port 8000 is externally visible — all other inter-service communication is Docker-network-internal.
- **Docker Portability:** The entire stack can be migrated from cloud to on-premises (or vice versa) by re-running the same Docker configuration, with no application code changes.
- **MariaDB 10.6:** Selected for full Frappe/ERPNext compatibility and its strong support for `utf8mb4` encoding, required for Philippine multilingual inventory data.

---

## Full C4 Summary — Version 4 Key Changes

> *"Before we close, it is important to note that this is **version 4** of our C4 documentation. The key architectural change in v4 was restoring all four internal actors — Head of Purchasing, Head of Sales, Head of Accounting, and Warehousing Officer — as `«person»` actors with direct HTTPS access in both the Context and Container diagrams.*
>
> *In previous versions, some actors were incorrectly classified as external. Version 4 corrects this to precisely match our Use Case Diagram and Swimlane Activity Diagrams, ensuring full traceability from business requirements down to deployment architecture."*

---

## Anticipated Panel Questions & Defensible Answers

**Q1: Why use Frappe/ERPNext instead of building a custom system from scratch?**
> *"Frappe v15 provides a production-ready foundation that includes MariaDB ORM, role-based access control, a background worker infrastructure, built-in audit logging, and a REST API framework. This allowed our team to focus engineering effort on the RVTI-specific business logic — such as PAS 2 valuation enforcement, duplicate PO detection, and AI integration — rather than rebuilding infrastructure primitives. The `inventory_app` module extends Frappe cleanly as a custom application without modifying the core framework."*

**Q2: Why is the AI modeled as a separate Container (Level 2) and not as a component inside the Web Application?**
> *"The AI Service is a distinct deployable unit with its own Python runtime, library dependencies, and computational resource profile. Modeling it as a separate container at Level 2 reflects the reality that it can be independently scaled, updated, or replaced without redeploying the Web Application. At Level 3, we show the AI Assistant Connector component as the interface bridge — maintaining a clean boundary between the Frappe application logic and the Python AI service."*

**Q3: What is the purpose of Redis in your architecture? Isn't it redundant since MariaDB handles persistence?**
> *"Redis and MariaDB serve complementary and non-overlapping purposes. MariaDB provides durable, relational, ACID-compliant persistence for business data. Redis provides ephemeral, high-speed, in-memory storage for two specific functions: session token caching — so every authenticated request does not require a full database query — and background task queuing — so the Web Application can dispatch asynchronous jobs without blocking the HTTP response cycle. Together, they make the system both fast and reliable."*

**Q4: How does the C4 model connect to your Swimlane diagrams?**
> *"Each Swimlane diagram documents the business process workflow for a specific use case. The C4 diagrams document the technical architecture that implements those workflows. Specifically: the actors in Level 1 match the swimlane partitions in the activity diagrams; the components in Level 3 correspond to the RVTI System lane actions in each swimlane; and the containers in Level 2 show the infrastructure that executes those system-lane actions. Together, they provide a complete picture from business requirement to technical deployment."*

**Q5: Why is only Port 8000 exposed in your Level 4 deployment, and is that secure?**
> *"Port 8000 is the standard Frappe development and production port. In a production deployment, this would sit behind an **Nginx reverse proxy** handling SSL/TLS termination. For our academic deployment context, the DevContainer environment forwards and publishes Port 8000 directly. All internal container communication — AI Service, Redis, Background Worker, Database — is isolated to the Docker internal network and is not reachable from any external interface, which satisfies standard container security practice."*

---

## Speaker Closing Statement

> *"To summarize our C4 architecture: we designed the RVTI Inventory Management System with four clearly defined architectural layers.*
>
> *At the **context level**, four RVTI departments interface with a single unified system that communicates outward only to external suppliers.*
>
> *At the **container level**, we have a clean microservice split: a Frappe Web Application as the core, a Python AI Service for intelligent stock analysis, Redis for performance and async processing, a Background Worker for non-blocking operations, and MariaDB as the single persistent data store.*
>
> *At the **component level**, seven business modules are precisely mapped to user roles, enforcing RBAC at the architectural design level — not just at runtime.*
>
> *And at the **deployment level**, everything runs within a portable Docker environment on a Linux server with a single, controlled HTTPS entry point.*
>
> *This architecture is secure, scalable, maintainable, and directly traceable to every business requirement we documented in our Use Case and Swimlane diagrams. Thank you — we are ready for your questions."*
