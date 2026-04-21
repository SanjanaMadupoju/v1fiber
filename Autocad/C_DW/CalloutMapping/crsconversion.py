from pyautocad import Autocad

from pyproj import Transformer

acad = Autocad(create_if_not_exists=True)

print("✅ Connected to AutoCAD.")

block_name_input = input("🔍 Enter the block name you want to select: ").strip()

selected_block = None

for obj in acad.iter_objects('AcDbBlockReference'):

    if obj.EffectiveName.lower() == block_name_input.lower():

        selected_block = obj

        break

if not selected_block:

    print(f"❌ No block found with name: {block_name_input}")

    exit()
x, y = selected_block.InsertionPoint[0], selected_block.InsertionPoint[1]

print(f"\n🗺️ Original coordinates (Drawing CRS):\nX: {x}, Y: {y}")

transformer = Transformer.from_crs("EPSG:2237", "EPSG:4326", always_xy=True)

lon, lat = transformer.transform(x, y)

print(f"\n🌍 Transformed coordinates (EPSG:4326 - WGS84):\nLongitude: {lon}, Latitude: {lat}")