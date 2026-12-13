from django.db import migrations


def restore_emails(apps, schema_editor):

    Communication = apps.get_model(
        "users",
        "UsersCommunication"
    )

    User = apps.get_model(
        "users",
        "User"
    )

    users = dict(
        User.objects.values_list("id", "email")
    )

    primary_users = set()

    records = Communication.objects.order_by(
        "user_id",
        "id"
    )

    for record in records:

        user_email = users.get(record.user_id)

        if not user_email:
            continue

        if record.is_primary:

            if record.user_id in primary_users:
                record.is_primary = False
            else:
                primary_users.add(record.user_id)

        record.email = user_email

        record.save(
            update_fields=["email", "is_primary"]
        )


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0049_alter_userscommunication_email"),
    ]

    operations = [
        migrations.RunPython(
            restore_emails,
            migrations.RunPython.noop
        ),
    ]