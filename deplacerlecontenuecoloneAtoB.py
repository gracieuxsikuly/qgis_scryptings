from qgis.core import QgsProject, QgsField, QgsFeature
from PyQt5.QtCore import QVariant

# Récupérer la couche active
layer = iface.activeLayer()
if not layer:
    raise Exception("Aucune couche sélectionnée. Veuillez sélectionner une couche.")

# Vérifier que les champs existent
fields = layer.fields()
field_names = [field.name() for field in fields]

if 'Aeroport_wikipedia_link' not in field_names:
    raise Exception(f"La colonne 'Aeroport_wikipedia_link' n'existe pas dans la couche. Colonnes disponibles: {field_names}")

# Vérifier si la colonne wikipedia_link existe, sinon la créer
if 'wikipedia_link' not in field_names:
    layer.startEditing()
    layer.addAttribute(QgsField('wikipedia_link', QVariant.String))
    layer.commitChanges()
    print("Colonne 'wikipedia_link' créée")

# Récupérer l'index des colonnes
source_idx = fields.indexFromName('Aeroport_wikipedia_link')
target_idx = fields.indexFromName('wikipedia_link')

# Commencer l'édition
layer.startEditing()

# Parcourir toutes les entités
for feature in layer.getFeatures():
    # Récupérer la valeur de wikipedia_link
    source_value = feature['Aeroport_wikipedia_link']
    
    if source_value:
        # Mettre à jour wiki_link avec la valeur
        layer.changeAttributeValue(feature.id(), target_idx, source_value)
        # Optionnel : vider la colonne source
        layer.changeAttributeValue(feature.id(), source_idx, None)
        print(f"Valeur déplacée: {source_value}")

# Sauvegarder les modifications
layer.commitChanges()

print(f"Opération terminée. {layer.featureCount()} entités traitées.")