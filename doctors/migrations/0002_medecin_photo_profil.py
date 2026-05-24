from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('doctors', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='medecin',
            name='photo_profil',
            field=models.ImageField(
                blank=True,
                null=True,
                upload_to='medecins/photos/',
                verbose_name='Photo professionnelle',
                help_text='Photo affichée sur votre fiche médecin (optionnelle).',
            ),
        ),
    ]
