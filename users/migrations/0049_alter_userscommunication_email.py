from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0048_remove_userscommunication_unique_primary_user_communication_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='userscommunication',
            name='email',
            field=models.EmailField(
                max_length=254,
                blank=True,
                null=True
            ),
        ),
    ]