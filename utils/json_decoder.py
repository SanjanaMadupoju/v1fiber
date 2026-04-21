import json
import datetime
from decimal import Decimal


class json_decoder(json.JSONDecoder):
  def default(self, obj):
    return super().default(obj)
    # if isinstance(obj, Decimal):
    #   return float(obj)
    # if isinstance(obj, datetime.datetime):
    #   return obj.isoformat()
    
    # return super().default(obj)
  