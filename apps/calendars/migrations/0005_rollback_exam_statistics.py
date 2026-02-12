# Generated manually - 롤백: 시험통계 관련 필드 제거

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('calendars', '0004_add_exam_statistics_fields'),
    ]

    operations = [
        migrations.RemoveField(model_name='exam', name='exam_type'),
        migrations.RemoveField(model_name='exam', name='question_count'),
        migrations.RemoveField(model_name='exam', name='time_limit_minutes'),
        migrations.RemoveField(model_name='exam', name='time_taken_minutes'),
        migrations.AlterField(
            model_name='exam',
            name='exam_date',
            field=models.DateField(help_text='시험 날짜'),
        ),
        migrations.AlterField(
            model_name='exam',
            name='subject',
            field=models.CharField(help_text='과목명', max_length=100),
        ),
    ]
