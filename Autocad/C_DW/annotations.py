from pyautocad import Autocad, APoint

# '''
# Author : accolite - Madupoju Sanjana
# description : prints the predefined data along symbol with incrementing number into AutoCAD 
# '''

class AutocadAnnotations:
    def __init__(self):
        self.acad = Autocad()
        self.counter = 0

    def run(self):
        """Main annotation function"""
        try:
            # Increment counter
            self.counter += 1
            pt = APoint(self.acad.doc.Utility.GetPoint(APoint(0, 0, 0), "Specify insertion point: "))
        
            self.acad.doc.SendCommand(f'_polygon 6 c {pt.x},{pt.y} I 10\n')
            
            # Get the last created object and set color to ByLayer (256)
            hexagon = self.acad.ActiveDocument.ModelSpace.Item(self.acad.ActiveDocument.ModelSpace.Count - 1)
            hexagon.Color = 256  # Set to ByLayer color
            
            print("counter:",self.counter)
            text = self.acad.model.AddText(str(self.counter), pt, 5)
            text.Color = 0  # Set text color to black
            text.Alignment = 4
            text.TextAlignmentPoint = pt
           
            # Get choice from user
            choice = int(input("Enter 1 to print 'BORE', or 2 to print 'DIG', or 3 to print 'PL': "))
            
            # Determine display text based on choice
            if choice == 1:
                display_text = "BORE & PLACE\nRTX-HEX-XX-WAY"
            elif choice == 2:
                display_text = "DIG 4'X4' PIT\nDAP-X-WAY\nSTA. XX+XX"
            elif choice == 3:
                display_text = "PL. NEW *X* IN 4'X4' PIT\nSERVES X GRAND AV\nSTA. XX+XX"
            else:
                display_text = "Invalid"
        
            offsetDistX = 20  # Distance to offset text from the hexagon center to the right
            offsetDistY = 5   # Distance to offset text from the hexagon center upwards
            rightPt = APoint(pt[0] + offsetDistX, pt[1])  # Right point
            upRightPt = APoint(rightPt.x, rightPt.y + offsetDistY) 

            mtext = self.acad.model.AddMText(upRightPt, 100, display_text)  # 100 is the width of the mtext
            mtext.Height = 4  # Set the height of mtext

            mtext.Color = 7  # Set color of displayText to black (ByLayer)
            
            return True
            
        except Exception as e:
            print(f"Error: {str(e)}")
            return False

def main():
    annotations = AutocadAnnotations()
    while True:
        command = input("\nPress 'yes' or 'y' to add annotation (or 'q' to quit): ")
        if command.lower() == 'yes' or command.lower() == 'y':
            annotations.run()
        else:
            break

if __name__ == "__main__":
    main()