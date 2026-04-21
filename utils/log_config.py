import logging
import os
from logging.handlers import RotatingFileHandler

# Create a logs directory if it doesn't exist
logs_dir = 'logs'
os.makedirs(logs_dir, exist_ok=True)

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)

# Create a rotating file handler
log_file = os.path.join(logs_dir, 'app.log')
max_log_size_bytes = 1 * 1024 * 1024  # Set the maximum size of each conf file
backup_count = 2  # Number of backup conf files to keep
file_handler = RotatingFileHandler(log_file, maxBytes=max_log_size_bytes, backupCount=backup_count)
file_handler.setLevel(logging.DEBUG)

# Define the conf formatter
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)

# Add the file handler to the logger
logger.addHandler(file_handler)

