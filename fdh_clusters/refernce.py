# for adding acl_id value
from qgis.core import QgsProject, QgsField
from PyQt5.QtCore import QVariant

def generate_acl_id(layer_name, field_name="acl_id"):
    layer = QgsProject.instance().mapLayersByName(layer_name)[0]
    
    layer.startEditing()

    field_names = [field.name() for field in layer.fields()]
    if field_name not in field_names:
        layer.dataProvider().addAttributes([QgsField(field_name, QVariant.Int)])
        layer.updateFields()
        print(f"Field '{field_name}' added.")

    next_id = 1
    for feature in layer.getFeatures():
        feature[field_name] = next_id
        layer.updateFeature(feature)
        next_id += 1
    
    layer.commitChanges()
    layer.triggerRepaint()

    print(f"Unique {field_name} generated for all features.")
generate_acl_id("Hexatronics Addresses")

# -----------------------------------------------------------------------
# for generaating unique values

from qgis.core import QgsProject

# Get the layer by name (replace 'your_layer_name' with your actual layer name)
layer = QgsProject.instance().mapLayersByName('highway')[0]

# Create a set to store unique street names
unique_fullstreets = set()

# Loop through the features and collect unique fullstreet values
for feature in layer.getFeatures():
    fullstreet_value = feature['name']
    if fullstreet_value is not None:  # Ignore None values if present
        unique_fullstreets.add(fullstreet_value)

# Print the unique fullstreet values
for name in unique_fullstreets:
    print(name)

# ----------------------------------------------------------------------------------------
# update street name
CASE
    
    WHEN "street_nam"  = 'TANNER RD' or "street_nam" = 'Tanner Rd' THEN 'Tanner Road'
    WHEN "street_nam" = 'Brechner St' OR "street_nam" = 'BRECHNER ST' THEN 'Brechner Street'
    WHEN "street_nam" = 'Brechner St' OR "street_nam" = 'BRECHNER ST' THEN 'Brechner Street'
    ELSE "fullstreet"
END

street name:
Seagate St
LAYTON AVE
Tabb Ave
Scottville St
Hanley Dr
Baldock Ave
FULLER ST
MARINE DR
TANSBORO ST
ELGIN BLVD
ABADY LN
Pillar Ave
Lowell Ave
BOYD LN
MARINER BLVD
Curry Dr
Scottville Street
Brewster Rd
RILEY LN
12468 Curry Dr
Bagdad St
CENTENNIAL ST
BRUNI DR
WENDAL ST
GWEN LN
Roble Ave
BELKTON AVE
BRANCHVILLE RD
Laramore St
GRAYWOOD AVE
Cecil Ct
SPENCER CT
VARDON CT
Centennial St
ROBLE AVE
KRISTA DR
Topaz St
CORRINE AVE
CURRY DR
Right Curve Rd
TWIN DOLPHIN DR
LARAMORE ST
Chamberlain S
PIA CT
SCOTTVILLE ST
Spencer Ct
NEVILLE DR
BELSPRING AVE
Tansboro St
Panama Ave
TALLWOOD ST
RHINE AVE
LANDFAIR ST
ELISE LN
SEBASTIAN DR
LAMONT DR
BAGDAD ST
GOLDDUST RD
Rockford St
SANTEE ST
Lauren Dr
SEAGATE ST
LUCKY LN
TRACY ST
NOCKLYN RD
KATHERWOOD ST
PARNELL AVE
Barclay Ave
NULL
BALDOCK AVE
Branchville Rd
Shafton Rd
Lawrence St
Lamont Dr
Santee St
KILLIAN ST
Layton Avenue
Enchantment Dr
KATHERWOOD S
BOCK LN
ROCKFORD ST
TRITON DR
Rhine Ave
HANCOCK AVE
SILVERDALE AVE
GRAPEWOOD RD
Lamont D
KATHERWOOD
BREWSTER RD
LAWRENCE ST
CECIL CT
Oneida St
PENDLETON ST
BRISTOL LN
ZAGNUT LN
GAINSBORO AVE
COVEWOOD DR
PANAMA AVE
Siam Dr
PIERPOINT AVE
COLCHESTER AVE
Boyd Ln
BROOKSIDE ST
PILLAR AVE SPRING HIL
TOPAZ ST
Brookside St
CHAMBERLAIN ST
Mariner Blvd
Layton Ave
LOWELL AVE
WOODRIDGE LN
Colchester Ave
PENNA ST
Wendal St
Centennial Street
OSLO AVE
PILLAR AVE
QUEEN AVE
NAVY DR
Shafton Rd,
Fenian Dr
LANDOVER BLVD
TALPA ST
Pendleton St
JAY CT
HANLEY DR
BARCLAY AVE
HARPER ST
RIGHT CURVE RD
Silverdale Ave
SHAFTON RD
Parnell Ave
ENCHANTMENT DR
Belkton Ave
TABB AVE
KINGWAY LN
PILLAR AVE SPRING HILL
JO ANN CT
Woodridge Ln
Landover Blvd,
PENTON ST
SIAM DR
LAUREN DR
PILLAR AV
SCHALEKAMP DR
ONEIDA ST
Killian St
MAUNA LOA CT
Landover Blvd

name:
Tallwood Street
Siam Drive
Grapewood Road
Vardon Court
Schalekamp Drive
Odham Street
Rhine Avenue
Evergreen Woods Trail
Kadri Boulevard
Katherwood Street
Medical Center Drive
Lauren Drive
Landfair Street
Belkton Avenue
Spencer Court
Pendleton Street
Blythewood Drive
Crowly Court
Yardley Court
Elgin Boulevard
Scottville Street
Irving Street
Cradock Street
Shadydale Avenue
Thorngrove Way
T P Trail
Penna Street
Cobra Street
Pia Court
Bock Lane
Landover Boulevard
Boswell Road
Bruni Drive
Thrush Street
Belspring Avenue
Covewood Drive
Brewster Road
Tracy Street
Golddust Road
Eddington Road
Oslo Avenue
Parnell Avenue
Graywood Avenue
Branchville Road
Seagate Street
San Antonio Road
Neville Drive
Ortega Avenue
Coral Reef Court
Eldron Street
Navy Drive
Fuller Street
Brookside Street
Mariner Boulevard
Powell Road
Krista Drive
Tabb Avenue
Shafton Road
Nodoc Road
Silverdale Avenue
Deerfield Avenue
Mauna Loa Court
Highgrove Road
Zagnut Lane
Wendal Street
Riley Lane
Lamont Drive
Delbarton Street
Nocklyn Road
Sebastian Drive
Panama Avenue
Shadow Creek Drive
Talpa Street
Cecil Court
Springwood Road
Lucky Lane
Lawrence Street
Curry Drive
Layton Avenue
Bagdad Street
Mayberry Road
Kingway Lane
Brightstone Place
Laramore Street
Hancock Avenue
Higate Road
Pierpoint Avenue
Jay Court
Bristol Lane
Oberon Avenue
Jo Ann Court
Queen Avenue
Kirkshire Lane
Greystone Drive
Fairdale Lane
Gwen Lane
Brickell Court
Harper Street
Corrine Avenue
Penton Street
Boyd Lane
Siena Avenue
Tara Street
Pillar Avenue
Gainsboro Avenue
Bali Lane
Hanley Drive
Barclay Avenue
Alliance Avenue
Right Curve Road
Fairhaven Avenue
Santee Street
Seybold Drive
Centennial Street
Curtiss Lane
Colchester Avenue
Roble Avenue
Balfour Street
Brackenwood Drive
Lola Drive
Enchantment Drive
Lombardy Street
Elise Lane
Secretariat Run
Partridge Street
Abady Lane
Topaz Street
Oneida Street
Bromley Avenue
Woodridge Lane
Flintlock Drive
Gulf Bay Lane
Fenian Drive
Baldock Avenue
Lowell Avenue
Ocean Breeze Drive
Killian Street
Triton Drive
Tansboro Street
Rockford Street
Wellington Road
Dellbrook Avenue
Chamberlain Street
Marine Drive