import pandas as pd
from shapely import wkb
from shapely.geometry import LineString
from rtree import index

from com.accolite.v1fiber.dbo.SQLQuery import SQLQuery
from com.accolite.v1fiber.utils.db_util import db_util

from com.accolite.v1fiber.dbo.StreetHouseHoldMapping import StreetHouseHoldMapping


class Street:
  def __init__(self, schema):
    self.sqlQueries =  SQLQuery(schema)
    self.db = db_util()
    
    pass
  
  def createStreetDumps(self):
    # create street dumps from qgis streetline input table
    self.db.execute_dcl(self.sqlQueries.createStreetDumps(), is_commit=True)
    self.db.execute_dcl(self.sqlQueries.recreateStreetHouseholdMappingTable(), is_commit=True)


  def upload(self, data):
    # repopulate street_household_mapping data
    street_household_mapping = StreetHouseHoldMapping()
    
    # TBD: upload data to database Street table
    # TBD

    self.db.execute_dcl(self.sqlQueries.recreateStreetHouseholdMappingTable(), is_commit=True)
