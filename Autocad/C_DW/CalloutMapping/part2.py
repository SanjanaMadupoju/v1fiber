import math
import sys
import pythoncom
import win32com.client
from comtypes import COMError
import csv
import os
import pythoncom
import win32com.client
from pyautocad import Autocad, APoint
 
RESULT_CSV        = "final_mapping_output.csv"
#
from pyautocad import APoint
from comtypes import COMError

def calculate_min_distance_to_entity(entity, point):
    """
    Calculates distance from a 2D/3D point to the center of the entity's bounding box.
    """
    try:
        bbox = entity.GetBoundingBox()
        min_pt = bbox[0]
        max_pt = bbox[1]

        mid_x = (min_pt[0] + max_pt[0]) / 2
        mid_y = (min_pt[1] + max_pt[1]) / 2

        dx = mid_x - point[0]
        dy = mid_y - point[1]
        return math.sqrt(dx*dx + dy*dy)

    except Exception as e:
        print(f"⚠️ Failed to get bounding box: {e}")
        return float('inf')


def draw_intersection_point(doc, point):
    try:
        x = float(point[0])
        y = float(point[1])
        z = 0.0  # Since you don't have Z values

        pt = APoint(x, y, z)

        # Optional: ignore points far from origin to prevent COM errors
        if abs(x) > 1e7 or abs(y) > 1e7:
            print(f"⚠️ Point {pt} is too far from origin — skipping.")
            return

        db_point = doc.ModelSpace.AddPoint(pt)
        db_point.Color = 3  # Green
        print(f"✅ Placed green point at {pt}")

    except COMError as e:
        print(f"❌ COMError while placing point at {point}: {e}")
    except Exception as e:
        print(f"❌ Error while placing point at {point}: {e}")


def load_handle_map():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path   = os.path.join(script_dir, RESULT_CSV)
    print(f"▶ Loading CSV from: {csv_path!r}")
 
    # Use DictReader to handle commas inside quoted text
    with open(csv_path, newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f, quotechar='"', skipinitialspace=True)
        rows = list(reader)
 
    print(f"Raw CSV rows ({len(rows)}):")
    for idx, row in enumerate(rows, start=2):
        print(f"  Line {idx}: Handle={row.get('Handle')!r}, Text={row.get('Text')!r}")
 
    handle_map = {}
    total, dup = 0, 0
    for idx, row in enumerate(rows, start=2):
        total += 1
        h = (row.get('Handle') or '').strip()
        txt = row.get('Text') or ''
        if not h:
            print(f"⚠ Skipping empty-handle row {idx}: {row}")
            continue
        if h in handle_map:
            dup += 1
            print(f"⚠ Duplicate handle at row {idx}: '{h}' (skipping)")
            continue
        handle_map[h] = txt
 
    print(f"\n✅ Loaded {len(handle_map)} unique mappings from {total} CSV rows (duplicates skipped: {dup})\n")
    return handle_map
 
# Connect to AutoCAD
def connect_to_autocad():
    return win32com.client.Dispatch("AutoCAD.Application").ActiveDocument
 
# Get MText entities from a layer
def get_mtexts_from_layer(doc,layer_name):
    return [e for e in doc.ModelSpace if e.ObjectName == 'AcDbMText' and e.Layer == layer_name]
 
# Get polylines and convert to APoint list
def get_polylines_from_layers(obj):
    points = []
    if obj.ObjectName == 'AcDbPolyline':
        coords = obj.Coordinates
        points = [APoint(coords[i], coords[i + 1]) for i in range(0, len(coords), 2)]
    return points
 
# Ray-casting algorithm to check if point is inside polygon
def is_point_inside_polygon(point, polyline):
    inside = False
    if len(polyline) != 0:
        num_vertices = len(polyline)
        x, y = point.x, point.y
        p1x, p1y = polyline[0].x, polyline[0].y
        for i in range(num_vertices + 1):
            p2x, p2y = polyline[i % num_vertices].x, polyline[i % num_vertices].y
            if y > min(p1y, p2y):
                if y <= max(p1y, p2y):
                    if x <= max(p1x, p2x):
                        if p1y != p2y:
                            xinters = (y - p1y) * (p2x - p1x) / (p2y - p1y) + p1x
                        if p1x == p2x or x <= xinters:
                            inside = not inside
            p1x, p1y = p2x, p2y
    return inside
 
 
def format_pt(pt):
    return f"{pt[0]:.3f}, {pt[1]:.3f}, {pt[2]:.3f}"
 
    """
    Deletes all objects found on the given layer.
    """
    objs = get_objects_on_layer(doc, layer_name)
    for obj in objs:
        try:
            obj.Delete()
        except:
            pass
 
def is_geometry(obj):
    """Return True if object is a line/polyline, i.e. supports IntersectWith."""
    return obj.ObjectName in [
        "AcDbLine", "AcDbPolyline",
        "AcDb2dPolyline", "AcDb3dPolyline"
    ]
 
 
def intersect_entities(obj1, obj2, int_type=0):
    """
    Returns a list of 3D intersection points (tuples) between obj1 and obj2.
    """
    points = []
    try:
        pts = obj1.IntersectWith(obj2, int_type)
        for i in range(0, len(pts), 3):
            x = pts[i]
            y = pts[i + 1]
            z = pts[i + 2]
            points.append((x, y, z))
    except:
        pass
    return points
 
def calculate_distance(p1, p2):
    """Returns the 2D Euclidean distance between p1 and p2."""
    return math.sqrt((p2[0] - p1[0]) ** 2 + (p2[1] - p1[1]) ** 2)
 
 
def get_leader_count(mld):
    """
    Return the number of leader lines in an MLeader entity, trying every
    API variation AutoCAD has offered over the years.
    """
    # 1) Newer ActiveX builds: property LeaderCount
    try:
        return mld.LeaderCount  # AutoCAD 2022+   [oai_citation:0‡Autodesk Help](https://help.autodesk.com/view/ACDLT/2024/ENU/?guid=GUID-71008474-8C2E-4E9C-9B40-5BD1B452D587&utm_source=chatgpt.com)
    except (AttributeError, COMError):
        pass
 
    # 2) Older builds: iterate until GetLeaderLineVertices() fails
    i = 0
    while True:
        try:
            mld.GetLeaderLineVertices(i)  # if it succeeds, that leader exists
            i += 1
        except COMError:
            return i
 
def find_grid_for_point(grid_mtexts,grid_raw,x: float, y: float) -> str:
    """
    Given an (x, y) coordinate, return the grid name it falls under based on MText and grid polylines.
    Returns the grid label (mtext.TextString) if found, else None.
    """
 
    point = APoint(x, y)
    for grid_polyline in grid_raw:
        grid_points = get_polylines_from_layers(grid_polyline)
        for mtext in grid_mtexts:
            mtext_point = APoint(mtext.InsertionPoint)
            if is_point_inside_polygon(mtext_point, grid_points):
                if is_point_inside_polygon(point, grid_points):
                    return mtext.TextString
    return None
 
 
def create_line_entity(doc, p1, p2, layer_name="TEMP_GEOM"):
    """Creates a line in ModelSpace from p1 to p2 on the specified layer."""
    ms = doc.ModelSpace
    sp = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, (p1[0], p1[1], 0.0))
    ep = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_R8, (p2[0], p2[1], 0.0))
    try:
        # Ensure layer exists
        try:
            doc.Layers.Item(layer_name)
        except:
            doc.Layers.Add(layer_name)
 
        line_obj = ms.AddLine(sp, ep)
        line_obj.Layer = layer_name
        return line_obj
    except Exception as e:
        print(f"Could not create line: {e}")
        return None
 
 
def connect_autocad():
    """Connects to the running AutoCAD instance and returns the ActiveDocument object."""
    try:
        acad = win32com.client.Dispatch("AutoCAD.Application")
        doc = acad.ActiveDocument
        print("Connected to AutoCAD!")
        return doc
    except Exception as e:
        print(f"Error connecting to AutoCAD: {e}")
        return None
def delete_layer_obj(doc, layer_name):
    """
    Deletes all objects found on the given layer.
    """
    objs = get_objects_on_layer(doc, layer_name)
    for obj in objs:
        try:
            obj.Delete()
        except:
            pass
 
def get_objects_on_layer(doc, layer_name):
    """
    Returns a list of objects on the specified layer.
    """
    sset_name = "PySelectLayer"
    try:
        doc.SelectionSets.Item(sset_name).Delete()
    except:
        pass
    sel_set = doc.SelectionSets.Add(sset_name)
 
    filter_type = [0, 8]  # (object_type, layer_name)
    filter_data = ["*", layer_name]
    ftype_var = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_I2, filter_type)
    fdata_var = win32com.client.VARIANT(pythoncom.VT_ARRAY | pythoncom.VT_VARIANT, filter_data)
 
    # 5 => acSelectionSetAll
    sel_set.Select(5, None, None, ftype_var, fdata_var)
    objs = [obj for obj in sel_set]
    sel_set.Delete()
    return objs
 
def vector_sub(p2, p1):
    """Returns the vector from p1 to p2."""
    return (p2[0] - p1[0], p2[1] - p1[1])
 
 
def vector_length(v):
    """Returns the magnitude (length) of vector v."""
    return math.sqrt(v[0] * v[0] + v[1] * v[1])
 
 
def vector_normalize(v):
    """Returns a normalized (unit) version of vector v."""
    length = vector_length(v)
    return (v[0] / length, v[1] / length) if length > 1e-9 else (0.0, 0.0)

def extend_ray(head, tail, extend_dist):
    """
    Returns a one-sided ray starting just behind the arrowhead
    and extending forward by `extend_dist`.
    """
    dx = head[0] - tail[0]
    dy = head[1] - tail[1]
    length = math.hypot(dx, dy)
    ux, uy = (dx/length, dy/length) if length > 1e-9 else (0.0, 0.0)

    # back up just a hair off the tip so we don't miss a grazing intersection
    start = (head[0] - ux*0.1, head[1] - uy*0.1, head[2])
    # extend forward
    end   = (head[0] + ux*extend_dist, head[1] + uy*extend_dist, head[2])
    return start, end

def extend_line_ends(p1, p2, extend_dist=40.0):
    """Extends the line ends (p1, p2) in both directions by extend_dist."""
    dir_vec = vector_sub(p2, p1)
    dir_unit = vector_normalize(dir_vec)
    p1_ext = (p1[0] - dir_unit[0] * extend_dist, p1[1] - dir_unit[1] * extend_dist)
    p2_ext = (p2[0] + dir_unit[0] * extend_dist, p2[1] + dir_unit[1] * extend_dist)
    return p1_ext, p2_ext
 
def write_mapping_to_csv(mapping, filename="callout_grid_mapping.csv"):
    """
    Writes the nested mapping {grid: {callout: mtext}} to a CSV file in the script's folder.
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    csv_path = os.path.join(script_dir, filename)
    with open(csv_path, "w", newline='', encoding="utf-8") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Grid", "Callout", "MappedText"])
        for grid, cmap in mapping.items():
            for callout, mtext in cmap.items():
                writer.writerow([grid, callout, mtext])
    print(f"✅ Mapping written to {csv_path}")
    
def main():
    doc = connect_autocad()
    mspace = doc.ModelSpace
    mleader_type = "AcDbMLeader"
    grid_mtexts = get_mtexts_from_layer(doc,"GRID")
    grid_raw = get_objects_on_layer(doc, "GRID")
    bore_objs = get_objects_on_layer(doc, "Bore")
    toby_objs = get_objects_on_layer(doc, "TOBY BOX")
    pit_objs = get_objects_on_layer(doc, "BORE PIT")
    dap_objs = get_objects_on_layer(doc, "19X24 DAP (HAND DIG)")
 
    # Read Map
    handleToTextMap = {}
   
    handleToTextMap = load_handle_map()
   
    callout_bore_mapping = {}
    grid = {}
    any_found = False
    for ent in mspace:
        if ent.ObjectName != mleader_type:
            continue
        if ent.ContentBlockName == '' :
            continue
        any_found = True
 
        int_arr = []
        n_leaders = get_leader_count(ent)
 
        for lid in range(n_leaders):
            # ActiveX method name is GetLeaderLineVertices (not *Coordinates*)   [oai_citation:1‡Autodesk Help](https://help.autodesk.com/view/OARX/2024/ENU/?guid=GUID-6531A230-9CD7-49A6-BCA0-E3C9655210E7&utm_source=chatgpt.com)
            # pull out every (x,y,z) triplet:
            verts = list(ent.GetLeaderLineVertices(lid))
            pts = [(verts[i], verts[i+1], verts[i+2]) for i in range(0, len(verts), 3)]
                 
            # # Arrowhead is always the *last* vertex of the leader
            if pts:
                pt1, pt2 = extend_line_ends(pts[0], pts[1], 0)
                line_obj = create_line_entity(doc, pt1, pt2)
                if ent.ContentBlockName != '':
                    print(ent.ContentBlockName)
            
            match_found = False
               
            for bore_obj in bore_objs:
                # If supported
                int_pts = intersect_entities(bore_obj, line_obj)
                if len(int_pts) > 0:
                    #draw_intersection_point(doc, int_pts[0])  # 👈 Add this line
                    callout = ent.ContentBlockName.removeprefix("hexa_")
                    #calculate the distance from the intersection point to the arrowhead
                    dis = calculate_distance(int_pts[0], pts[0])
                    if dis < 0.02:
                        match_found = True
                        mtext = handleToTextMap.get(bore_obj.Handle)
                        print(f"BORE handle {bore_obj.Handle}.")
                        if not mtext:
                            print(f"⚠️ BORE handle {bore_obj.Handle} not in mapping. Skipping.")
                            continue
 
                        grid_number = find_grid_for_point(grid_mtexts, grid_raw, int_pts[0][0], int_pts[0][1])
                        if not grid_number:
                            continue
 
                        if grid_number not in callout_bore_mapping:
                            callout_bore_mapping[grid_number] = {}
 
                        callout_bore_mapping[grid_number][callout] = mtext
                        print(f"✅ Mapped BORE {bore_obj.Handle} → Grid {grid_number}, Callout {callout} = \"{mtext}\"")
            
            if match_found:
                break
 
            # 🔁 TOBY
            if not match_found:
                for toby_obj in toby_objs:
                    int_pts = intersect_entities(toby_obj, line_obj)
                    if not int_pts:
                        continue
                    print(f"✅ Found intersection points: {int_pts}")
                    callout = ent.ContentBlockName.removeprefix("hexa_")
                    dis = calculate_distance(int_pts[0], pts[0])
                    print(f"📏 DAP Distance to arrowhead: {dis:.4f}")
    
                    if dis < 2.0:
                        match_found = True
                        print("✅ Within tolerance, proceeding...")
                        mtext = handleToTextMap.get(toby_obj.Handle)
                        if not mtext:
                            print(f"⚠️ TOBY handle {toby_obj.Handle} not found in Part 1 mapping.")
                            continue
                        
                        grid_number = find_grid_for_point(grid_mtexts, grid_raw, int_pts[0][0], int_pts[0][1])
                        print(f"🧭 Grid resolved to: {grid_number}")
    
                        if not grid_number:
                            print("⚠️ Grid not found, skipping.")
                            continue
    
                        if grid_number not in callout_bore_mapping:
                            callout_bore_mapping[grid_number] = {}
    
                        callout_bore_mapping[grid_number][callout] = mtext
                        print(f"✅ Mapped TOBY {toby_obj.Handle} → Grid {grid_number}, Callout {callout} = \"{mtext}\"")
                    else:
                        print(f"⚠️ Distance {dis:.4f} too large — skipped.")
            
            #🔁Daps
            if not match_found:
                for dap_obj in dap_objs:
                    #print(f"\n🔍 Checking DAP object: {dap_obj.Handle}")
                    int_pts = intersect_entities(dap_obj, line_obj)
    
                    if not int_pts:
                        #print("❌ No intersection points found for DAP.")
                        continue
                    #draw_intersection_point(doc, int_pts[0])  # 👈 Add this line
                    print(f"✅ Found intersection points: {int_pts}")
    
                    callout = ent.ContentBlockName.removeprefix("hexa_")
                    #dis = calculate_min_distance_to_entity(dap_obj,pts[0])
                    dis = calculate_distance(int_pts[0], pts[0])
                    print(f"📏 {dap_obj.Handle}Distance to arrowhead: {dis:.4f}")
                    print(f"📍 Intersects DAP at: {int_pts[0]}")
                    print(f"📍 Intersects Arrow at: {pts[0]}")
                    if dis < 2.0:
                        match_found= True
                        print("✅ Within tolerance for DAP, proceeding...{dap_obj.Handle}")
    
                        mtext = handleToTextMap.get(dap_obj.Handle)
                        print(f"dap_obj handle {dap_obj.Handle}.")
                        if not mtext:
                            print(f"⚠️ DAP handle {dap_obj.Handle} not found in Part 1 mapping.")
                            continue
    
                        grid_number = find_grid_for_point(grid_mtexts, grid_raw, int_pts[0][0], int_pts[0][1])
                        print(f"🧭 Grid resolved to: {grid_number}")
    
                        if not grid_number:
                            print("⚠️ Grid not found for DAP, skipping.")
                            continue
    
                        if grid_number not in callout_bore_mapping:
                            callout_bore_mapping[grid_number] = {}
    
                        callout_bore_mapping[grid_number][callout] = mtext
                        print(f"✅ Mapped DAP {dap_obj.Handle} → Grid {grid_number}, Callout {callout} = \"{mtext}\"")
                    else:
                        print(f"⚠️ Distance {dis:.4f} too large for DAP — skipped.")
            
            # 🔁 BORE PIT
            if not match_found:
                for pit_obj in pit_objs:
                    int_pts = intersect_entities(pit_obj, line_obj)
    
                    if not int_pts:
                        continue
    
                    callout = ent.ContentBlockName.removeprefix("hexa_")
                    #print(f"📍 Arrow tip 0: {pts[0]}") #this is the exact location for Arrowhead Tip
                    #print(f"📍 Intersects PIT at: {int_pts[0]}")
                    dis = calculate_distance(int_pts[0], pts[0])
                    print(f"📏 {pit_obj.Handle} PIT Distance to arrowhead: {dis:.4f}")

                    print("✅ Dis for PIT {did:.4f}, proceeding...")
                    if dis < 2.0:
                        match_found = True
                        print("✅ Within tolerance for PIT, proceeding...")
    
                        mtext = handleToTextMap.get(pit_obj.Handle)
                        print(f"pit_obj handle {pit_obj.Handle}.")
                        if not mtext:
                            print(f"⚠️ PIT handle {pit_obj.Handle} not found in Part 1 mapping.")
                            continue
    
                        grid_number = find_grid_for_point(grid_mtexts, grid_raw, int_pts[0][0], int_pts[0][1])
                        print(f"🧭 Grid resolved to: {grid_number}")
    
                        if not grid_number:
                            print("⚠️ Grid not found for PIT, skipping.")
                            continue
    
                        if grid_number not in callout_bore_mapping:
                            callout_bore_mapping[grid_number] = {}
    
                        callout_bore_mapping[grid_number][callout] = mtext
                        print(f"✅ Mapped PIT {pit_obj.Handle} → Grid {grid_number}, Callout {callout} = \"{mtext}\"")
                    
                    #add else if you want to add a message for missed pit case of2.0- 5.0 (review case)
                    else:
                        print(f"⚠️ Distance {dis:.4f} too large for PIT — skipped.")
 
    delete_layer_obj(doc, "TEMP_GEOM")
 
    if not any_found:
        print("No MLEADER entities found in ModelSpace.")
        return
    
    #print(callout_bore_mapping)
    write_mapping_to_csv(callout_bore_mapping)
    # Output final nested mapping
    print("\n--- Final Callout-Grid Mapping ---")
    for grid, cmap in callout_bore_mapping.items():
        print(f"Grid {grid}:")
        for call, sub in cmap.items():
            print(f"  {call} -> {sub}")
 
  
if __name__ == "__main__":
    main()