#has the common functions which is used for all the classes
from qgis.core import (
    QgsVectorLayer,
    QgsGeometry,
    QgsFeature,
    QgsField
)
import PyQt5

class common_functions:
    
    def __init__(self, db, dbp):
        self.db = db 
        self.dbp=dbp
    
    def get_Columns(self, name,schema):
        try:
            column_names = []
            if schema == 'WO7':
                column_names = self.db.execute_query(self.getColumns(f'{name}',schema))
            else:
                column_names = self.dbp.execute_query(self.getColumns(f'{name}',schema))
            filtered_column_names = [
                f'"{col["column_name"]}"' 
                if any(char.isupper() for char in col["column_name"]) or ' ' in col["column_name"] or not col["column_name"].isalnum()
                else col["column_name"]
                for col in column_names
                if col['column_name'] not in ['geom']
            ]
            column_list = ', '.join(filtered_column_names)
            return column_list
        except Exception as e:
            raise Exception(str(e))
    
    def getColumns(self, table_name, schema):
        return(
            f"""
                SELECT column_name
                FROM information_schema.columns
                WHERE table_schema = '{schema}' AND table_name = '{table_name}'
            """
        )
        
    def query_to_vector_layer(self, rows, geom_type):
        layer = QgsVectorLayer(f'{geom_type}?crs=EPSG:2237', "parcels", "memory")
        
        # Get the data provider
        provider = layer.dataProvider()
        
        # Define fields based on the first row (assuming all rows have the same structure)
        if rows:
            fields = []
            for key in rows[0].keys():
                if key != 'geom':  # Exclude geometry from attributes
                    fields.append(QgsField(key, PyQt5.QtCore.QVariant.String))
            
            # Add geometry field if needed
            fields.append(QgsField("geom", PyQt5.QtCore.QVariant.String))

            provider.addAttributes(fields)
            layer.updateFields()
        
            # Add features to the layer
            for row in rows:
                feature = QgsFeature()
                # Set geometry from WKT
                feature.setGeometry(QgsGeometry.fromWkt(row['geom']))
                # Set attributes (excluding the geometry)
                attributes = []
                for key in row.keys() :
                    if key != 'geom':
                        if row[key]!= None:
                            attributes.append(str(row[key]))
                        else:
                            attributes.append(row[key])
                            
                feature.setAttributes(attributes)
                provider.addFeature(feature)
        
        return layer