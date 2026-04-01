from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0038_support_article_rating'),
    ]

    operations = [
        migrations.CreateModel(
            name='ArticolBlog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('titlu', models.CharField(max_length=255)),
                ('slug', models.SlugField(max_length=255, unique=True)),
                ('excerpt', models.TextField(blank=True, max_length=400)),
                ('continut_html', models.TextField(blank=True)),
                ('imagine', models.ImageField(blank=True, null=True, upload_to='blog/')),
                ('categorie', models.CharField(
                    choices=[
                        ('nunta', 'Nuntă'),
                        ('botez', 'Botez'),
                        ('invitatii', 'Invitații digitale'),
                        ('organizare', 'Organizare'),
                        ('tendinte', 'Tendințe'),
                    ],
                    default='invitatii',
                    max_length=30,
                )),
                ('publicat', models.BooleanField(default=False)),
                ('featured', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Articol blog',
                'verbose_name_plural': 'Articole blog',
                'ordering': ['-created_at'],
            },
        ),
    ]
