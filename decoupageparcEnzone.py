from qgis.core import *
from shapely.geometry import Polygon
from shapely.ops import unary_union
import shapely.wkt

layer_name = "Limite__parc_national_des_virunga_20200312_shp"
layer_list = QgsProject.instance().mapLayersByName(layer_name)

if not layer_list:
    raise Exception("Couche introuvable ! Vérifie le nom exact dans QGIS.")
layer = layer_list[0]

# --- 1. Vérifier et reprojeter en UTM 35S si nécessaire ---
crs_utm = QgsCoordinateReferenceSystem("EPSG:32735")  # UTM 35S WGS84
crs_wgs84 = QgsCoordinateReferenceSystem("EPSG:4326")  # WGS84

if layer.crs() != crs_utm:
    # Reprojection vers UTM 35S pour des calculs précis en mètres
    reprojected = processing.run(
        "native:reprojectlayer",
        {
            "INPUT": layer,
            "TARGET_CRS": crs_utm,
            "OUTPUT": "memory:"
        }
    )["OUTPUT"]
    layer = reprojected
    print("Reprojection vers UTM 35S effectuée")

# --- 2. Dissoudre toute la couche ---
dissolved = processing.run(
    "native:dissolve",
    {
        "INPUT": layer,
        "FIELD": [],
        "OUTPUT": "memory:"
    }
)["OUTPUT"]

feat = next(dissolved.getFeatures(), None)
if feat is None:
    raise Exception("La couche dissoute ne contient aucune géométrie.")

geom = feat.geometry()

# Convertir en Shapely
shp_geom = shapely.wkt.loads(geom.asWkt())

# Si GeometryCollection, extraire les polygones
if shp_geom.geom_type == "GeometryCollection":
    polys = [g for g in shp_geom.geoms if g.geom_type in ("Polygon", "MultiPolygon")]
    if len(polys) == 0:
        raise Exception("Aucun polygone valide dans la géométrie.")
    shp_geom = unary_union(polys)

# --- 3. Calcul des rectangles de découpe horizontale ---
minx, miny, maxx, maxy = shp_geom.bounds
height = (maxy - miny) / 2

# Créer un rectangle de découpe pour chaque zone (découpe horizontale)
zone_a_poly = Polygon([
    (minx - 1000, miny),
    (maxx + 1000, miny),
    (maxx + 1000, miny + height),
    (minx - 1000, miny + height),
    (minx - 1000, miny)
])

zone_b_poly = Polygon([
    (minx - 1000, miny + height),
    (maxx + 1000, miny + height),
    (maxx + 1000, miny + 2 * height),
    (minx - 1000, miny + 2 * height),
    (minx - 1000, miny + height)
])

zone_c_poly = Polygon([
    (minx - 1000, miny + 2 * height),
    (maxx + 1000, miny + 2 * height),
    (maxx + 1000, maxy),
    (minx - 1000, maxy),
    (minx - 1000, miny + 2 * height)
])

# --- 4. Découper le polygone principal avec chaque zone ---
zone_a_geom = shp_geom.intersection(zone_a_poly)
zone_b_geom = shp_geom.intersection(zone_b_poly)
# zone_c_geom = shp_geom.intersection(zone_c_poly)

# --- 5. Création de la couche en UTM 35S ---
vl_utm = QgsVectorLayer("Polygon?crs=EPSG:32735", "Zones_3_horizontales_UTM35S", "memory")
prov_utm = vl_utm.dataProvider()
prov_utm.addAttributes([QgsField("zone", QVariant.String), QgsField("surface_ha", QVariant.Double)])
vl_utm.updateFields()

# Liste des zones avec leurs géométries
zones = [
    ("Zone A", zone_a_geom),
    ("Zone B", zone_b_geom),
    # ("Zone C", zone_c_geom)
]

for zone_name, zone_geom in zones:
    # Si la géométrie est un MultiPolygon, on crée un feature par polygone
    if zone_geom.geom_type == "MultiPolygon":
        for poly in zone_geom.geoms:
            feat = QgsFeature()
            feat.setGeometry(QgsGeometry.fromWkt(poly.wkt))
            surface_ha = poly.area / 10000  # Conversion m² en hectares
            feat.setAttributes([zone_name, round(surface_ha, 2)])
            prov_utm.addFeature(feat)
    elif zone_geom.geom_type == "Polygon":
        feat = QgsFeature()
        feat.setGeometry(QgsGeometry.fromWkt(zone_geom.wkt))
        surface_ha = zone_geom.area / 10000  # Conversion m² en hectares
        feat.setAttributes([zone_name, round(surface_ha, 2)])
        prov_utm.addFeature(feat)
    else:
        print(f"Géométrie non traitée pour {zone_name}: {zone_geom.geom_type}")

vl_utm.updateExtents()
QgsProject.instance().addMapLayer(vl_utm)

# --- 6. Créer aussi une version WGS84 avec reprojection complète ---
# Reprojection de toute la couche UTM vers WGS84
vl_wgs84 = processing.run(
    "native:reprojectlayer",
    {
        "INPUT": vl_utm,
        "TARGET_CRS": crs_wgs84,
        "OUTPUT": "memory:"
    }
)["OUTPUT"]

vl_wgs84.setName("Zones_3_horizontales_WGS84")
QgsProject.instance().addMapLayer(vl_wgs84)

print("Découpe horizontale réussie en 2 zones !")
print("Deux couches créées :")
print("- Zones_3_horizontales_UTM35S (en mètres pour les calculs)")
print("- Zones_3_horizontales_WGS84 (en degrés pour l'affichage)")

# Vérification des surfaces en UTM (mètres carrés)
surface_originale = shp_geom.area
surface_zones = zone_a_geom.area + zone_b_geom.area
# surface_zones = zone_a_geom.area + zone_b_geom.area

print(f"\nVérification des surfaces (UTM 35S):")
print(f"Surface originale : {surface_originale:,.2f} m² ({surface_originale/10000:,.2f} ha)")
print(f"Surface Zone A : {zone_a_geom.area:,.2f} m² ({zone_a_geom.area/10000:,.2f} ha)")
print(f"Surface Zone B : {zone_b_geom.area:,.2f} m² ({zone_b_geom.area/10000:,.2f} ha)")
# print(f"Surface Zone C : {zone_c_geom.area:,.2f} m² ({zone_c_geom.area/10000:,.2f} ha)")
print(f"Surface totale zones : {surface_zones:,.2f} m² ({surface_zones/10000:,.2f} ha)")
print(f"Différence : {abs(surface_originale - surface_zones):.2f} m²")

# Affichage des dimensions
print(f"\nDimensions du polygone (UTM 35S):")
print(f"Largeur : {maxx - minx:,.2f} m")
print(f"Hauteur : {maxy - miny:,.2f} m")
print(f"Hauteur de chaque zone : {height:,.2f} m")

print(f"\nLes 3 zones sont prêtes à être utilisées !")
print("Chaque zone est un polygone complet avec sa surface en hectares.")