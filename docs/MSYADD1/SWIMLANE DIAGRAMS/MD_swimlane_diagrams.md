# RVTI Inventory Management System
## Swimlane Diagrams (Activity Diagrams) — Updated & Defended

> **Diagram Version:** Post-Defense Refinements (Current)  
> **Format:** Standard UML Activity Diagrams with Swimlanes (PlantUML `.puml` & draw.io compatible)  
> **Location:** `docs/MSYADD1/SWIMLANE DIAGRAMS/Current SWIMLANE DIAGRAMS/`  
> **Archive Folder:** `docs/MSYADD1/SWIMLANE DIAGRAMS/not the swimlanes/`

---

## Summary of Defense Improvements & Refinements

Based on thesis defense panel feedback and workflow clarifications, the following systematic adjustments have been applied across all diagrams:

1. **Terminology Standardization ("Present" ➔ "Display"):**
   - In accordance with UI/UX architectural conventions, all instances of the action word **"Present"** (e.g., *"Present dashboard"*, *"Present inventory records"*, *"Present suggestion"*) have been replaced with **"Display"**.

2. **UC-01 Manage User:**
   - Standardized user self-registration, admin user provisioning, validation checks for missing fields and existing accounts, and automated session termination / token cleanup upon logout.

3. **UC-02 Acknowledge GRN (Handling Mismatched / Damaged Goods):**
   - **Panel Question:** *"What will happen if the item does not match?"*
   - **Implemented Workflow:** If delivered items, specifications, or quantities do **not** match the Purchase Order:
     - Line-item discrepancy and reject counts are recorded on the GRN.
     - Warehousing Officer routes non-matching / damaged items **back to the warehouse quarantine holding area** for supplier return / replacement.
     - The GRN is saved with discrepancy status, and inventory is incremented **only for accepted matching goods**.
     - System triggers a notification to Purchasing for supplier RMA (Return Merchandise Authorization).

4. **UC-03 Manage Inventory (Additive Stock Accumulation Logic):**
   - **Panel Question:** *"If I order 10 items, what happens, and if I then order another 10, does the total become 20?"*
   - **Implemented Workflow:** The inventory ledger explicitly calculates cumulative stock balance:
     $$\text{New Total} = \text{Current Stock} + \text{Incoming Quantity}$$
     *(e.g., Initial Balance: 0 + 10 = 10; Subsequent Intake: 10 + 10 = 20 total stock balance).*
   - System updates the inventory ledger, persists the new balance, and triggers AI reorder threshold monitoring.

5. **UC-04 Create Purchase Order (Draft Revision & Loopback):**
   - **Panel Question:** *"If I am going to accept the edit? If NO go back."*
   - **Implemented Workflow:** During PO revision, an explicit decision node **"Accept the edit?"** evaluates the updated draft. If the Head of Purchasing selects **"No - go back"**, the workflow loops back directly to edit purchase order line items until the draft is satisfactory, preventing premature rejection or dead ends.

6. **UC-05 Generate Sales Invoice (Create Sales Detail & Stock Block Loopback):**
   - **Panel Question:** *"Create Sales detail" & "Block sales generation need to loop back."*
   - **Implemented Workflow:** Head of Sales creates sales details with customer, line items, and requested quantities. The system queries live inventory. If stock is insufficient, the system **blocks invoice generation**, displays an out-of-stock warning, and **loops back** to allow the user to adjust quantities, substitute items, or split the sale.

7. **UC-06 Manage Reports (Direct Querying without Mandatory Compilation):**
   - **Panel Question:** *"The Compile step is optional / does not have to be compile."*
   - **Implemented Workflow:** Replaced computational "Compile" terminology with database-driven **"Query and retrieve matching records"**. AI analytical compilation is modeled as an **optional analytical branch** rather than a blocking compilation requirement.

---

## Diagram 01: UC-01 Manage User

**Rendered Diagram:** [`01_Manage_Users.png`](Current%20SWIMLANE%20DIAGRAMS/01_Manage_Users.png)

![UC-01 Manage User](Current%20SWIMLANE%20DIAGRAMS/01_Manage_Users.png)

### PlantUML Source Code (draw.io compatible)
```plantuml
@startuml 01_Manage_Users
skinparam defaultFontName Arial
skinparam defaultFontSize 12
skinparam activity {
  BackgroundColor White
  BorderColor Black
  FontSize 12
  FontColor Black
  BorderThickness 1.5
  ArrowColor Black
  ArrowThickness 1.2
}
skinparam swimlane {
  BorderColor Black
  BorderThickness 1.8
  TitleFontSize 14
  TitleFontStyle bold
  TitleFontColor Black
}
skinparam diamond {
  BackgroundColor White
  BorderColor Black
  FontSize 11
  FontColor Black
  BorderThickness 1.5
}

title UC-01: Manage User

|User|
start
:Choose Login or Register;

|RVTI Inventory Management System|
:Request required credentials\nor registration details;

|User|
:Enter required information;

|RVTI Inventory Management System|
:Validate submitted information;
if (Login\nor Register?) then (Login)
  if (Are\ncredentials\nvalid?) then (Yes)
    :Grant access to authorized modules;
    :Display dashboard;
  else (No)
    :Deny access;
    :Allow user to retry;
  endif
else (Register)
  if (Required\nregistration information\nmissing?) then (Yes)
    :Prompt user to\ncomplete missing fields;
    |User|
    :Complete missing fields;
    |RVTI Inventory Management System|
    :Validate submitted\ninformation;
  else (No)
  endif
  if (Does\naccount\nexist?) then (Yes)
    :Block registration;
    :Prompt user to correct\naccount information;
    |User|
    :Correct account\ninformation;
    |RVTI Inventory Management System|
    :Validate submitted\ninformation;
  else (No)
    :Store new account;
    :Display account confirmation;
  endif
endif

|User|
if (Logout\nand/or session\ntimeout?) then (Yes)
  |RVTI Inventory Management System|
  :Terminate session;
  :Clear cached session data;
  :Return user to login page;
  stop
else (No)
  stop
endif
@enduml
```

---

## Diagram 02: UC-02 Acknowledge GRN (Goods Received Note)

**Rendered Diagram:** [`02_Acknowledge_GRN.png`](Current%20SWIMLANE%20DIAGRAMS/02_Acknowledge_GRN.png)

![UC-02 Acknowledge GRN](Current%20SWIMLANE%20DIAGRAMS/02_Acknowledge_GRN.png)

### Key Workflow Highlights
- **Actor:** Warehousing Officer (physically inspects docks and reconciles manifests).
- **Presentation Word:** Changed to *"Display related purchase order and delivered-item information"*.
- **Handling Mismatch / Discrepancy:** If delivered goods do not match PO or are damaged, non-matching goods are routed **back to the warehouse quarantine holding area** for vendor return, and the GRN is saved with discrepancy notes while updating inventory only for accepted items.

### PlantUML Source Code (draw.io compatible)
```plantuml
@startuml 02_Acknowledge_GRN
skinparam defaultFontName Arial
skinparam defaultFontSize 12
skinparam activity {
  BackgroundColor White
  BorderColor Black
  FontSize 12
  FontColor Black
  BorderThickness 1.5
  ArrowColor Black
  ArrowThickness 1.2
}
skinparam swimlane {
  BorderColor Black
  BorderThickness 1.8
  TitleFontSize 14
  TitleFontStyle bold
  TitleFontColor Black
}
skinparam diamond {
  BackgroundColor White
  BorderColor Black
  FontSize 11
  FontColor Black
  BorderThickness 1.5
}

title UC-02: Acknowledge GRN (Goods Received Note)

|Warehousing Officer|
start
:Receive delivered goods\nat warehouse dock;
:Select Acknowledge GRN;

|RVTI Inventory Management System|
:Display related purchase order\nand delivered-item information;

|Warehousing Officer|
:Check delivered items and\nquantities against purchase order;
:Inspect physical condition\nof shipment;

if (Delivered\nitems & quantities\nmatch purchase order?) then (Yes)
  :Confirm accepted quantities;
  |RVTI Inventory Management System|
  :Save GRN (Goods Received Note);
  :Link GRN to purchase order;
  :Record acknowledgment time;
  :Update inventory\n(+accepted stock balance);
  stop
else (No)
  |RVTI Inventory Management System|
  :Flag line-item discrepancy\nand reject count;
  |Warehousing Officer|
  :Resolve discrepancy remarks;
  :Route non-matching / rejected\nitems back to warehouse holding area\nfor vendor return;
  |RVTI Inventory Management System|
  :Save GRN with discrepancy status;
  :Link GRN to purchase order;
  :Record acknowledgment time;
  :Update inventory\n(only for accepted matching stock);
  stop
endif
@enduml
```

---

## Diagram 03: UC-03 Manage Inventory

**Rendered Diagram:** [`03_Manage_Inventory.png`](Current%20SWIMLANE%20DIAGRAMS/03_Manage_Inventory.png)

![UC-03 Manage Inventory](Current%20SWIMLANE%20DIAGRAMS/03_Manage_Inventory.png)

### Key Workflow Highlights
- **Stock Accumulation Logic:** Clearly demonstrates additive stock calculations ($0 + 10 = 10$, subsequent $+ 10 = 20$).
- **Presentation Word:** Changed to *"Display inventory records and current stock levels"* and *"Display updated inventory records and final stock balance"*.
- **AI Integration:** Continuous evaluation of stock thresholds to trigger restock or duplicate order flags.

### PlantUML Source Code (draw.io compatible)
```plantuml
@startuml 03_Manage_Inventory
skinparam defaultFontName Arial
skinparam defaultFontSize 12
skinparam activity {
  BackgroundColor White
  BorderColor Black
  FontSize 12
  FontColor Black
  BorderThickness 1.5
  ArrowColor Black
  ArrowThickness 1.2
}
skinparam swimlane {
  BorderColor Black
  BorderThickness 1.8
  TitleFontSize 14
  TitleFontStyle bold
  TitleFontColor Black
}
skinparam diamond {
  BackgroundColor White
  BorderColor Black
  FontSize 11
  FontColor Black
  BorderThickness 1.5
}

title UC-03: Manage Inventory

|Head of Purchasing / Warehousing Officer|
start
:Select Manage Inventory;

|RVTI Inventory Management System|
:Display inventory records\nand current stock levels;

|Head of Purchasing / Warehousing Officer|
:Choose to add, edit,\nor record incoming stock;
:Enter item information and\nintake quantity (e.g., +10 items);

|RVTI Inventory Management System|
:Validate the entry;
if (Inventory\ndata valid?) then (No)
  :Prompt user to correct\nthe information;
  |Head of Purchasing / Warehousing Officer|
  :Correct inventory\ninformation;
  |RVTI Inventory Management System|
  :Validate the\nentry;
else (Yes)
endif

:Calculate accumulated inventory total:\n**New Total = Current Stock + Incoming Quantity**\n*(e.g., Initial: 0 + 10 = 10; Second Intake: 10 + 10 = 20)*;
:Save approved\ninventory change;

|AI Assistant|
if (Reorder\nor duplicate flag\nneeded?) then (Yes)
  :Flag item for\nreorder or duplicate review;
  |Head of Purchasing / Warehousing Officer|
  :Review AI-generated\nflag;
  if (Confirm\nAI-suggested\nchange?) then (Yes)
    |RVTI Inventory Management System|
    :Save approved\ninventory change;
  else (No)
    :Do not apply AI-\nsuggested change;
  endif
else (No)
endif

|RVTI Inventory Management System|
if (Stock\nbelow reorder\nthreshold?) then (Yes)
  :Flag low stock alert;
  :Save approved\ninventory change;
else (No)
endif
:Display updated inventory records\nand final stock balance (e.g., 20);
stop
@enduml
```

---

## Diagram 04: UC-04 Create Purchase Order

**Rendered Diagram:** [`04_Create_Purchase_Order.png`](Current%20SWIMLANE%20DIAGRAMS/04_Create_Purchase_Order.png)

![UC-04 Create Purchase Order](Current%20SWIMLANE%20DIAGRAMS/04_Create_Purchase_Order.png)

### Key Workflow Highlights
- **Presentation Word:** Changed to *"Display suggestion to Head of Purchasing"*.
- **Edit Revision Loopback:** Explicit decision node *"Accept the edit?"*. If the buyer is dissatisfied (*"No - go back"*), the flow loops back to edit draft line items rather than discarding the transaction.

### PlantUML Source Code (draw.io compatible)
```plantuml
@startuml 04_Create_Purchase_Order
skinparam defaultFontName Arial
skinparam defaultFontSize 12
skinparam activity {
  BackgroundColor White
  BorderColor Black
  FontSize 12
  FontColor Black
  BorderThickness 1.5
  ArrowColor Black
  ArrowThickness 1.2
}
skinparam swimlane {
  BorderColor Black
  BorderThickness 1.8
  TitleFontSize 14
  TitleFontStyle bold
  TitleFontColor Black
}
skinparam diamond {
  BackgroundColor White
  BorderColor Black
  FontSize 11
  FontColor Black
  BorderThickness 1.5
}

title UC-04: Create Purchase Order

|Head of Purchasing|
start
:Stock falls below reorder threshold\nor manually initiate purchase order;

|AI Assistant|
:Generate initial order suggestion\n(recommended items, quantities, supplier);

|RVTI Inventory Management System|
:Display suggestion to\nHead of Purchasing;

|Head of Purchasing|
:Review suggested items,\nquantities, and supplier;

if (Are\nchanges\nneeded?) then (Yes)
  repeat
    :Edit purchase order\n(adjust quantities, items, or supplier);
    |RVTI Inventory Management System|
    :Update the draft;
    :Display updated\npurchase order draft;
    |Head of Purchasing|
    :Review updated\npurchase order;
  repeat while (Accept the edit?) is (No - go back)
  ->Yes;
else (No)
endif

if (Approve\nand submit?) then (Yes)
  :Approve and submit\norder;
  |RVTI Inventory Management System|
  :Record finalized purchase\norder (Status: Submitted);
  stop
else (No)
  |RVTI Inventory Management System|
  :Save as unsubmitted draft\nor discard order;
  stop
endif
@enduml
```

---

## Diagram 05: UC-05 Generate Sales Invoice

**Rendered Diagram:** [`05_Generate_Sales_Invoice.png`](Current%20SWIMLANE%20DIAGRAMS/05_Generate_Sales_Invoice.png)

![UC-05 Generate Sales Invoice](Current%20SWIMLANE%20DIAGRAMS/05_Generate_Sales_Invoice.png)

### Key Workflow Highlights
- **Create Sales Detail:** Explicit action node in the sales actor lane.
- **Stock Shortage Loopback:** If stock is insufficient, the system displays an out-of-stock warning, blocks invoice generation, and **loops back** to allow the user to adjust sales details (reduce quantities, substitute items, or split order).

### PlantUML Source Code (draw.io compatible)
```plantuml
@startuml 05_Generate_Sales_Invoice
skinparam defaultFontName Arial
skinparam defaultFontSize 12
skinparam activity {
  BackgroundColor White
  BorderColor Black
  FontSize 12
  FontColor Black
  BorderThickness 1.5
  ArrowColor Black
  ArrowThickness 1.2
}
skinparam swimlane {
  BorderColor Black
  BorderThickness 1.8
  TitleFontSize 14
  TitleFontStyle bold
  TitleFontColor Black
}
skinparam diamond {
  BackgroundColor White
  BorderColor Black
  FontSize 11
  FontColor Black
  BorderThickness 1.5
}

title UC-05: Generate Sales Invoice

|Head of Sales / Head of Accounting|
start
:Select Generate Sales Invoice\nfor a finalized sale;

repeat
  :Create sales detail\n(select customer, items sold, and quantities);
  |RVTI Inventory Management System|
  :Check required inventory\nfor selected line items;
  if (Is Stock\nsufficient?) then (No - Block invoice generation)
    :Display out-of-stock warning;
    |Head of Sales / Head of Accounting|
    :Adjust sale details\n(reduce quantity, substitute item, or split sale);
  else (Yes)
    break
  endif
repeat while (Retry validation)

|Head of Sales / Head of Accounting|
:Confirm invoice details\nand customer billing terms;

|RVTI Inventory Management System|
:Generate invoice document\n(assign unique Invoice Number);
:Record invoice\nin transaction ledger;
:Adjust inventory for\noutgoing stock (-sold quantity);
:Display invoice\navailable to save or print;
stop
@enduml
```

---

## Diagram 06: UC-06 Manage Reports

**Rendered Diagram:** [`06_Manage_Reports.png`](Current%20SWIMLANE%20DIAGRAMS/06_Manage_Reports.png)

![UC-06 Manage Reports](Current%20SWIMLANE%20DIAGRAMS/06_Manage_Reports.png)

### Key Workflow Highlights
- **Presentation Word:** Changed to *"Display available report types and filter parameters"* and *"Display completed report"*.
- **Direct Database Querying:** Replaced *"Compile"* with *"Query and retrieve matching records from inventory and transaction database"*.
- **Optional AI Analytics:** Analytical computing (stock turnover velocity, aging, anomaly flags) is modeled as an optional non-blocking enhancement.

### PlantUML Source Code (draw.io compatible)
```plantuml
@startuml 06_Manage_Reports
skinparam defaultFontName Arial
skinparam defaultFontSize 12
skinparam activity {
  BackgroundColor White
  BorderColor Black
  FontSize 12
  FontColor Black
  BorderThickness 1.5
  ArrowColor Black
  ArrowThickness 1.2
}
skinparam swimlane {
  BorderColor Black
  BorderThickness 1.8
  TitleFontSize 14
  TitleFontStyle bold
  TitleFontColor Black
}
skinparam diamond {
  BackgroundColor White
  BorderColor Black
  FontSize 11
  FontColor Black
  BorderThickness 1.5
}

title UC-06: Manage Reports

|HP / HS / HA / WO|
start
:Select Manage Reports;

|RVTI Inventory Management System|
:Display available report types\nand filter parameters;

|HP / HS / HA / WO|
:Select required report type\nand filters (dates, warehouse, category);

|RVTI Inventory Management System|
:Query and retrieve matching records\nfrom inventory and transaction database;

if (Include optional\nAI analytics?) then (Yes)
  |AI Assistant|
  :Compute turnover trends\nand flag critical / slow-moving items;
  |RVTI Inventory Management System|
else (No)
endif

if (Required\nreport data\ncomplete?) then (Yes)
  :Generate structured report tables\nand valuation summaries;
  :Display completed report;
  |HP / HS / HA / WO|
  :View, export, or print report;
  stop
else (No)
  |RVTI Inventory Management System|
  :Do not produce partial report;
  :Prompt user to retry\nafter adjusting filters;
  stop
endif
@enduml
```

---

## Folder Organization Guide

The swimlane diagrams folder is structured as follows:

```
docs/MSYADD1/SWIMLANE DIAGRAMS/
├── Current SWIMLANE DIAGRAMS/            <-- Current, updated diagrams (01-06)
│   ├── 01_Manage_Users.png
│   ├── 02_Acknowledge_GRN.png
│   ├── 03_Manage_Inventory.png
│   ├── 04_Create_Purchase_Order.png
│   ├── 05_Generate_Sales_Invoice.png
│   └── 06_Manage_Reports.png
├── not the swimlanes/                    <-- Archived older swimlanes
│   ├── OLD_Redefese Swimlane Diagrams/   (Legacy UC1-UC6 redefense diagrams)
│   └── v1_pre_defense_swimlanes/         (Pre-defense snapshot of 01-06)
└── MD_swimlane_diagrams.md               <-- This documentation & PlantUML source
```
