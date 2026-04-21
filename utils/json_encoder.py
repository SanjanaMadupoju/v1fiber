import json
import datetime
from decimal import Decimal


class json_encoder(json.JSONEncoder):
  def default(self, obj):
    if isinstance(obj, Decimal):
      return float(obj)
    if isinstance(obj, datetime.datetime):
      return obj.isoformat()
    
    return super().default(obj)
