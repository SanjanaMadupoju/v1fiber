from qgis.core import QgsProject, QgsCoordinateReferenceSystem, QgsProcessingUtils
from qgis.utils import iface
import processing
 
def reproject_all_layers_to_2236():
    """
    Reproject all layers in the current QGIS project to EPSG:2236
    """
    name, ok = QInputDialog.getText(None, "Enter Details", "Please enter crs(number):")
    target_crs = 0
    if ok and name.strip():
        target_crs = QgsCoordinateReferenceSystem(f'EPSG:{name.strip()}')
    else:
        return 
    project = QgsProject.instance()
    layers = project.mapLayers().values()
    processed_layers = []
    skipped_layers = []
    for layer in layers:
        try:
            layer_name = layer.name()
            current_crs = layer.crs()
            print(f"Processing layer: {layer_name}")
            print(f"Current CRS: {current_crs.authid()}")
            if current_crs.authid() == f'EPSG:{name.strip()}':
                print(f"Layer '{layer_name}' is already in EPSG:{name.strip()}. Skipping...")
                skipped_layers.append(layer_name)
                continue
            print("here")
            result = processing.run("native:reprojectlayer", {
                'INPUT': layer,
                'TARGET_CRS': target_crs,
                'OUTPUT': 'memory:'  
            })
            reprojected_layer = result['OUTPUT']
            reprojected_layer.setName(layer_name + f'_{name.strip()}')
            project.addMapLayer(reprojected_layer)
            processed_layers.append(layer_name)
            print(f"Successfully reprojected '{layer_name}' to EPSG:{name.strip()}")
        except Exception as e:
            print(f"Error processing layer '{layer.name()}': {str(e)}")
            continue
  
    iface.mapCanvas().refresh()
    print("\n" + "="*50)
    print("REPROJECTION SUMMARY")
    print("="*50)
    print(f"Successfully processed: {len(processed_layers)} layers")
    print(f"Skipped (already EPSG:2236): {len(skipped_layers)} layers")
    if processed_layers:
        print("\nProcessed layers:")
        for layer_name in processed_layers:
            print(f"  - {layer_name}")
    if skipped_layers:
        print("\nSkipped layers:")
        for layer_name in skipped_layers:
            print(f"  - {layer_name}")
 
reproject_all_layers_to_2236()