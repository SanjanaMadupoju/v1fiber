
class InvalidSQL(Exception):
    def __init__(self, sql=None):

        self.message = "The Generated SQL is Invalid"
        self.sql = sql

    def __str__(self):

        return f' {self.message}\n SQL: {self.sql}'
    
class DBConnectionError(Exception):
    def __init__(self):
        self.message = "DB Connection Error"

    def __str__(self):
        return self.message
    
class DataLoadError(Exception):
    def __init__(self):
        self.message = "JSON Data Load Error"

    def __str__(self):
        return self.message
    
class ApexParserError(Exception):
    def __init__(self):
        self.message = "Apex Parser Error Encountered"

    def __str__(self):
        return self.message
