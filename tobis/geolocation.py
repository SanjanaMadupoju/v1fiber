import win32com.client
import os
import time
import pyautogui as py

def try_connect_autocad(prog_id):
    try:
        return win32com.client.Dispatch(prog_id)
    except:
        return None

def monitor_dialog():
    global dialog_appeared
    for _ in range(20):  # Try for 10 seconds
        if "Import Location" in py.getActiveWindowTitle():
            dialog_appeared = True
            break
        time.sleep(0.5)

# Define paths
qgis_shapefile = r'C:\Users\madupoju.sanjana\Documents\Addresses\Boundaries.shp'
lisp_file = r'C:\Users\madupoju.sanjana\Documents\ImportShapeFileWithTextMapping.lsp'

# List of ProgIDs to try
autocad_ids = [
    "AutoCAD.Application.24",  # AutoCAD 2024
    "AutoCAD.Application.23",  # AutoCAD 2023
    "AutoCAD.Application.22",  # AutoCAD 2022
    "AutoCAD.Application",     # Generic AutoCAD
    "MapApplication.Application.24",  # Map 3D 2024
    "MapApplication.Application.23",  # Map 3D 2023
    "MapApplication.Application.22",  # Map 3D 2022
    "MapApplication.Application"      # Generic Map 3D
]

acad = None
for prog_id in autocad_ids:
    acad = try_connect_autocad(prog_id)
    if acad:
        print(f"Connected using: {prog_id}")
        break

if not acad:
    print("Failed to connect to any version of AutoCAD or AutoCAD Map 3D")
    exit()

try:
    # Try to get the active document, if none exists, create a new one
    try:
        doc = acad.ActiveDocument
    except:
        doc = acad.Documents.Add()
        time.sleep(2)  # Give AutoCAD a moment to create the document

    # Make sure we have a document
    if doc is None:
        raise Exception("Failed to get or create an AutoCAD document")
    
    qgis_shapefile = "C:/Users/madupoju.sanjana/Documents/Addresses/Boundaries.shp"
    qgis_shapefile1 = "C:/Users/madupoju.sanjana/Documents/Addresses/Parcels.shp"

    # Import the shapefile into AutoCAD Map 3D
    if os.path.exists(qgis_shapefile):
        doc.SendCommand(f'(load "C:/Users/madupoju.sanjana/Documents/MapImportShapefile.lsp")\n')
        doc.SendCommand(f'(c:MapImportShapefile "{qgis_shapefile}" "{qgis_shapefile1}")\n')
        print("Please check AutoCAD to ensure the import was successful.")

    else:
        print("Shapefile not found!")

except Exception as e:
    print(f"An error occurred: {str(e)}")
    print("Make sure AutoCAD is running and you have necessary permissions.")

print("Script execution completed.")