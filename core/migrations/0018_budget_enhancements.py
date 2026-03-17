from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0017_budget"),
    ]

    operations = [
        migrations.AddField(
            model_name="invitatie",
            name="currency",
            field=models.CharField(
                choices=[("RON", "RON"), ("EUR", "EUR"), ("USD", "USD")],
                default="RON",
                max_length=3,
            ),
        ),
        migrations.CreateModel(
            name="Vendor",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=255)),
                ("email", models.EmailField(blank=True, default="", max_length=254)),
                ("phone", models.CharField(blank=True, default="", max_length=64)),
                ("notes", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "event",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="vendors",
                        to="core.invitatie",
                    ),
                ),
            ],
            options={
                "ordering": ["name"],
            },
        ),
        migrations.AddField(
            model_name="budgetitem",
            name="attachment",
            field=models.FileField(blank=True, null=True, upload_to="budget/receipts/"),
        ),
        migrations.AddField(
            model_name="budgetitem",
            name="due_date",
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="budgetitem",
            name="status",
            field=models.CharField(
                choices=[("UNPAID", "Unpaid"), ("PARTIAL", "Partial"), ("PAID", "Paid")],
                default="UNPAID",
                max_length=12,
            ),
        ),
        migrations.AddField(
            model_name="budgetitem",
            name="vendor_ref",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="budget_items",
                to="core.vendor",
            ),
        ),
    ]
