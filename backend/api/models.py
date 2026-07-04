from django.db import models
from django.contrib.auth.models import User

class ScanHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    image = models.ImageField(upload_to="scans/")
    extracted_text = models.TextField()
    script = models.CharField(max_length=50)
    confidence = models.FloatField(default=0.0)
    transliteration = models.TextField(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.script
    
