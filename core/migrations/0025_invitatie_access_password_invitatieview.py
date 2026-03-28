from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0024_add_total_guests_expected'),
    ]

    operations = [
        migrations.AddField(
            model_name='invitatie',
            name='access_password',
            field=models.CharField(
                blank=True,
                default='',
                help_text='Lasă gol pentru acces liber. Completează pentru a proteja invitația cu parolă.',
                max_length=128,
            ),
        ),
        migrations.CreateModel(
            name='InvitatieView',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('ip_hash', models.CharField(max_length=64)),
                ('device', models.CharField(
                    blank=True,
                    choices=[('mobile', 'Mobile'), ('desktop', 'Desktop'), ('tablet', 'Tablet')],
                    default='',
                    max_length=10,
                )),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('invitatie', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='views',
                    to='core.invitatie',
                )),
            ],
            options={
                'ordering': ['-created_at'],
                'indexes': [
                    models.Index(fields=['invitatie', 'created_at'], name='core_invita_invitat_idx'),
                ],
            },
        ),
    ]
