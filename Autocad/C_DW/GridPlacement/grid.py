from pyautocad import Autocad, APoint, aDouble

def select_closed_polyline():
    acad = Autocad(create_if_not_exists=True)
    print("Please select a closed polyline.")
    
    # Create a selection set and prompt the user to select entities
    try:
        selection = acad.doc.SelectionSets.Add("SS1")
    except:
        acad.doc.SelectionSets.Item("SS1").Delete()
        selection = acad.doc.SelectionSets.Add("SS1")

    selection.SelectOnScreen()

    # Iterate through selected entities
    for entity in selection:
        # Check if the selected entity is a closed polyline
        if entity.ObjectName == "AcDbPolyline":
            if entity.Closed:
                print("yes")
                return
            else:
                print("Selected polyline is not closed.")
                return
    
    print("No closed polyline selected.")
    selection.Delete()  # Clean up the selection set

if __name__ == "__main__":
    select_closed_polyline()
