from django.db import models


class User(models.Model):
    user_id = models.CharField(max_length=16, unique=True, primary_key=True)
    is_admin = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user_id
