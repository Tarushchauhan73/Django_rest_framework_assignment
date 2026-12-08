
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def convert_task_statuses(apps, schema_editor):
    ProjectTask = apps.get_model("users", "ProjectTask")
    ProjectTaskStatus = apps.get_model("users", "ProjectTaskStatus")

    db = schema_editor.connection.alias

    # First deactivate accidental duplicate status records.
    # Keep their IDs and records; do not delete them.
    legacy_names = {
        6: "Legacy inprogress",
        7: "Legacy 4",
        8: "Legacy 2",
        9: "Legacy 1",
    }

    for status_id, legacy_name in legacy_names.items():
        ProjectTaskStatus.objects.using(db).filter(
            id=status_id
        ).update(
            name=legacy_name,
            is_active=False,
            is_default=False
        )

    # Temporarily rename IDs 2-5 to avoid unique-name conflicts.
    temporary_names = {
        2: "TEMP STATUS 2",
        3: "TEMP STATUS 3",
        4: "TEMP STATUS 4",
        5: "TEMP STATUS 5",
    }

    for status_id, temporary_name in temporary_names.items():
        ProjectTaskStatus.objects.using(db).filter(
            id=status_id
        ).update(name=temporary_name)

    # Assign the required names to the existing IDs.
    final_names = {
        1: "Pending",
        2: "Under Testing",
        3: "In Progress",
        4: "Completed",
        5: "On Hold",
    }

    for status_id, name in final_names.items():
        ProjectTaskStatus.objects.using(db).filter(
            id=status_id
        ).update(
            name=name,
            is_active=True,
            is_default=(status_id == 1)
        )

    # Convert existing task text values into foreign keys.
    status_mapping = {
        "pending": 1,
        "1": 1,
        "under testing": 2,
        "in progress": 3,
        "inprogress": 3,
        "in_progress": 3,
        "completed": 4,
    }

    tasks = ProjectTask.objects.using(db).all()

    for task in tasks.iterator():
        old_status = (task.status or "").strip().lower()

        if old_status not in status_mapping:
            raise ValueError(
                f"Unknown task status: {task.status}"
            )

        task.status_new_id = status_mapping[old_status]

        task.save(
            using=db,
            update_fields=["status_new"]
        )


class Migration(migrations.Migration):

    dependencies = [
        ("users", "0040_projectsubtask"),
    ]

    operations = [

        migrations.AddField(
            model_name="projecttask",
            name="status_new",
            field=models.ForeignKey(
                to="users.projecttaskstatus",
                on_delete=django.db.models.deletion.PROTECT,
                null=True,
                blank=True,
                related_name="+",
            ),
        ),

        migrations.RunPython(
            convert_task_statuses,
            migrations.RunPython.noop,
        ),

        migrations.RemoveField(
            model_name="projecttask",
            name="status",
        ),

        migrations.RenameField(
            model_name="projecttask",
            old_name="status_new",
            new_name="status",
        ),

        migrations.AlterField(
            model_name="projecttask",
            name="status",
            field=models.ForeignKey(
                to="users.projecttaskstatus",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="project_tasks",
            ),
        ),

        migrations.AlterField(
            model_name="projecttask",
            name="updated_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="updated_project_tasks",
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]
