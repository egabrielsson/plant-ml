import uuid
from django.db import models


class User(models.Model):
    user_id = models.CharField(max_length=16, unique=True, primary_key=True)
    is_admin = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user_id


class Prediction(models.Model):
    prediction_id = models.UUIDField(default=uuid.uuid4, editable=False, db_index=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='predictions', db_column='userId')
    rank = models.IntegerField()
    species_id = models.CharField(max_length=50)
    species_name = models.CharField(max_length=255)
    confidence = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'predictions'
        ordering = ['-created_at', 'rank']

    def __str__(self):
        return f"{self.user.user_id} - {self.species_name} (rank {self.rank}, confidence: {self.confidence:.2f})"


class CareInstructions(models.Model):
    """Stores the generated care instructions from Ollama model for a prediction group."""
    prediction_id = models.UUIDField(db_index=True, unique=True)
    care_instructions = models.TextField()
    common_name = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'care_instructions'

    def __str__(self):
        return f"Care for {self.common_name or self.prediction_id}"
