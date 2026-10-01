# Use Case Diagram - RVTI Inventory Management System

---

## PlantUML Source

@startuml
left to right direction
skinparam packageStyle rectangle
skinparam usecase {
  BackgroundColor White
  BorderColor Black
  FontStyle bold
}
skinparam actor {
  BackgroundColor White
  BorderColor Black
}

' ── Actors ──────────────────────────────────────────────────────────────────
actor "Head of\nPurchasing"     as HoP   #Red
actor "Head of\nSales"          as HoS   #Orange
actor "Head of\nAccounting"     as HoA   #Green
actor "Warehousing\nOfficer"    as WO    #Blue
actor "AI\nAssistant"           as AI    #Purple

' ── System Boundary ─────────────────────────────────────────────────────────
rectangle "RVTI Inventory Management System" {

  package "Module 1: User Account Management" {
    usecase "LOGIN"           as UC01 #line.bold
    usecase "Register"        as UC02
    usecase "Log Out"         as UC03
  }

  package "Module 2: Inventory & Pricing" {
    usecase "Manage Inventory"             as UC04 #line.bold
    usecase "Record & Update\nProduct Prices" as UC05
  }

  package "Module 3: Stock Analysis & Reporting" {
    usecase "Identify Non- and\nSlow-Moving Stock"              as UC06
    usecase "Generate & Retrieve\nBasic Inventory Information"  as UC07
  }

  package "Module 4: Stock Monitoring" {
    usecase "Monitor Stock Levels\n& Movement" as UC08
  }

}

' ── Head of Purchasing (primary actor - all use cases) ──────────────────────
HoP --> UC01
HoP --> UC02
HoP --> UC03
HoP --> UC04
HoP --> UC05
HoP --> UC06
HoP --> UC07
HoP --> UC08

' ── Head of Sales ────────────────────────────────────────────────────────────
HoS --> UC01
HoS --> UC02
HoS --> UC03
HoS --> UC04
HoS --> UC05
HoS --> UC06
HoS --> UC07
HoS --> UC08

' ── Head of Accounting ───────────────────────────────────────────────────────
HoA --> UC01
HoA --> UC02
HoA --> UC03
HoA --> UC04
HoA --> UC05
HoA --> UC06
HoA --> UC07
HoA --> UC08

' ── Warehousing Officer ──────────────────────────────────────────────────────
WO --> UC01
WO --> UC02
WO --> UC03
WO --> UC04
WO --> UC06
WO --> UC08

' ── AI Assistant (right-side actor) ─────────────────────────────────────────
UC04 --> AI
UC05 --> AI
UC06 --> AI
UC07 --> AI

@enduml
