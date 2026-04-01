from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0036_activity_log'),
    ]

    operations = [
        migrations.CreateModel(
            name='DarDigital',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('activ', models.BooleanField(default=False)),
                ('mesaj_intro', models.TextField(blank=True, default='Dacă doriți să ne oferiți un dar simbolic, vă mulțumim din suflet!', max_length=500)),
                ('sume_sugerate', models.CharField(blank=True, default='50,100,200,500', max_length=200, help_text='Sume separate prin virgulă (RON)')),
                ('moneda', models.CharField(default='RON', max_length=10)),
                ('stripe_account', models.CharField(blank=True, max_length=100, help_text='Stripe Connected Account ID (opțional)')),
                ('invitation', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='dar_digital', to='core.invitatie')),
            ],
        ),
        migrations.CreateModel(
            name='DaruriPrimite',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('nume_donator', models.CharField(max_length=255)),
                ('email_donator', models.CharField(blank=True, max_length=255)),
                ('mesaj', models.TextField(blank=True, max_length=500)),
                ('suma', models.DecimalField(decimal_places=2, max_digits=10)),
                ('moneda', models.CharField(default='RON', max_length=10)),
                ('status', models.CharField(choices=[('pending', 'În așteptare'), ('paid', 'Plătit'), ('failed', 'Eșuat')], default='pending', max_length=20)),
                ('stripe_payment_intent', models.CharField(blank=True, max_length=200)),
                ('stripe_client_secret', models.CharField(blank=True, max_length=500)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('paid_at', models.DateTimeField(blank=True, null=True)),
                ('budget_item_created', models.BooleanField(default=False)),
                ('invitation', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='daruri_primite', to='core.invitatie')),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
    ]
