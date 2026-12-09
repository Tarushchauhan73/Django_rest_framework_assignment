from django.test import TestCase
from rest_framework.test import APIClient

from .models import (
    Profile,
    Project,
    ProjectTask,
    ProjectTaskStatus,
    ProjectTaskcomment,
    User,
)


class CommonBulkAPIViewTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.superadmin_profile = Profile.objects.create(name="Superadmin")
        self.admin_profile = Profile.objects.create(name="Admin")
        self.manager_profile = Profile.objects.create(name="Manager")

        self.superadmin = User.objects.create_user(
            username="superadmin",
            email="superadmin@example.com",
            password="test-password",
            profiles=self.superadmin_profile,
        )
        self.admin = User.objects.create_user(
            username="admin",
            email="admin@example.com",
            password="test-password",
            profiles=self.admin_profile,
        )
        self.manager = User.objects.create_user(
            username="manager",
            email="manager@example.com",
            password="test-password",
            profiles=self.manager_profile,
        )
        self.client.force_authenticate(user=self.superadmin)

    def test_bulk_user_update_uses_serializer_and_updates_audit_user(self):
        response = self.client.patch(
            "/api/bulk/",
            {
                "model": "users",
                "ids": [self.admin.pk, self.manager.pk],
                "first_name": "Updated",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["updated_count"], 2)
        self.admin.refresh_from_db()
        self.manager.refresh_from_db()
        self.assertEqual(self.admin.first_name, "Updated")
        self.assertEqual(self.manager.first_name, "Updated")
        self.assertEqual(self.admin.updated_by, self.superadmin)
        self.assertEqual(self.manager.updated_by, self.superadmin)

    def test_invalid_bulk_update_does_not_save_valid_records(self):
        response = self.client.patch(
            "/api/bulk/",
            {
                "model": "users",
                "ids": [self.admin.pk, self.manager.pk],
                "first_name": "Should not persist",
                "email": self.admin.email,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.admin.refresh_from_db()
        self.manager.refresh_from_db()
        self.assertNotEqual(self.admin.first_name, "Should not persist")
        self.assertNotEqual(self.manager.first_name, "Should not persist")

    def test_bulk_delete_requires_existing_delete_permission(self):
        self.client.force_authenticate(user=self.manager)

        denied_response = self.client.delete(
            "/api/bulk/",
            {"model": "projects", "ids": [self.create_project().pk]},
            format="json",
        )
        self.assertEqual(denied_response.status_code, 403)

        project = self.create_project()
        self.client.force_authenticate(user=self.admin)
        response = self.client.delete(
            "/api/bulk/",
            {"model": "projects", "ids": [project.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        project.refresh_from_db()
        self.assertTrue(project.is_deleted)
        self.assertEqual(project.updated_by, self.admin)

    def test_invalid_ids_are_rejected(self):
        response = self.client.patch(
            "/api/bulk/",
            {
                "model": "users",
                "ids": [self.admin.pk, True],
                "first_name": "Updated",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["message"], "Please provide valid positive numeric IDs.")

    def test_bulk_comment_delete_is_limited_to_author_and_hard_deletes(self):
        project = self.create_project()
        task_status = ProjectTaskStatus.objects.create(name="In Progress")
        task = ProjectTask.objects.create(
            title="Task for comment",
            project=project,
            status=task_status,
        )
        comment = ProjectTaskcomment.objects.create(
            project=project,
            project_task=task,
            commented_by=self.manager,
            comment="A comment",
        )

        denied_response = self.client.delete(
            "/api/bulk/",
            {"model": "comments", "ids": [comment.pk]},
            format="json",
        )
        self.assertEqual(denied_response.status_code, 404)

        self.client.force_authenticate(user=self.manager)
        response = self.client.delete(
            "/api/bulk/",
            {"model": "comments", "ids": [comment.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            ProjectTaskcomment.objects.filter(pk=comment.pk).exists()
        )

    def create_project(self):
        return Project.objects.create(
            title=f"Project {Project.objects.count() + 1}",
            manager=self.manager,
        )
