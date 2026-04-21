import pandas as pd
from shapely import wkb
from shapely.geometry import LineString
from rtree import index

from com.accolite.v1fiber.dbo.SQLQuery import SQLQuery
from com.accolite.v1fiber.utils.db_util import db_util


class StreetHouseHoldMapping:
  def __init__(self, schema):
    self.sqlQueries =  SQLQuery(schema)
    self.db = db_util()
    pass

  def createStreetWiseHouseHolds(self, forceCreate=False):
    # create steet to household mapping row count
    rows = [1]
    try:
      rows = self.db.execute_query(self.sqlQueries.getStreetHouseholdMappingRowCount())
      print('getStreetHouseholdMappingRowCount', rows)
      
    except Exception as e:
      if 'does not exist' in str(e):
        print('relation "street_household_mapping" does not exist')
        rows = None

    if not forceCreate and rows is not None and len(rows) > 0 and rows[0].get('count') > 0:
      return
    
    # drop and create street to household mapping
    print("Street Household mapping creation .... in progress")
    self.db.execute_dcl(self.sqlQueries.repopulateStreetHouseholdMapping(), is_commit=True)
    print("Street Household mapping creation .... completed")
    

  def getStreetWiseHouseHolds(self):
    self.createStreetWiseHouseHolds()

    # # get street to household mapping data
    # rows = self.db.execute_query(self.sqlQueries.prepare_input_data())
    rows = [1231]
    return rows
  
  def updateStreets(self):
    self.db.execute_dcl(self.sqlQueries.updateStreetTable(), is_commit=True)
    pass
  