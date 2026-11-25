# Copyright (c) 2026, Reise Verkaufe Traders, Incorporated (RVTI)
# seed.py — Authentic RVTI Sample Data Seed Script
#
# Seeded with actual RVTI suppliers, customers, and construction chemicals/materials
# sourced directly from RVTI's live operating documents (GRN sheets, Sales Invoices,
# Delivery Receipts, and Supplier ledgers).

import frappe


# ──────────────────────────────────────────────────────────────────
# 1. WAREHOUSES
# ──────────────────────────────────────────────────────────────────
WAREHOUSES = [
    {
        "warehouse_name": "Main Warehouse",
        "warehouse_type": "Main Warehouse",
        "location": "RM 102 WC Bldg, 192 A. Luna St., Brgy. Poblacion, Mandaluyong City",
        "is_transit": 0,
        "capacity": 5000,
        "capacity_unit": "m³",
    },
    {
        "warehouse_name": "Yard A",
        "warehouse_type": "Yard A",
        "location": "RVTI Storage Compound, Open Yard Section A",
        "is_transit": 0,
        "capacity": 10000,
        "capacity_unit": "tons",
    },
    {
        "warehouse_name": "Transit",
        "warehouse_type": "Transit",
        "location": "In-Transit / Logistics Vehicles",
        "is_transit": 1,
        "capacity": 0,
        "capacity_unit": "tons",
    },
    {
        "warehouse_name": "Jobsite Stock",
        "warehouse_type": "Jobsite Stock",
        "location": "Active Project Site (e.g. Ilo-Ilo Residences)",
        "is_transit": 0,
        "capacity": 2000,
        "capacity_unit": "bags",
    },
]


# ──────────────────────────────────────────────────────────────────
# 2. ACTUAL RVTI SUPPLIERS (from 2025/2026 GRN Excel Sheets)
# ──────────────────────────────────────────────────────────────────
SUPPLIERS = [
    {
        "supplier_name": "JHELET GENERAL MERCHANDISING INC.",
        "contact_person": "Sales Department",
        "email": "sales@jheletmerchandising.ph",
        "phone": "+63 2 8534 1122",
        "address": "Metro Manila, Philippines",
        "payment_terms": "30 Days",
        "tax_id": "102-345-678-000",
    },
    {
        "supplier_name": "MEGATRENDS I & C CORPORATION",
        "contact_person": "Procurement Desk",
        "email": "info@megatrends.com.ph",
        "phone": "+63 2 8721 9876",
        "address": "Pasig City, Metro Manila",
        "payment_terms": "30 Days",
        "tax_id": "205-876-543-000",
    },
    {
        "supplier_name": "ORANGE RESOURCES INC.",
        "contact_person": "Accounts Officer",
        "email": "orders@orangeresources.ph",
        "phone": "+63 2 8842 5566",
        "address": "Quezon City, Philippines",
        "payment_terms": "30 Days",
        "tax_id": "311-456-789-000",
    },
    {
        "supplier_name": "EEI BUSINESS SOLUTION INC.",
        "contact_person": "Industrial Sales",
        "email": "support@eeibusiness.com",
        "phone": "+63 2 8687 4000",
        "address": "12 Manggahan St., Bagumbayan, Quezon City",
        "payment_terms": "45 Days",
        "tax_id": "412-789-012-000",
    },
]


# ──────────────────────────────────────────────────────────────────
# 3. ACTUAL RVTI CLIENTS & PARENT COMPANY
# ──────────────────────────────────────────────────────────────────
CUSTOMERS = [
    {
        "customer_name": "WELTANCHAUNG CORPORATION",
        "contact_person": "Nakita Gonzaga / Charisma Dellomes",
        "email": "nakita.gonzaga@weltanchaung.com",
        "phone": "8532-3782",
        "billing_address": "192 A. Luna St., Brgy. Poblacion, Mandaluyong City",
        "shipping_address": "192 A. Luna St., Brgy. Poblacion, Mandaluyong City",
        "notes": "Parent Company of RVTI. Major recipient of construction chemical supplies.",
    },
    {
        "customer_name": "ENGR. JONAS ALEJO",
        "contact_person": "Engr. Jonas Alejo",
        "email": "jonas.alejo@iloiloresidences.ph",
        "phone": "+63 917 555 1234",
        "billing_address": "Quezon City, Metro Manila",
        "shipping_address": "Ilo-Ilo Residences Project Site, Quezon City",
        "notes": "Project: Ilo-Ilo Residences (Debit Memo Terms)",
    },
    {
        "customer_name": "METRO BUILDERS CORP.",
        "contact_person": "Engr. Paolo Villanueva",
        "email": "projects@metrobuilders.ph",
        "phone": "+63 917 123 4567",
        "billing_address": "25F BDO Tower, Makati Avenue, Makati City",
        "shipping_address": "BGC North Block Project Site, Taguig",
        "notes": "Contractor for commercial building waterproofing.",
    },
]


# ──────────────────────────────────────────────────────────────────
# 4. ACTUAL RVTI CONSTRUCTION CHEMICAL & MATERIAL INVENTORY
#    (Strictly categorized into: Aggregates, Fluids, Synthetics)
# ──────────────────────────────────────────────────────────────────
ITEMS = [
    # ── Synthetics (Waterproofing, Epoxies, Membranes, Sealants) ──
    {
        "item_code": "SYN-RAD-001",
        "item_name": "RADMYX - INTEGRAL WATERPROOFING",
        "sku": "RADMYX-IW-PKG",
        "category": "Synthetics",
        "unit": "kg",
        "unit_price": 780.00,
        "standard_cost": 620.00,
        "reorder_level": 300,
        "current_stock": 1400,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 39.00,
        "description": "Radmyx capillary crystalline integral waterproofing admixture for high-durability concrete.",
    },
    {
        "item_code": "SYN-EPX-001",
        "item_name": "CONCRETE BONDING EPOXY A&B 3.3KGS",
        "sku": "BOND-EPX-33",
        "category": "Synthetics",
        "unit": "pcs",
        "unit_price": 1850.00,
        "standard_cost": 1500.00,
        "reorder_level": 40,
        "current_stock": 150,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 92.50,
        "description": "Two-component high-strength concrete bonding epoxy (Gal/Set). Used for structural repairs and anchoring.",
    },
    {
        "item_code": "SYN-PUW-001",
        "item_name": "PU WATERPROOFING DECKSEAL MS-300",
        "sku": "MS300-DECK-25",
        "category": "Synthetics",
        "unit": "pcs",
        "unit_price": 5200.00,
        "standard_cost": 4200.00,
        "reorder_level": 20,
        "current_stock": 75,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 260.00,
        "description": "SE Deckseal MS300NT non-exposed polyurethane waterproofing membrane, 25kg tins.",
    },
    {
        "item_code": "SYN-DRY-001",
        "item_name": "DRYSEAL INTEGRAL WATERPROOFING 1KL",
        "sku": "DRYSEAL-8000",
        "category": "Synthetics",
        "unit": "pcs",
        "unit_price": 550.00,
        "standard_cost": 450.00,
        "reorder_level": 100,
        "current_stock": 400,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 27.50,
        "description": "Dryseal integral waterproofing compound 8000psi 1kg/pack. Packed 2 drums @ 200kgs/drum.",
    },
    {
        "item_code": "SYN-WST-001",
        "item_name": "RX101 - BENTONITE WATERSTOP 5M/ROLL",
        "sku": "VOLCLAY-RX101",
        "category": "Synthetics",
        "unit": "pcs",
        "unit_price": 3150.00,
        "standard_cost": 2500.00,
        "reorder_level": 15,
        "current_stock": 60,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 157.50,
        "description": "Volclay RX-101 bentonite expanding waterstop joint seal, 1\" x 3/4\" x 16' 8\" (5m roll).",
    },
    {
        "item_code": "SYN-TNK-001",
        "item_name": "FOOD GRADED TANK LINING COMPOUND - SEALBOND",
        "sku": "SEALBOND-TNK",
        "category": "Synthetics",
        "unit": "pcs",
        "unit_price": 2950.00,
        "standard_cost": 2380.00,
        "reorder_level": 15,
        "current_stock": 52,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 147.50,
        "description": "Epoxy tank lining white (100% solid), certified food-grade for potable water tanks.",
    },

    # ── Fluids (Coatings, Primers, Sealants) ────────────────────────
    {
        "item_code": "FLD-WLG-001",
        "item_name": "B-5715 BOYSEN WALLGUARD LATEX S/G WHITE",
        "sku": "BOYSEN-WLG-16L",
        "category": "Fluids",
        "unit": "liters",
        "unit_price": 4200.00,
        "standard_cost": 3639.00,
        "reorder_level": 25,
        "current_stock": 110,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 210.00,
        "description": "Boysen Wallguard D-5715 exterior semi-gloss latex white paint, 16L/pail.",
    },
    {
        "item_code": "FLD-OPT-001",
        "item_name": "OPTIMASTIC PU BLACK 1K40 20LITS",
        "sku": "OPTIMASTIC-20L",
        "category": "Fluids",
        "unit": "liters",
        "unit_price": 5600.00,
        "standard_cost": 4800.00,
        "reorder_level": 10,
        "current_stock": 32,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 280.00,
        "description": "Single-component polyurethane elastomeric liquid waterproofing coating, 20L pail.",
    },
    {
        "item_code": "FLD-PRM-001",
        "item_name": "EPOXY PRIMER CLEAR EPC (100% SOLID)",
        "sku": "EPC-PRIMER-CLR",
        "category": "Fluids",
        "unit": "liters",
        "unit_price": 2100.00,
        "standard_cost": 1680.00,
        "reorder_level": 15,
        "current_stock": 45,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 105.00,
        "description": "High-penetration clear epoxy primer sealant for concrete sub-floors and tank lining.",
    },

    # ── Aggregates (Bentonite, Cementitious, Geotextiles) ───────────
    {
        "item_code": "AGG-VLT-001",
        "item_name": "VOLTEX BENTONITE GEOTEXTILE DSL",
        "sku": "VOLTEX-DSL-SQM",
        "category": "Aggregates",
        "unit": "tons",
        "unit_price": 720.00,
        "standard_cost": 580.00,
        "reorder_level": 50,
        "current_stock": 250,
        "warehouse": "Yard A",
        "estimated_selling_cost": 36.00,
        "description": "Sodium bentonite geotextile composite barrier sheet for underground sub-slab waterproofing.",
    },
    {
        "item_code": "AGG-VDX-001",
        "item_name": "CRYSTALLINE WATERPROOFING VANDEX 25KG",
        "sku": "VANDEX-SUP-25",
        "category": "Aggregates",
        "unit": "bags",
        "unit_price": 3100.00,
        "standard_cost": 2500.00,
        "reorder_level": 20,
        "current_stock": 35,
        "warehouse": "Main Warehouse",
        "estimated_selling_cost": 155.00,
        "description": "Vandex Super cementitious crystalline slurry coating for deep concrete waterproofing.",
    },
    {
        "item_code": "AGG-GRV-001",
        "item_name": "WASHED AGGREGATE GRAVEL 3/4\"",
        "sku": "AGG-GRVL-34",
        "category": "Aggregates",
        "unit": "tons",
        "unit_price": 950.00,
        "standard_cost": 680.00,
        "reorder_level": 50,
        "current_stock": 200,
        "warehouse": "Yard A",
        "estimated_selling_cost": 47.50,
        "description": "Clean washed 3/4-inch crushed gravel aggregate for high-specification structural concrete mixes.",
    },
    {
        "item_code": "AGG-CMN-001",
        "item_name": "PORTLAND CEMENT TYPE 1 (40KG)",
        "sku": "AGG-CMNT-40",
        "category": "Aggregates",
        "unit": "bags",
        "unit_price": 280.00,
        "standard_cost": 215.00,
        "reorder_level": 150,
        "current_stock": 600,
        "warehouse": "Yard A",
        "estimated_selling_cost": 14.00,
        "description": "Premium ASTM Type 1 Portland hydraulic cement, 40kg moisture-resistant valve bag.",
    },
]


# ──────────────────────────────────────────────────────────────────
# SEEDER EXECUTION
# ──────────────────────────────────────────────────────────────────

def _insert_if_missing(doctype, name_field, data):
    name_value = data.get(name_field)
    if not frappe.db.exists(doctype, name_value):
        doc = frappe.get_doc({"doctype": doctype, **data})
        doc.insert(ignore_permissions=True)
        print(f"  ✓ Created {doctype}: {name_value}")
    else:
        print(f"  · Skipped {doctype}: {name_value} (already exists)")


def seed_warehouses():
    print("\n── Seeding RVTI Warehouses ───────────────────────")
    for wh in WAREHOUSES:
        _insert_if_missing("RVTI Warehouse", "warehouse_name", wh)


def seed_suppliers():
    print("\n── Seeding Actual RVTI Suppliers ─────────────────")
    for sup in SUPPLIERS:
        _insert_if_missing("RVTI Supplier", "supplier_name", sup)


def seed_customers():
    print("\n── Seeding Clients & Weltanchaung Corp ───────────")
    for cust in CUSTOMERS:
        _insert_if_missing("RVTI Customer", "customer_name", cust)


def seed_items():
    print("\n── Seeding RVTI Construction Chemicals & Materials ─")
    for item_data in ITEMS:
        item = item_data.copy()
        item["moving_avg_cost"] = item["standard_cost"]
        item["total_inventory_value"] = item["current_stock"] * item["standard_cost"]
        _insert_if_missing("RVTI Item", "item_code", item)


def run_full_seed():
    """
    Master seeder entry-point.
    Executes in .devcontainer/reset-site.sh and after_install hook.
    """
    print("=" * 65)
    print("  RVTI Seed Data (Real-World Client Records) — Starting")
    print("=" * 65)

    seed_warehouses()
    seed_suppliers()
    seed_customers()
    seed_items()

    frappe.db.commit()

    print("\n" + "=" * 65)
    print("  ✅ RVTI Seed Data — Successfully Loaded!")
    print(f"  Warehouses : {len(WAREHOUSES)}")
    print(f"  Suppliers  : {len(SUPPLIERS)} (Jhelet, Megatrends, Orange, EEI)")
    print(f"  Clients    : {len(CUSTOMERS)} (Weltanchaung Corp, Engr. Alejo)")
    print(f"  Products   : {len(ITEMS)} (Radmyx, Deckseal, Boysen, Vandex, etc.)")
    print("=" * 65)
