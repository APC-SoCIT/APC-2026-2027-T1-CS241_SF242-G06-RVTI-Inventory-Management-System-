import os
import glob
from plantuml import PlantUML

server = PlantUML(url='http://www.plantuml.com/plantuml/img/')

directory = r"c:\Users\Ced\Documents\GitHub\APC-2026-2027-T1-CS241_SF242-G06-RVTI-Inventory-Management-System-\docs\MSYADD1\SWIMLANE DIAGRAMS\Corrected SWIMLANE DIAGRAMS"
puml_files = glob.glob(os.path.join(directory, "*.puml"))

for fpath in sorted(puml_files):
    base_name = os.path.splitext(os.path.basename(fpath))[0]
    png_path = os.path.join(directory, f"{base_name}.png")
    print(f"Processing {base_name}...")
    try:
        success = server.processes_file(fpath, outfile=png_path)
        print(f"  -> Generated {png_path} ({success})")
    except Exception as e:
        print(f"  -> Error: {e}")
