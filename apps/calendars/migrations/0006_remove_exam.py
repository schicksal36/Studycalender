# 시험 모델 제거
from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('calendars', '0005_rollback_exam_statistics'),
    ]

    operations = [
        migrations.DeleteModel(name='Exam'),
    ]
