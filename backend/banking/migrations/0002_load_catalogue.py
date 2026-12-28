from django.db import migrations

from banking.services import load_catalogue


class Migration(migrations.Migration):
    dependencies = [("banking", "0001_initial")]
    operations = [migrations.RunPython(lambda apps, _: load_catalogue(apps.get_model("banking", "AccountOption")), migrations.RunPython.noop)]
