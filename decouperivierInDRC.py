from qgis.core import QgsProject
import processing

print("=== Début du script ===")

# Noms EXACTS de tes couches
nom_rivieres = "OSM_RDC_hydro_surfacique_riv_211205"
nom_rdc = "Reprojeté"

# Vérification des couches
layers_riv = QgsProject.instance().mapLayersByName(nom_rivieres)
if not layers_riv:
    print("❌ La couche des rivières n'existe PAS : ", nom_rivieres)
    raise SystemExit
else:
    rivieres = layers_riv[0]
    print("✔ Couche rivières trouvée :", nom_rivieres)

layers_rdc = QgsProject.instance().mapLayersByName(nom_rdc)
if not layers_rdc:
    print("❌ La couche RDC n'existe PAS : ", nom_rdc)
    raise SystemExit
else:
    rdc = layers_rdc[0]
    print("✔ Couche RDC trouvée :", nom_rdc)

# 1️⃣ Dissoudre la RDC (au cas où il y a plusieurs polygones)
print("➡ Dissolution de la RDC...")
rdc_diss = processing.run("native:dissolve", {
    'INPUT': rdc,
    'OUTPUT': 'memory:'
})['OUTPUT']
print("✔ Dissolution OK.")

# 2️⃣ Réparer les géométries des rivières
print("➡ Réparation des géométries des rivières...")
rivieres_reparees = processing.run("native:fixgeometries", {
    'INPUT': rivieres,
    'OUTPUT': 'memory:'
})['OUTPUT']
print("✔ Réparation des géométries terminée.")

# 3️⃣ CLIP : garder uniquement les parties des rivières qui sont À L'INTÉRIEUR de la RDC
print("➡ Découpe des rivières à l'intérieur de la RDC...")
rivieres_interieures = processing.run("native:clip", {
    'INPUT': rivieres_reparees,
    'OVERLAY': rdc_diss,
    'OUTPUT': 'memory:'
})['OUTPUT']
print("✔ Découpe des rivières intérieures terminée.")

# 4️⃣ Ajouter la couche résultat
QgsProject.instance().addMapLayer(rivieres_interieures)
print("🎉 Résultat ajouté à la carte : Rivières à l'intérieur de la RDC.")