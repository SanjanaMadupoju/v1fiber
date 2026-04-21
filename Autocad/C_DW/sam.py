from pyautocad import Autocad, APoint
import math
import time

class HexagonWithMLeader:
    def __init__(self):
        self.acad = Autocad()
        self.counter = 0  # Counter for numbering the hexagons

    @staticmethod
    def polar(pt, angle, distance):
        return APoint(
            pt[0] + distance * math.cos(angle),
            pt[1] + distance * math.sin(angle),
            pt[2]
        )
    
    def run(self):
        # while True:
            command = self.acad.doc.Utility.GetString(False, "Press 'l' for left or 'r' for right to add annotation (or 'q' to quit): ")
            # print(command)
            # command = input("\nPress 'l' for left or 'r' for right to add annotation (or 'q' to quit): ")
            if command.lower() == 'l' or command.lower() == 'r':
                print(command)
                self.create_hexagon_with_mleader(command)
            # else:
            #     break
    
    def create_hexagon_with_mleader(self, command):
        # Increment counter for unique numbering
        self.counter += 1

        # Prompt for the hexagon insertion point
        pt = APoint(self.acad.doc.Utility.GetPoint(APoint(0, 0, 0), "Specify insertion point: "))

        # Draw a hexagon (6-sided polygon) with radius 10, centered at pt
        self.acad.doc.SendCommand(f'_polygon 6 c {pt.x},{pt.y} I 3.5\n')

        # Get the last created hexagon object and set its color to ByLayer (256)
        hexagon = self.acad.ActiveDocument.ModelSpace.Item(self.acad.ActiveDocument.ModelSpace.Count - 1)
        hexagon.Color = 256  # ByLayer color

        # Add centered text in the hexagon with the counter as content
        text = self.acad.model.AddText(str(self.counter), pt, 2.5)  # Text size 5 units
        text.Color = 0  # Set text color to black
        text.Alignment = 4  # Centered alignment
        text.TextAlignmentPoint = pt  # Align text to the center of the hexagon
        
        if command=='l':
            arrow_start = self.polar(pt, math.pi, 3.5)
            arrow_mid = self.polar(arrow_start, math.pi, 3.5)
            arrow_end = self.polar(arrow_mid, 0.75 * math.pi, 3.5)
            self.acad.doc.SendCommand(f'_mleader O C N A Y 1 X H {arrow_end.x},{arrow_end.y},{arrow_end.z} {arrow_start.x-1},{arrow_start.y},{arrow_start.z}\n\n')
        else:
            arrow_start = self.polar(pt, 0, 3.5) # Use angle 0 for right 
            arrow_mid = self.polar(arrow_start, 0, 3.5) 
            arrow_end = self.polar(arrow_mid, 0.25 * math.pi, 3.5)
            self.acad.doc.SendCommand(f'_mleader O C N A Y 1 X H {arrow_end.x},{arrow_end.y},{arrow_end.z} {arrow_start.x+1},{arrow_start.y},{arrow_start.z}\n\n')
        leader = self.acad.ActiveDocument.ModelSpace.Item(self.acad.ActiveDocument.ModelSpace.Count - 1)

        # Set the arrowhead size property, if available
        try:
            leader.ArrowheadSize = 1  # Set arrowhead size to 2.5
        except AttributeError:
            print("The ArrowheadSize property is not available.")
        print(f"Hexagon with ID {self.counter} created at {pt} with MLeader attached.")


def main():
    hexagon_creator = HexagonWithMLeader()
    hexagon_creator.run()

if __name__ == "__main__":
    main()
