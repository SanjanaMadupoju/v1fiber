import sys

from com.accolite.v1fiber.tobisPlacement.run import Run as TobisRun
from com.accolite.v1fiber.disolve_parcel.Run import Run as DPRun
from com.accolite.v1fiber.conduit_boundary.Run import Run as CBRun
from com.accolite.v1fiber.fdh_cluster.Main1 import Main3 as FDHRun
# from com.accolite.v1fiber.fdh_clusters.Multipoint import Run as FDHRun
from com.accolite.v1fiber.Autocad.WOBore.RW_main import RW_main as FRun
from com.accolite.v1fiber.HLD.Cluster import Cluster as HRun
from com.accolite.v1fiber.RW.base_map import base_map as BRun
from com.accolite.v1fiber.C_DW.House_Boundaries.basemap import basemap as BARun
# from com.accolite.v1fiber.C_DW.Project_Path.project_path import project_path as BARun

if __name__ == "__main__":
  args = sys.argv
  # print(args)
  schema = "WO7"
#   table = "parcels_citr_0015"
  table = "parcels_test"
  db = "v1fiber-wo7-dev"
  
  # print("enter 1.tobis 2.Disolve_parsels 3.Conduit_Boundaries 4.FDHClustering")
  # input=int(input())
  standard_input_values = 'please pass the argument as:\n\t1. Tobis\n\t2. Disolve Parsels\n\t3. Conduit Boundaries\n\t4. FDH Clustering\n\t5. R/W for fdh\n\t6.HLD'
  if len(args) <= 1:
    print('Input argument is missing, ', standard_input_values)
  else:
    try:
      input = int(args[1])
      if input == 1:
        table = '"WO7".citrus_parcels'
        streets = '"WO7".citrus_streets'
        valid_addr = '"WO7".citrus_parcels_valid'
        runAutomation = TobisRun(schema, table, valid_addr, streets, db)
        # runAutomation = TobisRun()
        runAutomation.run()
      elif input == 2:
        runAutomation = DPRun(schema, table, db)
        runAutomation.run()
      elif input == 3:
        runAutomation = CBRun(schema, table, db)
        runAutomation.run()
      elif input == 4:
        table = "glendale"
        table1 = "FDHStreetLine"
        runAutomation = FDHRun(schema,table,table1,db)
        runAutomation.run()
      elif input == 5:
        runAutomation =FRun()
        runAutomation.run()
      elif input == 6:
        table = "glendale1"
        table1 = "FDHStreetLine"
        runAutomation = HRun(schema,table,table1,db)
        runAutomation.run()
      elif input == 7:
        runAutomation = BRun()
        runAutomation.run()
      elif input == 8:
        runAutomation = BARun()
        runAutomation.run()
      else:
        print('Invalid input (', args[1], ')', standard_input_values)
    except ValueError:
      print('Invalid input (', args[1], ')', standard_input_values)

