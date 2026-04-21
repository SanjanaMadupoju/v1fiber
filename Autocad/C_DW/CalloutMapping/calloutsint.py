import sys
# import pythoncom
from pyautocad import Autocad
from comtypes import COMError
 
 
def format_pt(pt):
    return f"{pt[0]:.3f}, {pt[1]:.3f}, {pt[2]:.3f}"
 
 
def get_leader_count(mld):
    """
    Return the number of leader lines in an MLeader entity, trying every
    API variation AutoCAD has offered over the years.
    """
    # 1) Newer ActiveX builds: property LeaderCount
    try:
        return mld.LeaderCount            # AutoCAD 2022+   [oai_citation:0‡Autodesk Help](https://help.autodesk.com/view/ACDLT/2024/ENU/?guid=GUID-71008474-8C2E-4E9C-9B40-5BD1B452D587&utm_source=chatgpt.com)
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
 
 
def main():
    # pythoncom.CoInitialize()
    acad = Autocad(create_if_not_exists=False)
    doc = acad.doc
    mspace = doc.ModelSpace
    mleader_type = "AcDbMLeader"
 
    any_found = False
    for ent in mspace:
        if ent.ObjectName != mleader_type:
            continue
        any_found = True
 
        print(f"\n=== MLeader  Handle {ent.Handle}  ===")
        n_leaders = get_leader_count(ent)
 
        for lid in range(n_leaders):
            # ActiveX method name is GetLeaderLineVertices (not *Coordinates*)   [oai_citation:1‡Autodesk Help](https://help.autodesk.com/view/OARX/2024/ENU/?guid=GUID-6531A230-9CD7-49A6-BCA0-E3C9655210E7&utm_source=chatgpt.com)
            verts = list(ent.GetLeaderLineVertices(lid))
            pts = list(zip(verts[0::3], verts[1::3], verts[2::3]))
 
            print(f"  Leader {lid}:")
            for vidx, pt in enumerate(pts):
                print(f"    ▸ vertex {vidx}: {format_pt(pt)}")
 
            # Arrowhead is always the *last* vertex of the leader
            if pts:
                print(f"    Arrow head: {format_pt(pts[-1])}")
 
    if not any_found:
        print("No MLEADER entities found in ModelSpace.")
 
 
if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"Error: {exc!s}", file=sys.stderr)
        sys.exit(1)