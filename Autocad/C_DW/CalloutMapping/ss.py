import win32com.client

def get_crs_via_command():
    try:
        acad = win32com.client.Dispatch("AutoCAD.Application")
        doc = acad.ActiveDocument
        
        # Get the coordinate system variable
        cs = doc.GetVariable("GEOCOORDINATESYSTEM")
        return cs
        
    except Exception as e:
        return f"Error: {e}"

crs = get_crs_via_command()
print(f"Current CRS: {crs}")