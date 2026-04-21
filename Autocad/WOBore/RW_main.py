import sys
from com.accolite.v1fiber.Autocad.WOBore.NonOverlappingRW import NonOverlappingRW as NFDH
from com.accolite.v1fiber.Autocad.WOBore.right_of_way import right_of_way as NOLT
from com.accolite.v1fiber.Autocad.WOBore.example import NonOverlappingRW as FRun
from com.accolite.v1fiber.Autocad.WOBore.example import NonOverlappingRW as FRun
from com.accolite.v1fiber.Autocad.WOBore.example import NonOverlappingRW as BFDH
  
  
class RW_main:
    
    def __init__(self):
        pass
    
    
    def run(self):
        standard_input_values = f"""
            please enter:\n\t1. R/W for Entire OLT\n\t2. Non overlapping R/W for Entire OLT\n\t
            3. R/W for one fdh\n\t 4. Non overlapping R/W for one fdh \n\t5. Non overlapping R/W and Borelines with 4 offset"""
        print(standard_input_values)
        user_input = int(input("enter no.:"))
        if  user_input > 5:
            print('Invalid input, ', standard_input_values)
        else:
            try:
                if user_input == 1:
                    exit()
                    runAutomation = TobisRun()
                    runAutomation.run()
                elif user_input == 2:
                    runAutomation = NOLT()
                    runAutomation.run()
                elif user_input == 3:
                    exit()
                    runAutomation = CBRun()
                    runAutomation.run()
                elif user_input == 4:
                    runAutomation = NFDH()
                    runAutomation.run()
                elif user_input == 5:
                    runAutomation =BFDH()
                    runAutomation.run()
                elif user_input == 6:
                    exit()
                    runAutomation = HRun(schema,table,table1,db)
                    runAutomation.run()
                else:
                    print('Invalid input (', user_input, ')', standard_input_values)
            except ValueError:
                print('Invalid input (', user_input, ')', standard_input_values)