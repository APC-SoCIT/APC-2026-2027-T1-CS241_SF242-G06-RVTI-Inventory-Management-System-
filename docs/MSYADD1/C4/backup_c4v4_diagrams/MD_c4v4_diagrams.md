# C4 Diagrams – RVTI Inventory Management System (v4)

> **Updated from v3** to restore all 4 internal actors across all diagram levels,
> aligning with the Use Case Diagram (UCD) and Swimlane Diagrams.
>
> **Key Changes from v3:**
> - **Level 1 (System Context):** All 4 internal users (Head of Purchasing, Head of Sales, Head of Accounting, Warehousing Officer) are now `Person(...)` with **direct HTTPS access** to the system. No longer marked as `Person_Ext`.
> - **Level 2 (Containers):** Grouped under **"RVTI Internal Users"** — all 4 actors access the Web Application via browser (HTTPS).
> - **Level 3 (Components):** Each actor is now mapped to their **specific modules**:
>   - **Head of Purchasing** → Procurement & Receiving, Inventory & Pricing, AI Assistant Connector (HITL)
>   - **Warehousing Officer** → Stock Monitoring, Procurement & Receiving (GRN)
>   - **Head of Accounting** → Stock Analysis & Reporting (PAS 2 Valuation)
>   - **Head of Sales** → Inventory & Stock Availability Inquiry
>   - **All actors** → User Account Module (Login / Logout / Auth)

---

## Level 1 – System Context

![Level 1 – System Context](c4v4_level1.png)

**Source:** [`c4v4_level1.dot`](c4v4_level1.dot)

---

## Level 2 – Container Diagram

![Level 2 – Container Diagram](c4v4_level2.png)

**Source:** [`c4v4_level2.dot`](c4v4_level2.dot)

---

## Level 3 – Component Diagram

![Level 3 – Component Diagram](c4v4_level3.png)

**Source:** [`c4v4_level3.dot`](c4v4_level3.dot)

---

## Actor–Module Mapping Summary

| Actor                  | Modules Accessed                                              |
|------------------------|---------------------------------------------------------------|
| Head of Purchasing     | User Account, Procurement & Receiving, Inventory & Pricing, AI Connector |
| Warehousing Officer    | User Account, Stock Monitoring, Procurement & Receiving (GRN) |
| Head of Accounting     | User Account, Stock Analysis & Reporting (PAS 2)             |
| Head of Sales          | User Account, Inventory & Stock Availability Inquiry         |

---

## Architectural Rationale: AI as a Container/Service vs. Actor

A common question in architecture reviews is: *"Why is the AI not modeled as an Actor?"*

1. **C4 Model Specification (Simon Brown):**
   - In the C4 model, an **Actor (`Person`)** represents a **human user** (roles, personas, human stakeholders). Software services, scripts, and machine learning models are strictly prohibited from being modeled as `Person` actors.
2. **Human-in-the-Loop (HITL) Design:**
   - The AI in the RVTI system is **not an autonomous decision-maker**. It does not independently issue purchase orders or alter inventory balances.
   - It functions as an **advisory and predictive service**: it analyzes stock movements, flags duplicate POs, and generates recommendation options.
   - The **Head of Purchasing** remains the authoritative human actor who reviews, approves, and commits any action recommended by the AI.
3. **Representation Across C4 Layers:**
   - **Level 1 (System Context):** Described as an internal capability of the core system (*"...with AI-assisted stock monitoring, duplicate PO detection, and recommendations (HITL)"*).
   - **Level 2 (Containers):** Modeled as an internal container: **`AI Service` [Python]**, communicating via REST/HTTP with the Web Application.
   - **Level 3 (Components):** Modeled as an internal component: **`AI Assistant Connector (HITL)` [Python REST Client]**, which interfaces with the AI Service and presents suggestions to the human user.

---

> **Rendering:** All PNGs are generated from `.dot` source files using Graphviz (`dot -Tpng`).
> To re-render after edits:
> ```powershell
> $dot = "C:\Program Files\Graphviz\bin\dot.exe"
> $dir = "docs\MSYADD1\C4\backup_c4v4_diagrams"
> & $dot -Tpng "$dir\c4v4_level1.dot" -o "$dir\c4v4_level1.png"
> & $dot -Tpng "$dir\c4v4_level2.dot" -o "$dir\c4v4_level2.png"
> & $dot -Tpng "$dir\c4v4_level3.dot" -o "$dir\c4v4_level3.png"
> ```
