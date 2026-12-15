from django.db import migrations


def create_roles(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    db_alias = schema_editor.connection.alias

    for role in ["Student", "Librarian", "Administrator"]:
        Group.objects.using(db_alias).get_or_create(
            name=role
        )


class Migration(migrations.Migration):

    dependencies = [
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.RunPython(
            create_roles,
            migrations.RunPython.noop,
        ),
    ]