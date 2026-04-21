from com.accolite.v1fiber.dbo.StreetHouseHoldMapping import StreetHouseHoldMapping


class Household:
  def __init__(self):
    pass

  def upload(self, data):
    # repopulate street_household_mapping data
    street_household_mapping = StreetHouseHoldMapping()
    
    # TBD: upload data to database household table
    # TBD

    street_household_mapping.createStreetWiseHouseHolds(forceCreate=True)
