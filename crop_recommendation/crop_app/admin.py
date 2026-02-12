from django.contrib import admin
from .models import CropPrediction

@admin.register(CropPrediction)
class CropPredictionAdmin(admin.ModelAdmin):
    list_display = ('predicted_crop', 'nitrogen', 'phosphorus', 'potassium', 
                   'temperature', 'humidity', 'ph', 'rainfall', 'prediction_date', 'confidence')
    list_filter = ('predicted_crop', 'prediction_date')
    search_fields = ('predicted_crop',)