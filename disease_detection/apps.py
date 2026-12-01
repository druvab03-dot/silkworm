from django.apps import AppConfig


class DiseaseDetectionConfig(AppConfig):
    name = 'disease_detection'

    def ready(self):
        from . import outbreak
        outbreak.connect_signals()
