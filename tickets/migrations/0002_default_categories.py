from django.db import migrations

DEFAULT_CATEGORIES = ["техническая проблема", "аккаунт", "другое"]

def create_categories(apps, schema_editor):
    Category = apps.get_model("tickets", "Category")
    for name in DEFAULT_CATEGORIES:
        Category.objects.get_or_create(name=name)

class Migration(migrations.Migration):

    dependencies = [
        ("tickets", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_categories, migrations.RunPython.noop),
    ]
