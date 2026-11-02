# SPDX-License-Identifier: AGPL-3.0-or-later
# Hand-authored: SAS grown-defect and non-medium-error counters on reports and readings.
from django.db import migrations, models


def _fields(model_name):
    return [
        migrations.AddField(
            model_name=model_name,
            name="grown_defects",
            field=models.BigIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name=model_name,
            name="non_medium_errors",
            field=models.BigIntegerField(blank=True, null=True),
        ),
    ]


class Migration(migrations.Migration):
    dependencies = [("netbox_smart", "0002_smartreading")]
    operations = _fields("smartreport") + _fields("smartreading")
