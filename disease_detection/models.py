from django.db import models
from django.conf import settings

class DiseaseReport(models.Model):
    DISEASE_CHOICES = [
        ('healthy', 'Healthy'),
        ('flacherie', 'Flacherie'),
        ('grasserie', 'Grasserie'),
        ('muscardine', 'Muscardine'),
        ('pebrine', 'Pebrine'),
    ]

    farmer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='disease_reports'
    )
    image = models.ImageField(upload_to='disease_images/')
    predicted_disease = models.CharField(max_length=50, choices=DISEASE_CHOICES)
    confidence_score = models.FloatField()
    treatment_suggestion = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    village_or_taluk = models.CharField(max_length=150, null=True, blank=True)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)

    def __str__(self):
        return f"{self.farmer.username} — {self.predicted_disease}"