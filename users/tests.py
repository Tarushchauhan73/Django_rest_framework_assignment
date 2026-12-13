import tempfile

from django.test import TestCase
from django.test import TransactionTestCase
from django.test import override_settings
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from .models import (
    Profile,
    Project,
    ProjectAttachement,
    ProjectMapping,
    ProjectSubTask,
    ProjectStatus,
    ProjectTask,
    ProjectTaskStatus,
    ProjectTaskcomment,
    User,
    UserAddress,
    UsersCommunication,
)
from .serializers import UserSerializer


class UserContactSerializerTests(TestCase):
    def setUp(self):
        self.profile = Profile.objects.create(name="Contact Test")

    def test_create_user_with_multiple_contacts_and_addresses(self):
        serializer = UserSerializer(data={
            "username": "contact-user",
            "email": "primary@example.com",
            "password": "test-password",
            "profile_id": self.profile.pk,
            "communications": [
                {
                    "kind": "email",
                    "value": "primary@example.com",
                    "is_primary": True,
                },
                {
                    "kind": "email",
                    "value": "secondary@example.com",
                    "is_primary": False,
                },
                {
                    "kind": "phone",
                    "value": "+15550000001",
                    "is_primary": True,
                },
                {
                    "kind": "phone",
                    "value": "+15550000002",
                    "is_primary": False,
                },
            ],
            "addresses": [
                {
                    "address": "Primary address",
                    "city": "Springfield",
                    "state": "IL",
                    "zip_code": "62701",
                    "is_primary": True,
                },
                {
                    "address": "Secondary address",
                    "city": "Madison",
                    "state": "WI",
                    "zip_code": "53703",
                    "is_primary": False,
                },
            ],
        })

        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()

        self.assertEqual(user.email, "primary@example.com")
        self.assertEqual(user.communications.count(), 4)
        self.assertEqual(user.addresses.count(), 2)
        self.assertEqual(
            user.communications.get(
                kind=UsersCommunication.Kind.EMAIL,
                is_primary=True,
            ).value,
            user.email,
        )
        self.assertEqual(
            user.addresses.get(is_primary=True).address,
            "Primary address",
        )
        self.assertEqual(
            user.addresses.get(is_primary=False).address,
            "Secondary address",
        )
        primary_address = user.addresses.get(is_primary=True)
        self.assertEqual(primary_address.city, "Springfield")
        self.assertEqual(primary_address.state, "IL")
        self.assertEqual(primary_address.zip_code, "62701")
        serialized_addresses = UserSerializer(user).data["addresses"]
        serialized_primary_address = next(
            item
            for item in serialized_addresses
            if item["address"] == "Primary address"
        )
        self.assertEqual(serialized_primary_address["city"], "Springfield")
        self.assertEqual(serialized_primary_address["state"], "IL")
        self.assertEqual(serialized_primary_address["zip_code"], "62701")

    def test_address_update_preserves_omitted_location_fields(self):
        user = User.objects.create_user(
            username="address-update-user",
            email="address-update@example.com",
            password="test-password",
            profiles=self.profile,
        )
        address = UserAddress.objects.create(
            user=user,
            address="Old address",
            city="Old city",
            state="Old state",
            zip_code="12345",
            is_primary=True,
        )
        serializer = UserSerializer(
            user,
            data={
                "addresses": [
                    {
                        "id": address.pk,
                        "address": "Updated address",
                        "state": "Updated state",
                    }
                ]
            },
            partial=True,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        address.refresh_from_db()

        self.assertEqual(address.address, "Updated address")
        self.assertEqual(address.city, "Old city")
        self.assertEqual(address.state, "Updated state")
        self.assertEqual(address.zip_code, "12345")

    def test_secondary_email_can_be_promoted_and_used_for_login(self):
        user = User.objects.create_user(
            username="contact-user",
            email="primary@example.com",
            password="test-password",
            profiles=self.profile,
        )
        secondary_email = UsersCommunication.objects.create(
            user=user,
            kind=UsersCommunication.Kind.EMAIL,
            value="secondary@example.com",
        )

        serializer = UserSerializer(
            user,
            data={
                "email": "secondary@example.com",
                "communications": [
                    {
                        "id": secondary_email.pk,
                        "kind": UsersCommunication.Kind.EMAIL,
                        "value": "secondary@example.com",
                        "is_primary": True,
                    }
                ]
            },
            partial=True,
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()
        self.assertEqual(user.email, "secondary@example.com")
        self.assertFalse(
            user.communications.get(
                value="primary@example.com"
            ).is_primary
        )

        client = APIClient()
        primary_login = client.post(
            "/api/login/",
            {
                "email": "secondary@example.com",
                "password": "test-password",
            },
            format="json",
        )
        secondary_login = client.post(
            "/api/login/",
            {
                "email": "primary@example.com",
                "password": "test-password",
            },
            format="json",
        )

        self.assertEqual(primary_login.status_code, 200)
        self.assertEqual(secondary_login.status_code, 401)

    def test_secondary_contact_cannot_duplicate_primary_email(self):
        serializer = UserSerializer(data={
            "username": "contact-user",
            "email": "primary@example.com",
            "password": "test-password",
            "profile_id": self.profile.pk,
            "communications": [
                {
                    "kind": "email",
                    "value": "primary@example.com",
                    "is_primary": False,
                }
            ],
        })

        self.assertFalse(serializer.is_valid())
        self.assertIn("communications", serializer.errors)


class UserContactDataMigrationTests(TransactionTestCase):
    migrate_from = ("users", "0045_projectsubtask_is_deleted")
    migrate_to = ("users", "0046_user_contact_models")

    def test_legacy_contacts_are_copied_before_fields_are_removed(self):
        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_from])
        old_apps = executor.loader.project_state(
            [self.migrate_from]
        ).apps
        OldUser = old_apps.get_model("users", "User")
        legacy_user = OldUser.objects.create(
            username="legacy-contact-user",
            email="legacy@example.com",
            phone="+15550000001",
            permanent_address="Legacy permanent address",
            current_address="Legacy current address",
        )
        current_only_user = OldUser.objects.create(
            username="legacy-current-only",
            email="current-only@example.com",
            phone="",
            permanent_address="",
            current_address="Only address",
        )

        executor = MigrationExecutor(connection)
        executor.migrate([self.migrate_to])
        new_apps = executor.loader.project_state([self.migrate_to]).apps
        NewUser = new_apps.get_model("users", "User")
        UserAddressModel = new_apps.get_model("users", "UserAddress")
        UsersCommunicationModel = new_apps.get_model(
            "users",
            "UsersCommunication",
        )

        self.assertTrue(
            UsersCommunicationModel.objects.filter(
                user_id=legacy_user.pk,
                kind="email",
                value="legacy@example.com",
                is_primary=True,
            ).exists()
        )
        self.assertTrue(
            UsersCommunicationModel.objects.filter(
                user_id=legacy_user.pk,
                kind="phone",
                value="+15550000001",
                is_primary=True,
            ).exists()
        )
        self.assertEqual(
            set(
                UserAddressModel.objects.filter(
                    user_id=legacy_user.pk
                ).values_list("address", "is_primary")
            ),
            {
                ("Legacy permanent address", True),
                ("Legacy current address", False),
            },
        )
        self.assertTrue(
            UserAddressModel.objects.filter(
                user_id=current_only_user.pk,
                address="Only address",
                is_primary=True,
            ).exists()
        )
        self.assertFalse(
            {
                field.name
                for field in NewUser._meta.get_fields()
            }
            & {"phone", "permanent_address", "current_address"}
        )

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
        super().tearDown()


class CommonBulkAPIViewTests(TestCase):
    def setUp(self):
        self.media_directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.media_directory.cleanup)
        media_settings = override_settings(
            MEDIA_ROOT=self.media_directory.name
        )
        media_settings.enable()
        self.addCleanup(media_settings.disable)

        self.client = APIClient()
        self.superadmin_profile, _ = Profile.objects.get_or_create(
            name="Superadmin"
        )
        self.admin_profile, _ = Profile.objects.get_or_create(name="Admin")
        self.manager_profile, _ = Profile.objects.get_or_create(name="Manager")
        self.teamleader_profile, _ = Profile.objects.get_or_create(
            name="Teamleader"
        )
        self.developer_profile, _ = Profile.objects.get_or_create(
            name="Developer"
        )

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
        self.teamleader = User.objects.create_user(
            username="teamleader",
            email="teamleader@example.com",
            password="test-password",
            profiles=self.teamleader_profile,
        )
        self.other_teamleader = User.objects.create_user(
            username="other-teamleader",
            email="other-teamleader@example.com",
            password="test-password",
            profiles=self.teamleader_profile,
        )
        self.developer = User.objects.create_user(
            username="developer",
            email="developer@example.com",
            password="test-password",
            profiles=self.developer_profile,
        )
        self.client.force_authenticate(user=self.superadmin)

    def test_bulk_update_and_delete_are_post_only(self):
        project = self.create_project()

        patch_response = self.client.patch(
            "/api/bulk/",
            {
                "model": "projects",
                "ids": [project.pk],
                "updates": {"title": "Changed"},
            },
            format="json",
        )
        delete_response = self.client.delete(
            "/api/bulk/",
            {"model": "projects", "ids": [project.pk]},
            format="json",
        )
        update_response = self.client.post(
            "/api/bulk/",
            {
                "model": "projects",
                "ids": [project.pk],
                "updates": {"title": "Changed"},
            },
            format="json",
        )

        self.assertEqual(patch_response.status_code, 405)
        self.assertEqual(delete_response.status_code, 405)
        self.assertEqual(update_response.status_code, 200)

    def test_bulk_user_update_uses_serializer_and_updates_audit_user(self):
        response = self.client.post(
            "/api/bulk/",
            {
                "model": "users",
                "ids": [self.admin.pk, self.manager.pk],
                "updates": {"first_name": "Updated"},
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
        response = self.client.post(
            "/api/bulk/",
            {
                "model": "users",
                "ids": [self.admin.pk, self.manager.pk],
                "updates": {"email": self.admin.email},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.admin.refresh_from_db()
        self.manager.refresh_from_db()
        self.assertEqual(self.admin.email, "admin@example.com")
        self.assertEqual(self.manager.email, "manager@example.com")

    def test_bulk_delete_requires_existing_delete_permission(self):
        self.client.force_authenticate(user=self.manager)

        denied_response = self.client.post(
            "/api/bulk/",
            {"model": "projects", "ids": [self.create_project().pk]},
            format="json",
        )
        self.assertEqual(denied_response.status_code, 403)

        project = self.create_project()
        project.created_by = self.admin
        project.save(update_fields=["created_by"])
        self.client.force_authenticate(user=self.admin)
        response = self.client.post(
            "/api/bulk/",
            {"model": "projects", "ids": [project.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        project.refresh_from_db()
        self.assertTrue(project.is_deleted)
        self.assertEqual(project.updated_by, self.admin)

    def test_admin_cannot_bulk_delete_superadmin_created_project(self):
        admin_project = self.create_project()
        admin_project.created_by = self.admin
        admin_project.save(update_fields=["created_by"])
        superadmin_project = Project.objects.create(
            title="Superadmin bulk-delete protected project",
            manager=self.manager,
            created_by=self.superadmin,
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/api/bulk/",
            {
                "model": "projects",
                "ids": [admin_project.pk, superadmin_project.pk],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertIn("superadmin", response.data["error"].lower())
        admin_project.refresh_from_db()
        superadmin_project.refresh_from_db()
        self.assertFalse(admin_project.is_deleted)
        self.assertFalse(superadmin_project.is_deleted)

        self.client.force_authenticate(user=self.superadmin)
        superadmin_response = self.client.post(
            "/api/bulk/",
            {"model": "projects", "ids": [superadmin_project.pk]},
            format="json",
        )

        self.assertEqual(superadmin_response.status_code, 200)
        superadmin_project.refresh_from_db()
        self.assertTrue(superadmin_project.is_deleted)

    def test_admin_cannot_bulk_delete_project_without_creator_metadata(self):
        project = self.create_project()
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/api/bulk/",
            {"model": "projects", "ids": [project.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        project.refresh_from_db()
        self.assertFalse(project.is_deleted)

    def test_admin_cannot_bulk_delete_superadmin_created_user(self):
        admin_created_user = User.objects.create_user(
            username="admin-created-user",
            email="admin-created-user@example.com",
            password="test-password",
            profiles=self.manager_profile,
            created_by=self.admin,
        )
        superadmin_created_user = User.objects.create_user(
            username="superadmin-created-user",
            email="superadmin-created-user@example.com",
            password="test-password",
            profiles=self.manager_profile,
            created_by=self.superadmin,
        )
        self.client.force_authenticate(user=self.admin)

        mixed_batch_response = self.client.post(
            "/api/bulk/",
            {
                "model": "users",
                "ids": [
                    admin_created_user.pk,
                    superadmin_created_user.pk,
                ],
            },
            format="json",
        )

        self.assertEqual(mixed_batch_response.status_code, 403)
        self.assertIn(
            "superadmin",
            mixed_batch_response.data["error"].lower(),
        )
        admin_created_user.refresh_from_db()
        superadmin_created_user.refresh_from_db()
        self.assertEqual(admin_created_user.status, "Active")
        self.assertEqual(superadmin_created_user.status, "Active")

        admin_delete_response = self.client.post(
            "/api/bulk/",
            {"model": "users", "ids": [admin_created_user.pk]},
            format="json",
        )
        self.assertEqual(admin_delete_response.status_code, 200)
        admin_created_user.refresh_from_db()
        self.assertEqual(admin_created_user.status, "Inactive")

        self.client.force_authenticate(user=self.superadmin)
        superadmin_delete_response = self.client.post(
            "/api/bulk/",
            {"model": "users", "ids": [superadmin_created_user.pk]},
            format="json",
        )
        self.assertEqual(superadmin_delete_response.status_code, 200)
        superadmin_created_user.refresh_from_db()
        self.assertEqual(superadmin_created_user.status, "Inactive")

    def test_admin_cannot_bulk_delete_user_without_creator_metadata(self):
        user = User.objects.create_user(
            username="unattributed-user",
            email="unattributed-user@example.com",
            password="test-password",
            profiles=self.manager_profile,
        )
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/api/bulk/",
            {"model": "users", "ids": [user.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        user.refresh_from_db()
        self.assertEqual(user.status, "Active")

    def test_admin_cannot_bulk_delete_superadmin_created_task(self):
        admin_task = self.create_task()
        admin_task.created_by = self.admin
        admin_task.save(update_fields=["created_by"])
        superadmin_task = self.create_task()
        superadmin_task.created_by = self.superadmin
        superadmin_task.save(update_fields=["created_by"])
        self.client.force_authenticate(user=self.admin)

        mixed_batch_response = self.client.post(
            "/api/bulk/",
            {
                "model": "tasks",
                "ids": [admin_task.pk, superadmin_task.pk],
            },
            format="json",
        )

        self.assertEqual(mixed_batch_response.status_code, 403)
        admin_task.refresh_from_db()
        superadmin_task.refresh_from_db()
        self.assertFalse(admin_task.is_deleted)
        self.assertFalse(superadmin_task.is_deleted)

        admin_delete_response = self.client.post(
            "/api/bulk/",
            {"model": "tasks", "ids": [admin_task.pk]},
            format="json",
        )
        self.assertEqual(admin_delete_response.status_code, 200)
        admin_task.refresh_from_db()
        self.assertTrue(admin_task.is_deleted)

        self.client.force_authenticate(user=self.superadmin)
        superadmin_delete_response = self.client.post(
            "/api/bulk/",
            {"model": "tasks", "ids": [superadmin_task.pk]},
            format="json",
        )
        self.assertEqual(superadmin_delete_response.status_code, 200)
        superadmin_task.refresh_from_db()
        self.assertTrue(superadmin_task.is_deleted)

        unattributed_task = self.create_task()
        self.client.force_authenticate(user=self.admin)
        unattributed_response = self.client.post(
            "/api/bulk/",
            {"model": "tasks", "ids": [unattributed_task.pk]},
            format="json",
        )
        self.assertEqual(unattributed_response.status_code, 403)
        unattributed_task.refresh_from_db()
        self.assertFalse(unattributed_task.is_deleted)

    def test_admin_cannot_bulk_delete_superadmin_created_subtask(self):
        admin_subtask = self.create_subtask()
        admin_subtask.created_by = self.admin
        admin_subtask.save(update_fields=["created_by"])
        superadmin_subtask = self.create_subtask()
        superadmin_subtask.created_by = self.superadmin
        superadmin_subtask.save(update_fields=["created_by"])
        self.client.force_authenticate(user=self.admin)

        mixed_batch_response = self.client.post(
            "/api/bulk/",
            {
                "model": "subtasks",
                "ids": [admin_subtask.pk, superadmin_subtask.pk],
            },
            format="json",
        )

        self.assertEqual(mixed_batch_response.status_code, 403)
        admin_subtask.refresh_from_db()
        superadmin_subtask.refresh_from_db()
        self.assertFalse(admin_subtask.is_deleted)
        self.assertFalse(superadmin_subtask.is_deleted)

        admin_delete_response = self.client.post(
            "/api/bulk/",
            {"model": "subtasks", "ids": [admin_subtask.pk]},
            format="json",
        )
        self.assertEqual(admin_delete_response.status_code, 200)
        admin_subtask.refresh_from_db()
        self.assertTrue(admin_subtask.is_deleted)

        self.client.force_authenticate(user=self.superadmin)
        superadmin_delete_response = self.client.post(
            "/api/bulk/",
            {"model": "subtasks", "ids": [superadmin_subtask.pk]},
            format="json",
        )
        self.assertEqual(superadmin_delete_response.status_code, 200)
        superadmin_subtask.refresh_from_db()
        self.assertTrue(superadmin_subtask.is_deleted)

        unattributed_subtask = self.create_subtask()
        self.client.force_authenticate(user=self.admin)
        unattributed_response = self.client.post(
            "/api/bulk/",
            {"model": "subtasks", "ids": [unattributed_subtask.pk]},
            format="json",
        )
        self.assertEqual(unattributed_response.status_code, 403)
        unattributed_subtask.refresh_from_db()
        self.assertFalse(unattributed_subtask.is_deleted)

    def test_invalid_ids_are_rejected(self):
        response = self.client.post(
            "/api/bulk/",
            {
                "model": "users",
                "ids": [self.admin.pk, True],
                "updates": {"first_name": "Updated"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data["message"],
            "Please provide valid positive numeric IDs.",
        )

    def test_bulk_update_accepts_only_one_shared_field(self):
        response = self.client.post(
            "/api/bulk/",
            {
                "model": "users",
                "ids": [self.admin.pk, self.manager.pk],
                "updates": {
                    "first_name": "Updated",
                    "last_name": "User",
                },
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data["message"],
            "Provide exactly one field in the 'updates' object.",
        )

    def test_bulk_project_update_rejects_shared_unique_title(self):
        projects = [self.create_project(), self.create_project()]
        original_titles = [project.title for project in projects]

        response = self.client.post(
            "/api/bulk/",
            {
                "model": "projects",
                "ids": [project.pk for project in projects],
                "updates": {"title": "Shared project title"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data["message"],
            "Field 'title' must be unique; its shared value cannot be applied "
            "to multiple records.",
        )
        self.assertEqual(
            list(
                Project.objects.filter(
                    pk__in=[project.pk for project in projects]
                )
                .order_by("pk")
                .values_list("title", flat=True)
            ),
            original_titles,
        )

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

        denied_response = self.client.post(
            "/api/bulk/",
            {"model": "comments", "ids": [comment.pk]},
            format="json",
        )
        self.assertEqual(denied_response.status_code, 404)

        self.client.force_authenticate(user=self.manager)
        response = self.client.post(
            "/api/bulk/",
            {"model": "comments", "ids": [comment.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            ProjectTaskcomment.objects.filter(pk=comment.pk).exists()
        )

    def test_manager_can_remove_members_from_project_mapping(self):
        project = self.create_project()
        mapping = ProjectMapping.objects.create(project=project)
        mapping.assign_to.add(self.teamleader)
        mapping.developers.add(self.developer)
        self.client.force_authenticate(user=self.manager)

        response = self.client.patch(
            f"/api/project-mappings/{mapping.pk}/",
            {
                "remove": {
                    "team_leaders": [self.teamleader.pk],
                    "developers": [self.developer.pk],
                }
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(mapping.assign_to.filter(pk=self.teamleader.pk).exists())
        self.assertFalse(mapping.developers.filter(pk=self.developer.pk).exists())

    def test_teamleader_can_remove_project_developer_but_developer_is_denied(self):
        project = self.create_project()
        mapping = ProjectMapping.objects.create(project=project)
        mapping.assign_to.add(self.teamleader)
        mapping.developers.add(self.developer)

        self.client.force_authenticate(user=self.developer)
        denied_response = self.client.patch(
            f"/api/project-mappings/{mapping.pk}/",
            {"remove": {"developers": [self.developer.pk]}},
            format="json",
        )
        self.assertEqual(denied_response.status_code, 403)

        self.client.force_authenticate(user=self.teamleader)
        response = self.client.patch(
            f"/api/project-mappings/{mapping.pk}/",
            {"remove": {"developers": [self.developer.pk]}},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(mapping.developers.filter(pk=self.developer.pk).exists())

    def test_teamleader_can_remove_teamleader_from_assigned_project(self):
        project = self.create_project()
        mapping = ProjectMapping.objects.create(project=project)
        mapping.assign_to.add(self.teamleader, self.other_teamleader)
        self.client.force_authenticate(user=self.teamleader)

        response = self.client.patch(
            f"/api/project-mappings/{mapping.pk}/",
            {"remove": {"team_leaders": [self.other_teamleader.pk]}},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            mapping.assign_to.filter(pk=self.other_teamleader.pk).exists()
        )

    def test_admin_can_create_update_and_delete_project_mapping(self):
        project = self.create_project()
        self.client.force_authenticate(user=self.admin)

        create_response = self.client.post(
            "/api/project-mappings/",
            {
                "project": project.pk,
                "assign_to": [self.teamleader.pk],
                "developers": [self.developer.pk],
            },
            format="json",
        )

        self.assertEqual(create_response.status_code, 201)
        mapping = ProjectMapping.objects.get(project=project)
        self.assertTrue(mapping.assign_to.filter(pk=self.teamleader.pk).exists())
        self.assertTrue(mapping.developers.filter(pk=self.developer.pk).exists())

        self.client.force_authenticate(user=self.superadmin)
        update_response = self.client.patch(
            f"/api/project-mappings/{mapping.pk}/",
            {"assign_to": [self.other_teamleader.pk]},
            format="json",
        )

        self.assertEqual(update_response.status_code, 200)
        self.assertFalse(mapping.assign_to.filter(pk=self.teamleader.pk).exists())
        self.assertTrue(
            mapping.assign_to.filter(pk=self.other_teamleader.pk).exists()
        )

        self.client.force_authenticate(user=self.admin)
        delete_response = self.client.delete(
            f"/api/project-mappings/{mapping.pk}/"
        )
        self.assertEqual(delete_response.status_code, 200)
        self.assertFalse(ProjectMapping.objects.filter(pk=mapping.pk).exists())

    def test_project_put_allows_attachment_upload_only_to_allowed_roles(self):
        project = self.create_project()

        for user in [self.superadmin, self.admin, self.manager]:
            self.client.force_authenticate(user=user)
            response = self.client.put(
                f"/api/projects/{project.pk}/",
                {
                    "attachments": [
                        SimpleUploadedFile(
                            f"{user.username}.txt",
                            b"attachment content",
                            content_type="text/plain",
                        )
                    ]
                },
                format="multipart",
            )
            self.assertEqual(response.status_code, 200)
            self.assertTrue(
                ProjectAttachement.objects.filter(
                    project=project,
                    uploaded_by=user,
                ).exists()
            )

        self.client.force_authenticate(user=self.developer)
        denied_response = self.client.put(
            f"/api/projects/{project.pk}/",
            {
                "attachments": [
                    SimpleUploadedFile(
                        "unauthorized.txt",
                        b"not allowed",
                        content_type="text/plain",
                    )
                ]
            },
            format="multipart",
        )
        self.assertEqual(denied_response.status_code, 403)

    def test_manager_can_update_only_status_and_description(self):
        project = self.create_project()
        project.created_by = self.superadmin
        project.save(update_fields=["created_by"])
        self.client.force_authenticate(user=self.manager)

        put_response = self.client.put(
            f"/api/projects/{project.pk}/",
            {
                "status": "In Progress",
                "description": "Updated by the manager",
            },
            format="json",
        )
        self.assertEqual(put_response.status_code, 200)

        patch_response = self.client.patch(
            f"/api/projects/{project.pk}/",
            {"description": "Updated with PATCH"},
            format="json",
        )
        self.assertEqual(patch_response.status_code, 200)

        forbidden_put_response = self.client.put(
            f"/api/projects/{project.pk}/",
            {"title": "Manager changed project title"},
            format="json",
        )
        forbidden_patch_response = self.client.patch(
            f"/api/projects/{project.pk}/",
            {"title": "Manager changed project title"},
            format="json",
        )
        self.assertEqual(forbidden_put_response.status_code, 403)
        self.assertEqual(forbidden_patch_response.status_code, 403)

        project.refresh_from_db()
        self.assertEqual(project.status, "In Progress")
        self.assertEqual(project.description, "Updated with PATCH")

        other_project = Project.objects.create(
            title="Another manager project",
            manager=self.admin,
        )
        upload_response = self.client.put(
            f"/api/projects/{other_project.pk}/",
            {
                "attachments": [
                    SimpleUploadedFile(
                        "not-managed.txt",
                        b"not allowed",
                        content_type="text/plain",
                    )
                ]
            },
            format="multipart",
        )
        self.assertEqual(upload_response.status_code, 403)

    def test_manager_can_update_project_status_by_id_or_name(self):
        project = self.create_project()
        status_by_id = ProjectStatus.objects.create(name="Queued")
        status_by_name = ProjectStatus.objects.create(name="Reviewed")
        self.client.force_authenticate(user=self.manager)

        id_response = self.client.patch(
            f"/api/projects/{project.pk}/",
            {"status": status_by_id.pk},
            format="json",
        )
        self.assertEqual(id_response.status_code, 200)
        project.refresh_from_db()
        self.assertEqual(project.status, status_by_id.name)

        name_response = self.client.patch(
            f"/api/projects/{project.pk}/",
            {"status": status_by_name.name},
            format="json",
        )
        self.assertEqual(name_response.status_code, 200)
        project.refresh_from_db()
        self.assertEqual(project.status, status_by_name.name)

    def test_admin_cannot_update_or_delete_superadmin_project_or_attachments(self):
        project = Project.objects.create(
            title="Superadmin-owned project",
            manager=self.manager,
            created_by=self.superadmin,
        )
        attachment = self.create_attachment(project, self.superadmin)
        self.client.force_authenticate(user=self.admin)

        update_response = self.client.put(
            f"/api/projects/{project.pk}/",
            {"title": "Admin changed title"},
            format="json",
        )
        project_attachment_delete_response = self.client.delete(
            f"/api/projects/{project.pk}/",
            {"attachment_ids": [attachment.pk]},
            format="json",
        )
        attachment_delete_response = self.client.delete(
            f"/api/projects/{project.pk}/attachements/{attachment.pk}/"
        )
        project_delete_response = self.client.delete(
            f"/api/projects/{project.pk}/"
        )

        self.assertEqual(update_response.status_code, 403)
        self.assertEqual(project_attachment_delete_response.status_code, 403)
        self.assertEqual(attachment_delete_response.status_code, 403)
        self.assertEqual(project_delete_response.status_code, 403)
        self.assertTrue(Project.objects.filter(pk=project.pk).exists())
        self.assertTrue(
            ProjectAttachement.objects.filter(pk=attachment.pk).exists()
        )

    def test_manager_can_delete_only_own_project_attachments(self):
        project = self.create_project()
        own_attachment = self.create_attachment(project, self.manager)
        admin_attachment = self.create_attachment(project, self.admin)
        self.client.force_authenticate(user=self.manager)

        own_delete_response = self.client.delete(
            f"/api/projects/{project.pk}/attachements/{own_attachment.pk}/"
        )
        other_delete_response = self.client.delete(
            f"/api/projects/{project.pk}/attachements/{admin_attachment.pk}/"
        )

        self.assertEqual(own_delete_response.status_code, 200)
        self.assertEqual(other_delete_response.status_code, 403)
        self.assertFalse(
            ProjectAttachement.objects.filter(pk=own_attachment.pk).exists()
        )
        self.assertTrue(
            ProjectAttachement.objects.filter(pk=admin_attachment.pk).exists()
        )

        another_own_attachment = self.create_attachment(
            project, self.manager
        )
        delete_all_response = self.client.delete(
            f"/api/projects/{project.pk}/",
            {"delete_all_attachments": True},
            format="json",
        )
        self.assertEqual(delete_all_response.status_code, 200)
        self.assertFalse(
            ProjectAttachement.objects.filter(
                pk=another_own_attachment.pk
            ).exists()
        )
        self.assertTrue(
            ProjectAttachement.objects.filter(pk=admin_attachment.pk).exists()
        )

    def test_only_admin_roles_can_create_profiles_and_new_profiles_are_default(self):
        response = self.client.post(
            "/api/profiles/",
            {"role": "Research"},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        profile = Profile.objects.get(name="Research")
        self.assertTrue(profile.is_default)
        self.assertEqual(profile.created_by, self.superadmin)

        self.client.force_authenticate(user=self.developer)
        denied_response = self.client.post(
            "/api/profiles/",
            {"role": "Analyst"},
            format="json",
        )
        self.assertEqual(denied_response.status_code, 403)
        self.assertFalse(Profile.objects.filter(name="Analyst").exists())

    def test_profile_endpoints_require_authentication(self):
        profile = Profile.objects.create(name="Private Role")
        self.client.force_authenticate(user=None)

        responses = [
            self.client.get("/api/profiles/"),
            self.client.post(
                "/api/profiles/",
                {"role": "Unauthenticated Role"},
                format="json",
            ),
            self.client.get(f"/api/profiles/{profile.pk}/"),
            self.client.patch(
                f"/api/profiles/{profile.pk}/",
                {"role": "Changed Role"},
                format="json",
            ),
            self.client.delete(f"/api/profiles/{profile.pk}/"),
        ]

        self.assertTrue(all(response.status_code == 401 for response in responses))
        profile.refresh_from_db()
        self.assertEqual(profile.name, "Private Role")

    def test_only_admin_roles_can_view_profiles(self):
        profile = Profile.objects.create(name="Restricted Role")

        for user in [self.superadmin, self.admin]:
            self.client.force_authenticate(user=user)
            self.assertEqual(self.client.get("/api/profiles/").status_code, 200)
            self.assertEqual(
                self.client.get(f"/api/profiles/{profile.pk}/").status_code,
                200,
            )

        for user in [self.manager, self.teamleader, self.developer]:
            self.client.force_authenticate(user=user)
            list_response = self.client.get("/api/profiles/")
            detail_response = self.client.get(
                f"/api/profiles/{profile.pk}/"
            )

            self.assertEqual(list_response.status_code, 403)
            self.assertEqual(detail_response.status_code, 403)
            self.assertEqual(
                list_response.data["error"],
                "You do not have permission to view profiles.",
            )
            self.assertEqual(
                detail_response.data["error"],
                "You do not have permission to view profiles.",
            )

    def test_admin_cannot_update_or_delete_superadmin_created_profile(self):
        create_response = self.client.post(
            "/api/profiles/",
            {"role": "Security"},
            format="json",
        )
        self.assertEqual(create_response.status_code, 201)
        profile = Profile.objects.get(name="Security")

        self.client.force_authenticate(user=self.admin)
        update_response = self.client.patch(
            f"/api/profiles/{profile.pk}/",
            {"role": "Security Team"},
            format="json",
        )
        delete_response = self.client.delete(
            f"/api/profiles/{profile.pk}/"
        )

        self.assertEqual(update_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 403)
        self.assertTrue(Profile.objects.filter(pk=profile.pk).exists())
        self.assertEqual(profile.name, "Security")

        self.client.force_authenticate(user=self.developer)
        unauthorized_update = self.client.patch(
            f"/api/profiles/{profile.pk}/",
            {"role": "Security Team"},
            format="json",
        )
        unauthorized_delete = self.client.delete(
            f"/api/profiles/{profile.pk}/"
        )
        self.assertEqual(unauthorized_update.status_code, 403)
        self.assertEqual(unauthorized_delete.status_code, 403)

        self.client.force_authenticate(user=self.superadmin)
        superadmin_update = self.client.patch(
            f"/api/profiles/{profile.pk}/",
            {"role": "Security Team"},
            format="json",
        )
        self.assertEqual(superadmin_update.status_code, 200)
        superadmin_delete = self.client.delete(
            f"/api/profiles/{profile.pk}/"
        )
        self.assertEqual(superadmin_delete.status_code, 200)
        self.assertFalse(Profile.objects.filter(pk=profile.pk).exists())

    def test_admin_can_update_and_hard_delete_own_profile(self):
        self.client.force_authenticate(user=self.admin)
        create_response = self.client.post(
            "/api/profiles/",
            {"role": "Quality Assurance"},
            format="json",
        )

        self.assertEqual(create_response.status_code, 201)
        profile = Profile.objects.get(name="Quality Assurance")
        self.assertTrue(profile.is_default)
        self.assertEqual(profile.created_by, self.admin)

        update_response = self.client.patch(
            f"/api/profiles/{profile.pk}/",
            {"role": "Quality Team"},
            format="json",
        )
        self.assertEqual(update_response.status_code, 200)
        profile.refresh_from_db()
        self.assertEqual(profile.name, "Quality Team")
        self.assertTrue(profile.is_default)

        delete_response = self.client.delete(
            f"/api/profiles/{profile.pk}/"
        )
        self.assertEqual(delete_response.status_code, 200)
        self.assertFalse(Profile.objects.filter(pk=profile.pk).exists())

    def test_admin_cannot_modify_profile_without_creator_history(self):
        profile = Profile.objects.create(
            name="Legacy Role",
            is_default=False,
        )
        self.client.force_authenticate(user=self.admin)

        update_response = self.client.patch(
            f"/api/profiles/{profile.pk}/",
            {"role": "Legacy Role Updated"},
            format="json",
        )
        delete_response = self.client.delete(
            f"/api/profiles/{profile.pk}/"
        )

        self.assertEqual(update_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 403)
        self.assertTrue(Profile.objects.filter(pk=profile.pk).exists())

    def test_manager_can_unassign_developer_from_task(self):
        task = self.create_task(assigned_to=self.developer)
        self.client.force_authenticate(user=self.manager)

        response = self.client.patch(
            f"/api/project-tasks/{task.pk}/",
            {"remove": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertIsNone(task.assigned_to)
        self.assertEqual(task.updated_by, self.manager)

    def test_developer_cannot_remove_developer_from_task(self):
        task = self.create_task(assigned_to=self.developer)
        self.client.force_authenticate(user=self.developer)

        response = self.client.patch(
            f"/api/project-tasks/{task.pk}/",
            {"remove": True},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        task.refresh_from_db()
        self.assertEqual(task.assigned_to, self.developer)

    def test_manager_can_unassign_developer_from_subtask(self):
        task = self.create_task(assigned_to=self.developer)
        subtask = ProjectSubTask.objects.create(
            title="Subtask",
            project_task=task,
            assigned_to=self.developer,
            status=task.status,
        )
        self.client.force_authenticate(user=self.developer)
        denied_response = self.client.patch(
            f"/api/subtasks/{subtask.pk}/",
            {"remove": True},
            format="json",
        )
        self.assertEqual(denied_response.status_code, 403)

        self.client.force_authenticate(user=self.manager)

        response = self.client.patch(
            f"/api/subtasks/{subtask.pk}/",
            {"remove": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        subtask.refresh_from_db()
        self.assertIsNone(subtask.assigned_to)
        self.assertEqual(subtask.updated_by, self.manager)

    def test_admin_can_bulk_update_subtask(self):
        subtask = self.create_subtask()
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/api/bulk/",
            {
                "model": "subtasks",
                "ids": [subtask.pk],
                "updates": {"title": "Updated subtask"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        subtask.refresh_from_db()
        self.assertEqual(subtask.title, "Updated subtask")
        self.assertEqual(subtask.updated_by, self.admin)

    def test_bulk_update_accepts_ids_inside_updates_list(self):
        subtasks = [self.create_subtask(), self.create_subtask()]
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            "/api/bulk/",
            {
                "model": "subtasks",
                "updates": [
                    {
                        "ids": [subtask.pk for subtask in subtasks],
                        "title": "Updated together",
                    }
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["updated_count"], 2)
        for subtask in subtasks:
            subtask.refresh_from_db()
            self.assertEqual(subtask.title, "Updated together")
            self.assertEqual(subtask.updated_by, self.admin)

    def test_teamleader_can_bulk_update_only_mapped_project_subtasks(self):
        subtask = self.create_subtask()
        mapping = ProjectMapping.objects.create(
            project=subtask.project_task.project
        )
        mapping.assign_to.add(self.teamleader)
        mapping.developers.add(self.developer)
        self.client.force_authenticate(user=self.teamleader)

        response = self.client.post(
            "/api/bulk/",
            {
                "model": "subtasks",
                "ids": [subtask.pk],
                "updates": {"description": "Updated by teamleader"},
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        subtask.refresh_from_db()
        self.assertEqual(subtask.description, "Updated by teamleader")

        unassigned_subtask = self.create_subtask()
        denied_response = self.client.post(
            "/api/bulk/",
            {
                "model": "subtasks",
                "ids": [unassigned_subtask.pk],
                "updates": {"description": "Should not be accessible"},
            },
            format="json",
        )
        self.assertEqual(denied_response.status_code, 404)

    def test_bulk_subtask_delete_soft_deletes_and_records_updater(self):
        subtask = self.create_subtask()
        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            "/api/bulk/",
            {"model": "subtasks", "ids": [subtask.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["deleted_count"], 1)
        subtask.refresh_from_db()
        self.assertTrue(subtask.is_deleted)
        self.assertEqual(subtask.updated_by, self.manager)

        self.client.force_authenticate(user=self.superadmin)
        list_response = self.client.get("/api/subtasks/")
        self.assertNotIn(
            subtask.pk,
            [item["id"] for item in list_response.data["results"]],
        )

    def test_developer_cannot_bulk_update_or_delete_subtasks(self):
        subtask = self.create_subtask()
        self.client.force_authenticate(user=self.developer)

        update_response = self.client.post(
            "/api/bulk/",
            {
                "model": "subtasks",
                "ids": [subtask.pk],
                "updates": {"title": "Not allowed"},
            },
            format="json",
        )
        delete_response = self.client.post(
            "/api/bulk/",
            {"model": "subtasks", "ids": [subtask.pk]},
            format="json",
        )

        self.assertEqual(update_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 403)
        subtask.refresh_from_db()
        self.assertEqual(subtask.title, "Subtask 1")
        self.assertFalse(subtask.is_deleted)

    def create_subtask(self):
        task = self.create_task(assigned_to=self.developer)
        return ProjectSubTask.objects.create(
            title=f"Subtask {ProjectSubTask.objects.count() + 1}",
            project_task=task,
            assigned_to=self.developer,
            status=task.status,
        )

    def create_task(self, assigned_to=None):
        project = self.create_project()
        task_status = ProjectTaskStatus.objects.create(
            name=f"Status {ProjectTaskStatus.objects.count() + 1}"
        )
        return ProjectTask.objects.create(
            title=f"Task {ProjectTask.objects.count() + 1}",
            project=project,
            status=task_status,
            assigned_to=assigned_to,
        )

    def create_project(self):
        return Project.objects.create(
            title=f"Project {Project.objects.count() + 1}",
            manager=self.manager,
        )

    @staticmethod
    def create_attachment(project, uploader):
        return ProjectAttachement.objects.create(
            project=project,
            file=SimpleUploadedFile(
                f"attachment-{uploader.pk}.txt",
                b"attachment content",
                content_type="text/plain",
            ),
            uploaded_by=uploader,
        )
