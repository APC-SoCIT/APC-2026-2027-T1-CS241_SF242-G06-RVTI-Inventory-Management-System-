# Copyright (c) 2026, RVTI Inventory Management System
# seed.py — Called by reset-site.sh after install and migrate.
# Creates the 4 standard warehouses, sample suppliers/customers,
# and seed construction/automotive inventory items so every fresh
# spin-up has a working dataset to test against.

import frappe


# ──────────────────────────────────────────────────────────────────
# 1. WAREHOUSES
# ──────────────────────────────────────────────────────────────────
WAREHOUSES = [
    {
        "warehouse_name": "Main Warehouse",
        "warehouse_type": "Main Warehouse",
        "location": "RVTI Compound, Main Building",
        "is_transit": 0,
        "capacity": 5000,
        "capacity_unit": "m³",
    },
    {
        "warehouse_name": "Yard A",
        "warehouse_type": "Yard A",
        "location": "RVTI Compound, Open Yard Section A",
        "is_transit": 0,
        "capacity": 10000,
        "capacity_unit": "tons",
    },
    {
        "warehouse_name": "Transit",
        "warehouse_type": "Transit",
        "location": "In-Transit / Delivery Trucks",
        "is_transit": 1,
        "capacity": 0,
        "capacity_unit": "tons",
    },
    {
        "warehouse_name": "Jobsite Stock",
        "warehouse_type": "Jobsite Stock",
        "location": "Active Project Site",
        "is_transit": 0,
        "capacity": 2000,
        "capacity_unit": "bags",
    },
]


# ──────────────────────────────────────────────────────────────────
# 2. SUPPLIERS
# ──────────────────────────────────────────────────────────────────
SUPPLIERS = [
    {
        "supplier_name": "Manila Aggregate Supply Co.",
        "contact_person": "Roberto Santos",
        "email": "sales@manilaaggregate.ph",
        "phone": "+63 2 8123 4567",
        "address": "123 Quirino Highway, Novaliches, Quezon City",
        "payment_terms": "30 Days",
        "tax_id": "123-456-789-000",
    },
    {
        "supplier_name": "PhilChem Industrial Fluids",
        "contact_person": "Maria Reyes",
        "email": "orders@philchem.ph",
        "phone": "+63 2 8234 5678",
        "address": "Lot 5, LISP II, Calamba, Laguna",
        "payment_terms": "45 Days",
        "tax_id": "234-567-890-000",
    },
    {
        "supplier_name": "SteelWorks Philippines Inc.",
        "contact_person": "Carlos Mendoza",
        "email": "procurement@steelworks.ph",
        "phone": "+63 2 8345 6789",
        "address": "Brgy. Mamatid, Cabuyao, Laguna",
        "payment_terms": "60 Days",
        "tax_id": "345-678-901-000",
    },
]


# ──────────────────────────────────────────────────────────────────
# 3. CUSTOMERS
# ──────────────────────────────────────────────────────────────────
CUSTOMERS = [
    {
        "customer_name": "Metro Builders Corp.",
        "contact_person": "Engr. Paolo Villanueva",
        "email": "projects@metrobuilders.ph",
        "phone": "+63 917 123 4567",
        "billing_address": "25F BDO Tower, Makati Avenue, Makati City",
        "shipping_address": "Jobsite: BGC North Block, Taguig",
    },
    {
        "customer_name": "RoadKing Contractors",
        "contact_person": "Grace Lim",
        "email": "grace@roadking.ph",
        "phone": "+63 918 234 5678",
        "billing_address": "Unit 802, Cityland Shaw, Mandaluyong",
        "shipping_address": "NLEX Extension Project Site, Bulacan",
    },
]


# ──────────────────────────────────────────────────────────────────
# 4. INVENTORY ITEMS  (across all four categories)
# ──────────────────────────────────────────────────────────────────
ITEMS = [
    # ── Aggregates ────────────────────────────────────────────────
    {
        "item_code": "AGG-001",
        "item_name": "Gravel 3/4\"",
        "sku": "AGG-GRVL-34",
        "category": "Aggregates",
        "unit": "tons",
        "unit_price": 950.00,
        "standard_cost": 680.00,
        "reorder_level": 50,
        "current_stock": 200,
        "warehouse": "Yard A",
        "description": "3/4-inch washed gravel for concrete mixing and road base.",
    },
    {
        "item_code": "AGG-002",
        "item_name": "Fine Sand",
        "sku": "AGG-SAND-FN",
        "category": "Aggregates",
        "unit": "tons",
        "unit_price": 750.00,
        "standard_cost": 520.00,
        "reorder_level": 40,
        "current_stock": 180,
        "warehouse": "Yard A",
        "description": "Fine-grade washed sand for plastering and finishing works.",
    },
    {
        "item_code": "AGG-003",
        "item_name": "Portland Cement (40kg bag)",
        "sku": "AGG-CMNT-40",
        "category": "Aggregates",
        "unit": "bags",
        "unit_price": 280.00,
        "standard_cost": 215.00,
        "reorder_level": 200,
        "current_stock": 800,
        "warehouse": "Main Warehouse",
        "description": "Type I Portland Cement, 40 kg bags. Standard construction grade.",
    },
    {
        "item_code": "AGG-004",
        "item_name": "Crushed Stone Base",
        "sku": "AGG-CRSB-00",
        "category": "Aggregates",
        "unit": "tons",
        "unit_price": 880.00,
        "standard_cost": 600.00,
        "reorder_level": 30,
        "current_stock": 100,
        "warehouse": "Yard A",
        "description": "Crushed limestone aggregate for road sub-base and foundation fill.",
    },

    # ── Fluids ────────────────────────────────────────────────────
    {
        "item_code": "FLD-001",
        "item_name": "Diesel Fuel",
        "sku": "FLD-DISL-00",
        "category": "Fluids",
        "unit": "liters",
        "unit_price": 68.50,
        "standard_cost": 62.00,
        "reorder_level": 500,
        "current_stock": 2000,
        "warehouse": "Main Warehouse",
        "description": "Automotive diesel for heavy equipment and delivery trucks.",
    },
    {
        "item_code": "FLD-002",
        "item_name": "Hydraulic Oil ISO 68",
        "sku": "FLD-HYDR-68",
        "category": "Fluids",
        "unit": "liters",
        "unit_price": 320.00,
        "standard_cost": 265.00,
        "reorder_level": 100,
        "current_stock": 350,
        "warehouse": "Main Warehouse",
        "description": "ISO VG 68 hydraulic fluid for excavators and loaders.",
    },
    {
        "item_code": "FLD-003",
        "item_name": "Engine Oil 15W-40",
        "sku": "FLD-ENGO-15",
        "category": "Fluids",
        "unit": "liters",
        "unit_price": 480.00,
        "standard_cost": 390.00,
        "reorder_level": 80,
        "current_stock": 200,
        "warehouse": "Main Warehouse",
        "description": "Heavy-duty diesel engine oil, 15W-40 viscosity.",
    },

    # ── Synthetics ────────────────────────────────────────────────
    {
        "item_code": "SYN-001",
        "item_name": "Epoxy Resin (2-Part Kit)",
        "sku": "SYN-EPXY-2P",
        "category": "Synthetics",
        "unit": "pcs",
        "unit_price": 1850.00,
        "standard_cost": 1400.00,
        "reorder_level": 20,
        "current_stock": 60,
        "warehouse": "Main Warehouse",
        "description": "Two-part epoxy adhesive system for structural bonding and crack repair.",
    },
    {
        "item_code": "SYN-002",
        "item_name": "PVC Pipe 4\" × 3m",
        "sku": "SYN-PVC4-3M",
        "category": "Synthetics",
        "unit": "pcs",
        "unit_price": 350.00,
        "standard_cost": 240.00,
        "reorder_level": 50,
        "current_stock": 150,
        "warehouse": "Main Warehouse",
        "description": "Schedule-40 PVC pipe, 4-inch diameter, 3-meter length. For drainage and plumbing.",
    },
    {
        "item_code": "SYN-003",
        "item_name": "Waterproofing Membrane (roll)",
        "sku": "SYN-WPMB-RL",
        "category": "Synthetics",
        "unit": "pcs",
        "unit_price": 4200.00,
        "standard_cost": 3350.00,
        "reorder_level": 10,
        "current_stock": 25,
        "warehouse": "Main Warehouse",
        "description": "Self-adhesive bituminous waterproofing membrane, 1m × 10m roll.",
    },

    # ── Tools ─────────────────────────────────────────────────────
    {
        "item_code": "TLS-001",
        "item_name": "Diamond Cutting Disc 14\"",
        "sku": "TLS-DCUT-14",
        "category": "Tools",
        "unit": "pcs",
        "unit_price": 3500.00,
        "standard_cost": 2800.00,
        "reorder_level": 5,
        "current_stock": 15,
        "warehouse": "Main Warehouse",
        "description": "14-inch segmented diamond blade for concrete and masonry cutting.",
    },
    {
        "item_code": "TLS-002",
        "item_name": "Rebar Tie Wire (kg)",
        "sku": "TLS-TIEW-KG",
        "category": "Tools",
        "unit": "kg",
        "unit_price": 85.00,
        "standard_cost": 62.00,
        "reorder_level": 30,
        "current_stock": 120,
        "warehouse": "Main Warehouse",
        "description": "Galvanized #16 tie wire for rebar tying. Sold per kilogram.",
    },
    {
        "item_code": "TLS-003",
        "item_name": "Safety Helmet (Hard Hat)",
        "sku": "TLS-HELM-00",
        "category": "Tools",
        "unit": "pcs",
        "unit_price": 450.00,
        "standard_cost": 310.00,
        "reorder_level": 10,
        "current_stock": 40,
        "warehouse": "Main Warehouse",
        "description": "ANSI-rated construction hard hat with ratchet suspension.",
    },
]


# ──────────────────────────────────────────────────────────────────
# SEEDER FUNCTIONS
# ──────────────────────────────────────────────────────────────────

def _insert_if_missing(doctype, name_field, data):
    """Insert a Frappe document only if a record with that name doesn't exist."""
    name_value = data.get(name_field)
    if not frappe.db.exists(doctype, name_value):
        doc = frappe.get_doc({"doctype": doctype, **data})
        doc.insert(ignore_permissions=True)
        print(f"  ✓ Created {doctype}: {name_value}")
    else:
        print(f"  · Skipped {doctype}: {name_value} (already exists)")


def seed_warehouses():
    print("\n── Seeding Warehouses ──────────────────────────")
    for wh in WAREHOUSES:
        _insert_if_missing("RVTI Warehouse", "warehouse_name", wh)


def seed_suppliers():
    print("\n── Seeding Suppliers ───────────────────────────")
    for sup in SUPPLIERS:
        _insert_if_missing("RVTI Supplier", "supplier_name", sup)


def seed_customers():
    print("\n── Seeding Customers ──────────────────────────")
    for cust in CUSTOMERS:
        _insert_if_missing("RVTI Customer", "customer_name", cust)


def seed_items():
    print("\n── Seeding Inventory Items ─────────────────────")
    for item_data in ITEMS:
        item = item_data.copy()
        # Set moving_avg_cost = standard_cost for the initial seed so
        # valuations work before any Material Receipts are submitted.
        item["moving_avg_cost"] = item["standard_cost"]
        item["total_inventory_value"] = (
            item["current_stock"] * item["standard_cost"]
        )
        # Default estimated selling costs (e.g. 5% freight/delivery/handling) if not set
        if "estimated_selling_cost" not in item:
            item["estimated_selling_cost"] = round(item.get("unit_price", 0.0) * 0.05, 2)
        _insert_if_missing("RVTI Item", "item_code", item)


def run_full_seed():
    """
    Master seeder entry-point.  Called via:
        bench --site mysite.localhost execute inventory_app.seed.run_full_seed
    """
    print("=" * 60)
    print("  RVTI Seed Data — Starting")
    print("=" * 60)

    seed_warehouses()
    seed_suppliers()
    seed_customers()
    seed_items()

    frappe.db.commit()

    print("\n" + "=" * 60)
    print("  ✅ RVTI Seed Data — Complete!")
    print(f"  Warehouses : {len(WAREHOUSES)}")
    print(f"  Suppliers  : {len(SUPPLIERS)}")
    print(f"  Customers  : {len(CUSTOMERS)}")
    print(f"  Items      : {len(ITEMS)}")
    print("=" * 60)
