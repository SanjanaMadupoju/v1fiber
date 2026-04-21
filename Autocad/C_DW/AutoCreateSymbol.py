from pyautocad import Autocad, APoint
import math
import os

# '''
# Author : accolite - Madupoju Sanjana
# description : Creates a symbol with text inside it, where the text increments with each symbol created.
# '''

class AutoCreateSymbol:
    COUNTER_FILE = os.path.join(os.path.dirname(__file__), "symbol_counter.txt")

    @staticmethod
    def polar(pt, angle, distance):
        return APoint(
            pt[0] + distance * math.cos(angle),
            pt[1] + distance * math.sin(angle),
            pt[2]
        )

    @classmethod
    def get_next_counter(cls):
        if os.path.exists(cls.COUNTER_FILE):
            with open(cls.COUNTER_FILE, 'r') as f:
                counter = int(f.read().strip() or '0')
        else:
            counter = 0
        counter += 1
        with open(cls.COUNTER_FILE, 'w') as f:
            f.write(str(counter))
        return counter

    def __init__(self, acad):
        self.acad = acad
        self.counter = self.get_next_counter()

    def create_symbol(self):
        self.acad.doc.SetVariable("DIMSCALE", 25)
        
        pt = APoint(self.acad.doc.Utility.GetPoint(APoint(0, 0, 0), "Specify insertion point: "))
        
        self.acad.doc.SendCommand(f'_polygon 6 c {pt.x},{pt.y} I 10\n')
        
        hexagon = self.acad.ActiveDocument.ModelSpace.Item(self.acad.ActiveDocument.ModelSpace.Count - 1)
        hexagon.Color = 256 
        
        text = self.acad.model.AddText(str(self.counter), pt, 5)
        text.Color = 0 
        text.Alignment = 4
        text.TextAlignmentPoint = pt
        
        arrow_start = self.polar(pt, math.pi, 10)
        arrow_mid = self.polar(arrow_start, math.pi, 10)
        arrow_end = self.polar(arrow_mid, 0.75 * math.pi, 20)
        
        self.acad.doc.SendCommand('._DIMCLRD 256\n') 
        self.acad.doc.SendCommand(f'._qleader {arrow_end.x},{arrow_end.y},{arrow_end.z} {arrow_mid.x},{arrow_mid.y},{arrow_mid.z} {arrow_start.x},{arrow_start.y},{arrow_start.z} I 0 S\n\n')
        mtext = self.acad.ActiveDocument.ModelSpace.Item(self.acad.ActiveDocument.ModelSpace.Count - 1)
        if mtext.ObjectName == 'AcDbMText':
            mtext.Delete()

        print(f"Symbol {self.counter} created at {pt}")

if __name__ == "__main__":
    acad = Autocad()
    symbol_creator = AutoCreateSymbol(acad)
    symbol_creator.create_symbol()