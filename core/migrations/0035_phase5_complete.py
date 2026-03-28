from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0034_collab_granular_perms"),
    ]

    operations = [
        migrations.AddField(
            model_name="checklisttask",
            name="assignee_name",
            field=models.CharField(blank=True, default="", max_length=200),
        ),
    ]
