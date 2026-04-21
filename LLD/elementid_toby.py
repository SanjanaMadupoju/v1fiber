from qgis.PyQt.QtCore import QVariant
from qgis.core import (
    QgsProject,
    QgsExpression,
    QgsFeatureRequest,
    QgsVectorLayer,
    edit
)
 
dap_layer = QgsProject.instance().mapLayersByName("Hexatronics Toby Box")[0]
fdh_layer = QgsProject.instance().mapLayersByName("Hexatronics Distribution Areas")[0]
 
if 'ELEMENTID' not in [field.name() for field in dap_layer.fields()]:
    dap_layer.dataProvider().addAttributes([QgsField("ELEMENTID", QVariant.Int)])
    dap_layer.updateFields()
 
elementid_idx = dap_layer.fields().indexFromName("ELEMENTID")
 
 
with edit(dap_layer):
    for fdh in fdh_layer.getFeatures():
        fdh_geom = fdh.geometry()
        name=fdh['ELEMENTID']
        element_id_counter=1
 
        dap_request = QgsFeatureRequest().setFilterRect(fdh_geom.boundingBox())
        dap_candidates = dap_layer.getFeatures(dap_request)
        element_id = 0
        for dap in dap_candidates:
            if dap.geometry().intersects(fdh_geom):
                element_id = f"{name}-HH-0{element_id_counter}" if element_id_counter < 10 else f"{name}-HH-{element_id_counter}"
                dap['ELEMENTID'] = element_id
                dap_layer.updateFeature(dap)
                element_id_counter += 1
 
print("Finished updating 'ELEMENTID' fields for TobyBox.")