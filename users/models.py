
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.db.models import Q
from django.db.models.signals import post_save
from django.dispatch import receiver
from profile import Profile
from django.utils import timezone

# Dynamic Profile Model
class Profile(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_profiles",
    )
    created_by_role = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    def __str__(self):
        return self.name
    
class ProjectType(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    def __str__(self):
        return self.name


class ProjectStatus(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    def __str__(self):
        return self.name


class ProjectTaskStatus(models.Model):
    name = models.CharField(max_length=100, unique=True)
    is_active = models.BooleanField(default=True)
    is_default = models.BooleanField(default=False)
    def __str__(self):
        return self.name
    
class BaseModel(models.Model):

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_created"
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="%(class)s_updated"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

# User Model

class User(AbstractUser,BaseModel):

    class GenderChoices(models.TextChoices):
        MALE = "Male", "Male"
        FEMALE = "Female", "Female"
        OTHER = "Other", "Other"
        PREFER_NOT_TO_SAY = "Prefer not to say", "Prefer not to say"

    class BloodGroupChoices(models.TextChoices):
        A_POSITIVE = "A+", "A+"
        A_NEGATIVE = "A-", "A-"
        B_POSITIVE = "B+", "B+"
        B_NEGATIVE = "B-", "B-"
        AB_POSITIVE = "AB+", "AB+"
        AB_NEGATIVE = "AB-", "AB-"
        O_POSITIVE = "O+", "O+"
        O_NEGATIVE = "O-", "O-"

    class StatusChoices(models.TextChoices):
        ACTIVE = "Active", "Active"
        INACTIVE = "Inactive", "Inactive"

    class OTPPurposeChoices(models.TextChoices):
        EMAIL_VERIFICATION = "email_verification", "Email Verification"
        PASSWORD_RESET = "password_reset", "Password Reset"

    # Username is optional and can be NULL.
    username = models.CharField(
        max_length=150,
        unique=True,
        null=True,
        blank=True,
    )

    email = models.EmailField(
        unique=True,
        blank=False,
        null=False,
    )

    # Profiles are configured dynamically in the database.
    profiles = models.ForeignKey(
        Profile,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="users",
    )

    date_of_birth = models.DateField(null=True, blank=True)

    gender = models.CharField(
        max_length=30,
        choices=GenderChoices.choices,
        null=True,
        blank=True,
    )

    nationality = models.CharField(
        max_length=100,
        null=True,
        blank=True,
    )

    image = models.ImageField(
        upload_to="user_images/",
        null=True,
        blank=True,
    )

    blood_group = models.CharField(
        max_length=3,
        choices=BloodGroupChoices.choices,
        null=True,
        blank=True,
    )

    emergency_contact_name = models.CharField(
        max_length=100,
        null=True,
        blank=True,
    )

    emergency_contact_number = models.CharField(
        max_length=20,
        null=True,
        blank=True,
    )

    emergency_contact_relationship = models.CharField(
        max_length=50,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=10,
        choices=StatusChoices.choices,
        default=StatusChoices.ACTIVE,
    )
      
    country = models.CharField(
        max_length=100,
        null=True,
        blank=True,
    )
    

    # OTP and request-limit fields
    attempt = models.PositiveIntegerField(default=0)

    otp_window_started_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    blocked_until = models.DateTimeField(
        null=True,
        blank=True,
    )

    

    otp = models.CharField(max_length=6, blank=True, default="")

    otp_purpose = models.CharField(
        max_length=30,
        choices=OTPPurposeChoices.choices,
        blank=True,
        default="",
    )

    otp_expires_at = models.DateTimeField(null=True, blank=True)

    @property
    def phone(self):
        if not self.pk:
            return getattr(self, "_pending_phone", None)
        contact = self.communications.filter(
            kind=UsersCommunication.Kind.PHONE,
            is_primary=True,
        ).first()
        return contact.value if contact else None

    @phone.setter
    def phone(self, value):
        if not self.pk:
            self._pending_phone = value
            return
        self._set_primary_phone(value)

    def _set_primary_phone(self, value):
        primary_contact = self.communications.filter(
            kind=UsersCommunication.Kind.PHONE,
            is_primary=True,
        ).first()
        if not value:
            if primary_contact:
                primary_contact.delete()
            return
        if primary_contact:
            primary_contact.value = value
            primary_contact.save(update_fields=["value"])
        else:
            UsersCommunication.objects.create(
                user=self,
                kind=UsersCommunication.Kind.PHONE,
                value=value,
                is_primary=True,
            )

    @property
    def permanent_address(self):
        if not self.pk:
            return getattr(self, "_pending_permanent_address", None)
        address = self.addresses.filter(is_primary=True).first()
        return address.address if address else None

    @permanent_address.setter
    def permanent_address(self, value):
        if not self.pk:
            self._pending_permanent_address = value
            return
        address = self.addresses.filter(is_primary=True).first()
        if not value:
            if address:
                address.delete()
            return
        if address:
            address.address = value
            address.save(update_fields=["address"])
        else:
            UserAddress.objects.create(
                user=self,
                address=value,
                is_primary=True,
            )

    @property
    def current_address(self):
        if not self.pk:
            return getattr(self, "_pending_current_address", None)
        address = self.addresses.filter(is_primary=False).first()
        return address.address if address else None

    @current_address.setter
    def current_address(self, value):
        if not self.pk:
            self._pending_current_address = value
            return
        address = self.addresses.filter(is_primary=False).first()
        if not value:
            if address:
                address.delete()
            return
        if address:
            address.address = value
            address.save(update_fields=["address"])
        else:
            UserAddress.objects.create(
                user=self,
                address=value,
                is_primary=False,
            )

    def save(self, *args, **kwargs):
        sentinel = object()
        pending_phone = self.__dict__.pop("_pending_phone", sentinel)
        pending_permanent_address = self.__dict__.pop(
            "_pending_permanent_address", sentinel
        )
        pending_current_address = self.__dict__.pop(
            "_pending_current_address", sentinel
        )
        super().save(*args, **kwargs)
        if pending_phone is not sentinel:
            self.phone = pending_phone
        if pending_permanent_address is not sentinel:
            self.permanent_address = pending_permanent_address
        if pending_current_address is not sentinel:
            if (
                pending_current_address
                and pending_permanent_address is sentinel
                and not self.addresses.filter(is_primary=True).exists()
            ):
                self.permanent_address = pending_current_address
            else:
                self.current_address = pending_current_address

    def __str__(self):
        return self.email or f"User {self.pk}"


class UsersCommunication(models.Model):
    class Kind(models.TextChoices):
        EMAIL = "email", "Email"
        PHONE = "phone", "Phone"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="communications",
    )
    kind = models.CharField(max_length=10, choices=Kind.choices)
    value = models.CharField(max_length=254)
    is_primary = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "kind"],
                condition=Q(is_primary=True),
                name="unique_primary_user_communication",
            ),
        ]

    def save(self, *args, **kwargs):
        with transaction.atomic():
            previous = None
            if self.pk:
                previous = UsersCommunication.objects.filter(
                    pk=self.pk,
                    kind=self.Kind.EMAIL,
                    is_primary=True,
                ).first()
            if (
                previous
                and (
                    self.kind != self.Kind.EMAIL
                    or not self.is_primary
                )
            ):
                raise ValidationError(
                    "A user's primary email cannot be removed."
                )
            if self.is_primary:
                UsersCommunication.objects.filter(
                    user_id=self.user_id,
                    kind=self.kind,
                    is_primary=True,
                ).exclude(pk=self.pk).update(is_primary=False)
            super().save(*args, **kwargs)
            if self.kind == self.Kind.EMAIL and self.is_primary:
                User.objects.filter(pk=self.user_id).update(email=self.value)

    def delete(self, *args, **kwargs):
        if self.kind == self.Kind.EMAIL and self.is_primary:
            raise ValidationError("A user's primary email cannot be removed.")
        return super().delete(*args, **kwargs)

    def __str__(self):
        return f"{self.kind}: {self.value}"


class UserAddress(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="addresses",
    )
    address = models.TextField()
    is_primary = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user"],
                condition=Q(is_primary=True),
                name="unique_primary_user_address",
            ),
        ]

    def save(self, *args, **kwargs):
        with transaction.atomic():
            if self.is_primary:
                UserAddress.objects.filter(
                    user_id=self.user_id,
                    is_primary=True,
                ).exclude(pk=self.pk).update(is_primary=False)
            super().save(*args, **kwargs)

    def __str__(self):
        return self.address


@receiver(post_save, sender=User)
def ensure_primary_user_email(sender, instance, **kwargs):
    if not instance.email:
        return
    primary_email = UsersCommunication.objects.filter(
        user=instance,
        kind=UsersCommunication.Kind.EMAIL,
        is_primary=True,
    ).first()
    if primary_email:
        UsersCommunication.objects.filter(pk=primary_email.pk).update(
            value=instance.email
        )
    else:
        UsersCommunication.objects.create(
            user=instance,
            kind=UsersCommunication.Kind.EMAIL,
            value=instance.email,
            is_primary=True,
        )


# Client Model

class Client(BaseModel):

    class StatusChoices(models.TextChoices):
        ACTIVE = "Active", "Active"
        INACTIVE = "Inactive", "Inactive"

    fname = models.CharField(max_length=100, blank=True)
    lname = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=100, blank=True)
    contactno = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)

    email = models.EmailField(
        unique=True,
        null=True,
        blank=True,
    )

    status = models.CharField(
        max_length=10,
        choices=StatusChoices.choices,
        default=StatusChoices.ACTIVE,
    )

    

    def __str__(self):
        return f"{self.fname} {self.lname}".strip()



# Project Model

class Project(BaseModel):

    title = models.CharField(max_length=200, unique=True)

    description = models.TextField(
        null=True,
        blank=True,
    )

    type = models.CharField(
        max_length=100,
        default="Null",
    )

    date_of_completion = models.DateField(null=True, blank=True)

    status = models.CharField(
        max_length=100,
        default="Not Started",
    )

    client = models.ForeignKey(
        "users.Client",
        on_delete=models.SET_NULL,
        related_name="projects",
        null=True,
        blank=True,
    )

    manager = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="managed_projects",
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_projects"
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_projects"
    )

    is_deleted = models.BooleanField(default=False)

    def __str__(self):
        return self.title
class ProjectAttachement(models.Model):
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="attachments",
    )
    file = models.FileField(upload_to="project_attachments/")
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attachements_uploaded",
    )
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Attachement for {self.project.title} uploaded by {self.uploaded_by.email if self.uploaded_by else 'Unknown'}"


class ProjectTask(models.Model):

    assigned_to = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name="assigned_tasks",
        null=True,
        blank=True
    )

    assigned_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks_assigned_by"
    )

    title = models.CharField(
        max_length=200,
        unique=True
    )

    project = models.ForeignKey(
        "users.Project",
        on_delete=models.CASCADE,
        related_name="tasks"
    )

    start_date = models.DateField(
        null=True,
        blank=True
    )

    completion_date = models.DateField(
        null=True,
        blank=True
    )

    deadline_date = models.DateField(
        null=True,
        blank=True
    )

    status = models.ForeignKey(
        ProjectTaskStatus,
        on_delete=models.PROTECT,
        related_name="project_tasks"
    )

    is_deleted = models.BooleanField(default=False)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_project_tasks"
    )

    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="updated_project_tasks"
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

class ProjectTaskcomment(models.Model):

    project_task = models.ForeignKey(
        ProjectTask,
        on_delete=models.CASCADE,
        related_name="comments",
    )

    project = models.ForeignKey(
        "users.Project",
        on_delete=models.CASCADE,
        related_name="task_comments",
    )

    commented_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="task_comments",
    )

    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Comment by {self.commented_by.email if self.commented_by else 'Unknown'} on task {self.project_task.title}"

class ProjectMapping(models.Model):

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="project_mappings"
    )

    # Manager assigns Team Leaders
    assign_to = models.ManyToManyField(
        User,
        related_name="assigned_projects",
        blank=True
    )

    # Team Leaders assign Developers
    developers = models.ManyToManyField(
        User,
        related_name="developer_projects",
        blank=True
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["project"],
                name="unique_project_mapping"
            )
        ]

    def __str__(self):
        return f"Project Mapping - {self.project.id}"

class ProjectSubTask(models.Model):

    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    is_deleted = models.BooleanField(default=False)

    project_task = models.ForeignKey(
        ProjectTask,
        on_delete=models.CASCADE,
        related_name="subtasks"
    )

    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="created_subtasks"
    )

    assigned_to = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="assigned_subtasks"
    )

    status = models.ForeignKey(
        ProjectTaskStatus,
        on_delete=models.PROTECT
    )

    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name="subtasks_created"
    )
    updated_by = models.ForeignKey(
    settings.AUTH_USER_MODEL,
    on_delete=models.SET_NULL,
    null=True,
    blank=True,
    related_name="updated_project_subtasks"
)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)