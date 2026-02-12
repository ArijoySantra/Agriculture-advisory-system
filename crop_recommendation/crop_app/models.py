from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator

class UserInfo(models.Model):
    """Custom user model mapped to your existing userinfo1 table"""
    
    user_id = models.AutoField(primary_key=True, db_column='user_id')
    first_name = models.CharField(max_length=50, db_column='first_name')
    last_name = models.CharField(max_length=50, db_column='last_name')
    phone_number = models.CharField(max_length=15, unique=True, db_column='phone_number')
    dob = models.DateField(db_column='dob')
    #govt_id = models.CharField(max_length=50, unique=True, db_column='govt_id')
    email = models.CharField(max_length=100, unique=True, db_column='email')
    password = models.CharField(max_length=255, db_column='password')
    
    class Meta:
        db_table = 'userinfo1'  # Your existing MySQL table
        managed = False         # Table already exists - DON'T CREATE/MODIFY
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return f"{self.first_name} {self.last_name} ({self.email})"
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"
    
    @property
    def is_authenticated(self):
        """Django compatibility property for templates"""
        return True


class CropPrediction(models.Model):
    """Store crop predictions - MODIFIED to work without Django auth"""
    
    # Changed from ForeignKey to IntegerField
    user_id = models.IntegerField(null=True, blank=True, db_index=True)
    
    # Input parameters
    nitrogen = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(140)],
        help_text="Nitrogen content in ppm (0-140)"
    )
    phosphorus = models.FloatField(
        validators=[MinValueValidator(5), MaxValueValidator(145)],
        help_text="Phosphorus content in ppm (5-145)"
    )
    potassium = models.FloatField(
        validators=[MinValueValidator(5), MaxValueValidator(205)],
        help_text="Potassium content in ppm (5-205)"
    )
    temperature = models.FloatField(
        validators=[MinValueValidator(8), MaxValueValidator(44)],
        help_text="Temperature in °C (8-44)"
    )
    humidity = models.FloatField(
        validators=[MinValueValidator(14), MaxValueValidator(100)],
        help_text="Humidity percentage (14-100)"
    )
    ph = models.FloatField(
        validators=[MinValueValidator(3.5), MaxValueValidator(9.5)],
        help_text="Soil pH level (3.5-9.5)"
    )
    rainfall = models.FloatField(
        validators=[MinValueValidator(20), MaxValueValidator(300)],
        help_text="Rainfall in mm (20-300)"
    )
    
    # Output
    predicted_crop = models.CharField(max_length=100, db_index=True)
    confidence = models.FloatField(null=True, blank=True)
    
    # Metadata
    prediction_date = models.DateTimeField(auto_now_add=True, db_index=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    is_saved = models.BooleanField(default=True)
    
    class Meta:
        ordering = ['-prediction_date']
        verbose_name = 'Crop Prediction'
        verbose_name_plural = 'Crop Predictions'
        indexes = [
            models.Index(fields=['user_id', 'prediction_date']),
            models.Index(fields=['predicted_crop']),
        ]
    
    def __str__(self):
        return f"User {self.user_id} - {self.predicted_crop} ({self.confidence:.1f}%)"
    
    @property
    def formatted_date(self):
        return self.prediction_date.strftime("%b %d, %Y")
    
    @property
    def confidence_level(self):
        if self.confidence >= 80:
            return "High"
        elif self.confidence >= 60:
            return "Medium"
        else:
            return "Low"


class ContactMessage(models.Model):
    """Store contact form messages - KEPT AS IS"""
    
    name = models.CharField(max_length=100)
    email = models.EmailField()
    subject = models.CharField(max_length=200)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Contact Message'
        verbose_name_plural = 'Contact Messages'
    
    def __str__(self):
        return f"Message from {self.name} - {self.subject[:30]}"