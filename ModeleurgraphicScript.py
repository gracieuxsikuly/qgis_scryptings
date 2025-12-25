"""
Model exported as python.
Name : ModelCVKk_exercice1
Group : 
With QGIS : 34012
"""

from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterVectorLayer
from qgis.core import QgsProcessingParameterFeatureSink
import processing


class Modelcvkk_exercice1(QgsProcessingAlgorithm):

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterVectorLayer('entrelimiterdc', 'EntreLimiteRDC', types=[QgsProcessing.TypeVectorPolygon], defaultValue=None))
        self.addParameter(QgsProcessingParameterVectorLayer('couche_limitecvkk_en_entrerr', 'Couche_LimiteCVKK_en_entrerr', types=[QgsProcessing.TypeVectorPolygon], defaultValue=None))
        self.addParameter(QgsProcessingParameterVectorLayer('pistealldrc_aourairport', 'PisteAllDRC_aourAirPort', types=[QgsProcessing.TypeVectorPoint], defaultValue=None))
        self.addParameter(QgsProcessingParameterFeatureSink('Tempossortie50km', 'TemposSortie50km', type=QgsProcessing.TypeVectorAnyGeometry, createByDefault=True, defaultValue='TEMPORARY_OUTPUT'))
        self.addParameter(QgsProcessingParameterFeatureSink('Pistezonetempos_limite_drc', 'PisteZoneTempos_limite_DRC', type=QgsProcessing.TypeVectorAnyGeometry, createByDefault=True, defaultValue='TEMPORARY_OUTPUT'))
        self.addParameter(QgsProcessingParameterFeatureSink('Pistetemposeulementcvkk', 'PisteTempoSeulementCVKK', type=QgsProcessing.TypeVectorAnyGeometry, createByDefault=True, defaultValue=None))

    def processAlgorithm(self, parameters, context, model_feedback):
        # Use a multi-step feedback, so that individual child algorithm progress reports are adjusted for the
        # overall progress through the model
        feedback = QgsProcessingMultiStepFeedback(4, model_feedback)
        results = {}
        outputs = {}

        # Tempos50kmCVKK
        alg_params = {
            'DISSOLVE': False,
            'DISTANCE': 0.45045,
            'END_CAP_STYLE': 0,  # Rond
            'INPUT': parameters['couche_limitecvkk_en_entrerr'],
            'JOIN_STYLE': 0,  # Rond
            'MITER_LIMIT': 2,
            'SEGMENTS': 5,
            'SEPARATE_DISJOINT': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['Tempos50kmcvkk'] = processing.run('native:buffer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(1)
        if feedback.isCanceled():
            return {}

        # ResteBuffer50kmDRClimite
        alg_params = {
            'INPUT': outputs['Tempos50kmcvkk']['OUTPUT'],
            'OVERLAY': parameters['entrelimiterdc'],
            'OUTPUT': parameters['Tempossortie50km']
        }
        outputs['Restebuffer50kmdrclimite'] = processing.run('native:clip', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        results['Tempossortie50km'] = outputs['Restebuffer50kmdrclimite']['OUTPUT']

        feedback.setCurrentStep(2)
        if feedback.isCanceled():
            return {}

        # RestePisteAll_tempos50km
        alg_params = {
            'INPUT': parameters['pistealldrc_aourairport'],
            'OVERLAY': outputs['Restebuffer50kmdrclimite']['OUTPUT'],
            'OUTPUT': parameters['Pistezonetempos_limite_drc']
        }
        outputs['Restepisteall_tempos50km'] = processing.run('native:clip', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        results['Pistezonetempos_limite_drc'] = outputs['Restepisteall_tempos50km']['OUTPUT']

        feedback.setCurrentStep(3)
        if feedback.isCanceled():
            return {}

        # DifférencePisteCouloir_ET_tempo
        alg_params = {
            'GRID_SIZE': None,
            'INPUT': outputs['Restepisteall_tempos50km']['OUTPUT'],
            'OVERLAY': parameters['couche_limitecvkk_en_entrerr'],
            'OUTPUT': parameters['Pistetemposeulementcvkk']
        }
        outputs['Diffrencepistecouloir_et_tempo'] = processing.run('native:difference', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        results['Pistetemposeulementcvkk'] = outputs['Diffrencepistecouloir_et_tempo']['OUTPUT']
        return results

    def name(self):
        return 'ModelCVKk_exercice1'

    def displayName(self):
        return 'ModelCVKk_exercice1'

    def group(self):
        return ''

    def groupId(self):
        return ''

    def createInstance(self):
        return Modelcvkk_exercice1()
