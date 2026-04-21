import configparser

def _read_config_file(config_file: str):
  parser = configparser.ConfigParser()
  parser.read(config_file)
  return parser

def get_config_file_section_prop_values(section: str, config_file:str ='./config.ini'):
  parser = _read_config_file(config_file)
  section = parser[section]
  options = dict(section.items()) if section is not None else None
  return options

def get_config_file_section_prop_value(section: str, prop_name: str, config_file:str ='config.ini'):
  parser = _read_config_file(config_file)
  return parser.get(section, prop_name)
