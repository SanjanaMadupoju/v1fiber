import traceback
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import create_engine

# from tobis.utils.config_util import get_config_file_section_prop_values
from com.accolite.v1fiber.utils.config_util import get_config_file_section_prop_values


Base = declarative_base()
config_file: str = "./config/config.ini"

class db_util_production:
  
  _instance = None
  def __new__(cls):
    if cls._instance is None:
      cls._instance = super().__new__(cls)
      cls._instance.connection_string = cls._instance.get_connection_string()
      cls._instance.engine = create_engine(cls._instance.connection_string, pool_size=5, max_overflow=0)
      cls._instance.Session = sessionmaker(bind=cls._instance.engine)
    return cls._instance
  
  def get_connection_string(self):
    props = get_config_file_section_prop_values("database", config_file=config_file)
    server = props.get("server")
    database = props.get("database_production")
    username = props.get("username")
    password = props.get("password")
    return f"postgresql://{username}:{password}@{server}:5432/{database}"
  
  def execute(self, query, is_dcl, **params):
    with self.Session() as session:
      cursor_result = session.execute(text(query), params)
      if is_dcl:
        print(params)
        if params["is_commit"]:
          session.commit()
        return None, None, None
      
      metadata = cursor_result.cursor.description
      columns = [column[0] for column in metadata]
      columns_types_info = [column[1] for column in metadata]
      rows = cursor_result.fetchall()
      data = [dict(zip(columns, row)) for row in rows]
      return data, columns, columns_types_info
    return None, None, None

  def execute_dcl(self, query, **params):
    return self.execute(query, True, **params)[0]

  def execute_query(self, query, **params):
    return self.execute(query, False, is_commit=True, **params)[0]

  
  def execute_dcls(self, lstQueries):
      session=None
      for lstQueryIdx in range(len(lstQueries)):
        lstQuery = lstQueries[lstQueryIdx]
        try:
          if lstQueryIdx%50==0:
              with self.Session() as s:
                session=s
          if lstQueryIdx%50 == 0:
            session.execute(text(lstQuery))
          elif lstQueryIdx%50 == 49:
            session.execute(text(lstQuery))
            session.commit()
          else:
            session.execute(text(lstQuery))
        except Exception as e:
          print(str(e))
          traceback.print_exc()
      session.commit()
    
  def check_typing(self, metadata, result):
    data = []
    for row in result:
      row_data = {}
      for i, value in enumerate(row):
        column_name = metadata[i]['name']
        row_data[column_name] = value
      data.append(row_data)
    return data

  def close_connection(self):
    self.Session.close_all()