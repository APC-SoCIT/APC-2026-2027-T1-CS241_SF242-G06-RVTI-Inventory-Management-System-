import os
import subprocess

DOT_PATH = r"C:\Program Files\Graphviz\bin\dot.exe"
OUTPUT_DIR = r"c:\Users\Ced\Documents\GitHub\APC-2026-2027-T1-CS241_SF242-G06-RVTI-Inventory-Management-System-\docs\MSYADD1\C4\CURRENT_c4v5_diagrams"

# Super-friendly, intuitive Level 4 Code Diagram
# Designed so even a 12-year-old can instantly understand what every piece does,
# while keeping exact DocType names, fields, and methods for defense rigor!

level4_dot_friendly = """digraph C4_Code_Friendly {
    graph [
        rankdir=TB,
        splines=ortho,
        bgcolor="#FFFFFF",
        fontname="Arial",
        fontsize=14,
        compound=true,
        nodesep=0.6,
        ranksep=0.7
    ];
    
    node [
        shape=box,
        style="filled,rounded",
        fontname="Arial",
        fontsize=10,
        margin="0.15,0.12"
    ];
    
    edge [
        fontname="Arial",
        fontsize=9,
        color="#4A5568",
        fontcolor="#2D3748",
        arrowsize=0.85,
        penwidth=1.2
    ];

    labelloc="t";
    label=<<table border="0" cellborder="0" cellspacing="4">
        <tr><td><font point-size="19" color="#1A365D"><b>Level 4: Code Architecture — How the System Works Inside</b></font></td></tr>
        <tr><td><font point-size="12" color="#4A5568">Simple view of our Python Classes &amp; Data Records: What they remember and what they do</font></td></tr>
    </table>>;

    // ---------------------------------------------------------
    // CLUSTER 1: THE FOUNDATION (Frappe Framework)
    // ---------------------------------------------------------
    subgraph cluster_foundation {
        label=<<font point-size="12" color="#2B6CB0"><b>1. The Building Block (Framework Base)</b></font>>;
        style="rounded,dashed";
        color="#90CDF4";
        bgcolor="#EBF8FF";
        margin="16";

        base_doc [label=<<table border="0" cellborder="0" cellspacing="2" width="340">
            <tr><td bgcolor="#2B6CB0" align="center"><font color="#FFFFFF" point-size="11"><b>Frappe Document (Base Class)</b></font><br/><font color="#EBF8FF" point-size="8">The standard blueprint every record inherits from</font></td></tr>
            <hr/>
            <tr><td align="left"><b>What it remembers for everyone:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>name:</b> Unique ID number / code</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>docstatus:</b> 0 = Draft, 1 = Submitted (Saved forever), 2 = Cancelled</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>owner &amp; timestamps:</b> Who created it and when</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Automatic safety rules it runs:</b></td></tr>
            <tr><td align="left"><font color="#2B6CB0">&bull; <b>validate():</b> Checks for mistakes before saving</font></td></tr>
            <tr><td align="left"><font color="#2B6CB0">&bull; <b>on_submit():</b> Locks the record so it cannot be tampered with</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#2B6CB0", penwidth=1.5];
    }

    // ---------------------------------------------------------
    // CLUSTER 2: THE MASTER CARDS (The Things We Track)
    // ---------------------------------------------------------
    subgraph cluster_master_data {
        label=<<font point-size="12" color="#2C7A7B"><b>2. The Master Cards (The Things We Track in the Business)</b></font>>;
        style="rounded";
        color="#81E6D9";
        bgcolor="#E6FFFA";
        margin="16";

        item [label=<<table border="0" cellborder="0" cellspacing="2" width="280">
            <tr><td bgcolor="#319795" align="center"><font color="#FFFFFF" point-size="11"><b>Product Card (RVTIItem)</b></font><br/><font color="#E6FFFA" point-size="8">Information about each product in the warehouse</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Remembers:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Item Code (e.g. "BEARING-01") &amp; Name</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Selling Price &amp; Buying Cost</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>Reorder Level:</b> Alert threshold when running low</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>PAS 2 Value:</b> Lower of cost vs resale price</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Smart Actions:</b></td></tr>
            <tr><td align="left"><font color="#234E52">&bull; <b>check_reorder_level():</b> Warns when stock is low</font></td></tr>
            <tr><td align="left"><font color="#234E52">&bull; <b>calculate_pas2_valuation():</b> Legal accounting value</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#319795", penwidth=1.5];

        supplier [label=<<table border="0" cellborder="0" cellspacing="2" width="230">
            <tr><td bgcolor="#319795" align="center"><font color="#FFFFFF" point-size="11"><b>Supplier Profile (RVTISupplier)</b></font><br/><font color="#E6FFFA" point-size="8">The vendor who sells goods to RVTI</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Remembers:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Company Name</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Email &amp; Contact Number</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Payment Terms</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#319795", penwidth=1.5];

        customer [label=<<table border="0" cellborder="0" cellspacing="2" width="230">
            <tr><td bgcolor="#319795" align="center"><font color="#FFFFFF" point-size="11"><b>Customer Profile (RVTICustomer)</b></font><br/><font color="#E6FFFA" point-size="8">The client who buys goods from RVTI</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Remembers:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Client Name</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Contact Email</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Order History</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#319795", penwidth=1.5];

        warehouse [label=<<table border="0" cellborder="0" cellspacing="2" width="230">
            <tr><td bgcolor="#319795" align="center"><font color="#FFFFFF" point-size="11"><b>Warehouse Room (RVTIWarehouse)</b></font><br/><font color="#E6FFFA" point-size="8">Physical location where goods are kept</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Remembers:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Room Name (e.g. "Main Storage")</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Building Location / Rack</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Smart Action:</b></td></tr>
            <tr><td align="left"><font color="#234E52">&bull; <b>get_bin_balance():</b> Counts items in this room</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#319795", penwidth=1.5];
    }

    // ---------------------------------------------------------
    // CLUSTER 3: THE ACTIVITIES & TRANSACTIONS (What Happens)
    // ---------------------------------------------------------
    subgraph cluster_transactions {
        label=<<font point-size="12" color="#C05621"><b>3. The Activity Records (Every Time Goods Move In or Out)</b></font>>;
        style="rounded";
        color="#FBD38D";
        bgcolor="#FFFAF0";
        margin="16";

        stock_entry [label=<<table border="0" cellborder="0" cellspacing="2" width="310">
            <tr><td bgcolor="#DD6B20" align="center"><font color="#FFFFFF" point-size="11"><b>Stock Movement Slip (RVTIStockEntry)</b></font><br/><font color="#FFFAF0" point-size="8">The official receipt when items arrive, move, or leave</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Remembers:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>Slip Type:</b> "Goods Received (GRN)", "Sold", or "Moved"</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Date and Time</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Total Quantity &amp; Total Cost</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>GRN Acknowledged:</b> Checked by warehouse officer?</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Key Actions:</b></td></tr>
            <tr><td align="left"><font color="#7B341E">&bull; <b>acknowledge_grn():</b> Officer confirms physical delivery</font></td></tr>
            <tr><td align="left"><font color="#7B341E">&bull; <b>detect_duplicate_po():</b> Asks AI if order was already made</font></td></tr>
            <tr><td align="left"><font color="#7B341E">&bull; <b>post_to_stock_ledger():</b> Updates stock count</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#DD6B20", penwidth=1.5];

        stock_entry_item [label=<<table border="0" cellborder="0" cellspacing="2" width="280">
            <tr><td bgcolor="#DD6B20" align="center"><font color="#FFFFFF" point-size="11"><b>Slip Row Item (RVTIStockEntryItem)</b></font><br/><font color="#FFFAF0" point-size="8">Each single line item written on the slip</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Remembers:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Which Product was moved</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; How many pieces (qty)</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Unit Price</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; Which Warehouse shelf it came from / went to</font></td></tr>
            <hr/>
            <tr><td align="left"><b>Key Action:</b></td></tr>
            <tr><td align="left"><font color="#7B341E">&bull; <b>calculate_amount():</b> qty &times; price = total</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#DD6B20", penwidth=1.5];
    }

    // ---------------------------------------------------------
    // CLUSTER 4: THE HELPERS (Security & Intelligence)
    // ---------------------------------------------------------
    subgraph cluster_helpers {
        label=<<font point-size="12" color="#6B46C1"><b>4. The System Helpers (Security &amp; AI Intelligence)</b></font>>;
        style="rounded";
        color="#D6BCFA";
        bgcolor="#FAF5FF";
        margin="16";

        auth_manager [label=<<table border="0" cellborder="0" cellspacing="2" width="280">
            <tr><td bgcolor="#805AD5" align="center"><font color="#FFFFFF" point-size="11"><b>Security Gate (auth.py)</b></font><br/><font color="#FAF5FF" point-size="8">Checks logins and protects user permissions</font></td></tr>
            <hr/>
            <tr><td align="left"><b>What it does:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>on_login():</b> Welcomes and logs user activity</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>register_user():</b> Creates new employee account</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>update_user_role():</b> Assigns job role (Purchasing, Sales, etc.)</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>verify_csrf():</b> Stops fake website hackers</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#805AD5", penwidth=1.5];

        ai_connector [label=<<table border="0" cellborder="0" cellspacing="2" width="280">
            <tr><td bgcolor="#805AD5" align="center"><font color="#FFFFFF" point-size="11"><b>AI Smart Assistant (AIAssistantConnector)</b></font><br/><font color="#FAF5FF" point-size="8">Friendly robot helper that prevents mistakes</font></td></tr>
            <hr/>
            <tr><td align="left"><b>What it does:</b></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>detect_duplicate_po():</b> Warns if the same order is submitted twice</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>get_reorder_recommendations():</b> Suggests what items to buy</font></td></tr>
            <tr><td align="left"><font color="#4A5568">&bull; <b>evaluate_slow_moving():</b> Finds dust-collecting items</font></td></tr>
        </table>>, fillcolor="#FFFFFF", color="#805AD5", penwidth=1.5];
    }

    // ---------------------------------------------------------
    // RELATIONSHIPS (Simple English)
    // ---------------------------------------------------------
    
    // Everything inherits from Base Document
    item -> base_doc [label="inherits basic document rules", style="dashed", color="#2B6CB0"];
    stock_entry -> base_doc [label="inherits basic document rules", style="dashed", color="#2B6CB0"];
    supplier -> base_doc [style="dashed", color="#2B6CB0"];
    customer -> base_doc [style="dashed", color="#2B6CB0"];
    warehouse -> base_doc [style="dashed", color="#2B6CB0"];

    // The Movement Slip contains items
    stock_entry -> stock_entry_item [label="A slip has 1 or more item rows", penwidth=2.0, color="#DD6B20"];
    
    // Rows point to items and warehouses
    stock_entry_item -> item [label="Says which product was moved", color="#319795"];
    stock_entry_item -> warehouse [label="Says which room it is in", color="#319795"];

    // Slips link to suppliers or customers
    stock_entry -> supplier [label="Linked if buying from vendor", color="#718096"];
    stock_entry -> customer [label="Linked if selling to client", color="#718096"];

    // Smart Helpers connected to actions
    stock_entry -> ai_connector [label="Asks AI: 'Is this order a duplicate?'", color="#805AD5", style="bold"];
    item -> ai_connector [label="Sends sales velocity to classify slow stock", color="#805AD5"];
    auth_manager -> base_doc [label="Sets permissions on User accounts", color="#805AD5"];
}
"""

# Write to dot file
dot_file = os.path.join(OUTPUT_DIR, "c4v5_level4.dot")
png_file = os.path.join(OUTPUT_DIR, "c4v5_level4.png")

with open(dot_file, "w", encoding="utf-8") as f:
    f.write(level4_dot_friendly.strip())
print(f"Updated {dot_file}")

# Render with Graphviz
cmd = [DOT_PATH, "-Tpng", "-Gdpi=150", dot_file, "-o", png_file]
res = subprocess.run(cmd, capture_output=True, text=True)
if res.returncode == 0:
    print(f"Successfully generated friendly {png_file} (Size: {os.path.getsize(png_file)} bytes)")
else:
    print(f"Error rendering {png_file}: {res.stderr}")
