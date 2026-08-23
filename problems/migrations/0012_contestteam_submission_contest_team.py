from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('problems', '0011_alter_testcase_input_data'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='ContestTeam',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('team_name', models.CharField(max_length=120, verbose_name='Jamoa nomi')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Yaratilgan vaqt')),
                ('contest', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='teams', to='problems.contest', verbose_name='Musobaqa')),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='created_teams', to=settings.AUTH_USER_MODEL, verbose_name='Yaratuvchi')),
                ('members', models.ManyToManyField(blank=True, related_name='contest_teams', to=settings.AUTH_USER_MODEL, verbose_name='Jamoa a\'zolari')),
            ],
            options={
                'unique_together': {('contest', 'team_name')},
            },
        ),
        migrations.AddField(
            model_name='submission',
            name='contest_team',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='submissions', to='problems.contestteam', verbose_name='Jamoa'),
        ),
    ]
