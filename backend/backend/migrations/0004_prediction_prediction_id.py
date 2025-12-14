from django.db import migrations, models
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('backend', '0003_prediction'),
    ]

    operations = [
        migrations.AddField(
            model_name='prediction',
            name='prediction_id',
            field=models.UUIDField(db_index=True, default=uuid.uuid4, editable=False),
        ),
    ]
