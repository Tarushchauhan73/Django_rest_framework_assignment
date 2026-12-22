
from urllib import request
from urllib import request
from xml.dom.minidom import Attr

from django.db import transaction
from django.db.models import Value
from rest_framework import serializers
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
import re
from .models import (
    Client,
    Profile,
    Project,
    ProjectAttachement,
    ProjectMapping,
    ProjectStatus,
    ProjectSubTask,
    ProjectTaskStatus,
    ProjectType,
    UserAddress,
    UsersCommunication,
)
from .models import Project, ProjectAttachement, Client, User
from .models import ProjectTask, ProjectTaskcomment
User = get_user_model()


class StrictStringField(serializers.CharField):

    def to_internal_value(self, data):

        if not isinstance(data, str):
            raise serializers.ValidationError(
                "Please enter a valid string, not a number."
            )

        value = super().to_internal_value(data)

        if value.isdigit():
            raise serializers.ValidationError(
                "Please enter a valid string, not a number."
            )

        return value


class ProjectTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectType
        fields = "__all__"
        read_only_fields = ["id"]


class ProjectStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectStatus
        fields = "__all__"
        read_only_fields = ["id"]


class ProjectTaskStatusSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProjectTaskStatus
        fields = "__all__"
        read_only_fields = ["id"]


class ProfileSerializer(serializers.ModelSerializer):

    role = StrictStringField(
        source="name",
        required=True,
        allow_null=False,
        allow_blank=False
    )

    def validate_role(self, value):

        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Role cannot be empty."
            )

        if value.lower() == "null":
            raise serializers.ValidationError(
                "Role cannot be null."
            )

        # Only alphabets and spaces are allowed
        if not re.fullmatch(r"[A-Za-z ]+", value):
            raise serializers.ValidationError(
                "Role can contain only alphabets and spaces."
            )

        existing_profile = Profile.objects.filter(
            name__iexact=value
        )

        if self.instance:
            existing_profile = existing_profile.exclude(
                id=self.instance.id
            )

        if existing_profile.exists():
            raise serializers.ValidationError(
                "This role already exists."
            )

        return value

    class Meta:
        model = Profile
        fields = ["id", "role", "is_active", "is_default"]

    class Meta:
        model = Profile
        fields = ["id", "role", "is_active", "is_default"]


class UserDetailSerializer(serializers.ModelSerializer):
    

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
          
        ]
        


from django.utils.text import slugify


class OldClientSerializer(serializers.ModelSerializer):

    created_by = UserDetailSerializer(read_only=True)
    updated_by = UserDetailSerializer(read_only=True)

    class Meta:
        model = Client
        fields = [
            "id",
            "fname",
            "lname",
            "country",
            "contactno",
            "address",
            "email",
            "status",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]
        


class ClientSerializer(serializers.ModelSerializer):

    fname = serializers.CharField(source="first_name")
    lname = serializers.CharField(source="last_name")

    contactno = serializers.CharField(
        source="phone",
        required=False,
        allow_blank=True
    )

    address = serializers.CharField(
        source="permanent_address",
        required=False,
        allow_blank=True
    )

    created_by = UserDetailSerializer(read_only=True)
    updated_by = UserDetailSerializer(read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "fname",
            "lname",
            "country",
            "contactno",
            "address",
            "email",
            "status",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        for field in ["first_name", "last_name", "email"]:

            if self.instance is not None and field not in attrs:
                continue

            value = attrs.get(field)

            if value is None or (
                isinstance(value, str) and not value.strip()
            ):
                error_field = {
                    "first_name": "fname",
                    "last_name": "lname",
                    "email": "email",
                }[field]

                raise serializers.ValidationError({
                    error_field: f"{error_field.capitalize()} is required."
                })

        return attrs

    def create(self, validated_data):

        # Get Client profile
        client_profile = Profile.objects.filter(
            name__iexact="client"
        ).order_by("id").first()

        if client_profile is None:
            raise serializers.ValidationError({
                "profile": "Client profile does not exist."
            })

        validated_data["profiles"] = client_profile

        # Generate unique username
        base_username = slugify(
            validated_data["email"].split("@")[0]
        ) or "client"

        username = base_username[:150]
        count = 1

        while User.objects.filter(username=username).exists():

            suffix = f"_{count}"

            username = (
                base_username[:150 - len(suffix)] + suffix
            )

            count += 1

        validated_data["username"] = username

        # Generate default password
        email_prefix = validated_data["email"].split("@")[0]
        default_password = email_prefix + "@123"

        # Create User account
        user = User(**validated_data)

        # Store password securely
        user.set_password(default_password)

        user.save()

        return user



class AssignedUserDetailsSerializer(serializers.ModelSerializer):

    profile = serializers.SerializerMethodField()

    def get_profile(self, obj):
        return obj.profiles.name if obj.profiles else None

    class Meta:
        model = User
        fields = [
            "id",
            "first_name",
            "last_name",
            "email",
            "profile"
        ]


class UsersCommunicationSerializer(serializers.ModelSerializer):

    id = serializers.IntegerField(
        required=False,
        min_value=1
    )

    email = serializers.EmailField(
        required=False,
        allow_null=True,
        allow_blank=True
    )

    phone = serializers.CharField(
        required=False,
        allow_null=True,
        allow_blank=True
    )

    

    is_primary = serializers.BooleanField(required=False)

    class Meta:
        model = UsersCommunication
        fields = [
            "id",
            "email",
            "phone",
            "is_primary",
           
        ]
class UserAddressSerializer(serializers.ModelSerializer):

    id = serializers.IntegerField(
        required=False,
        min_value=1
    )

    city = serializers.CharField(
        required=False,
        allow_blank=True
    )

    state = serializers.CharField(
        required=False,
        allow_blank=True
    )

    zip_code = serializers.CharField(
        required=False,
        allow_blank=True
    )

    is_primary = serializers.BooleanField(required=False)

    class Meta:
        model = UserAddress
        fields = [
            "id",
            "address",
            "city",
            "state",
            "zip_code",
            "is_primary"
        ]


class PermissionDetailsField(serializers.PrimaryKeyRelatedField):

    def to_representation(self, value):

        return {
            "id": value.id,
            "codename": value.codename,
            "label": value.name
        }
class PermissionDetailsField(serializers.PrimaryKeyRelatedField):

    def to_representation(self, value):

        return {
            "id": value.id,
            "codename": value.codename,
            "label": value.name
        }


class UserSerializer(serializers.ModelSerializer):

    first_name = StrictStringField(required=False)
    last_name = StrictStringField(required=False)

    phone = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    permanent_address = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    current_address = serializers.CharField(
        required=False,
        allow_blank=True,
        allow_null=True
    )

    communications = UsersCommunicationSerializer(
        many=True,
        required=True
    )

    addresses = UserAddressSerializer(
        many=True,
        required=True
    )

    created_by = AssignedUserDetailsSerializer(read_only=True)
    updated_by = AssignedUserDetailsSerializer(read_only=True)

    username = serializers.CharField(
        required=True,
        allow_blank=True,
        allow_null=True,
        validators=[]
    )

    email = serializers.EmailField(
        required=True,
        allow_blank=False,
        allow_null=False
    )

    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=False,
        style={"input_type": "password"}
    )

    profile = serializers.CharField(
        required=False,
        write_only=True
    )

    profile_id = serializers.PrimaryKeyRelatedField(
        queryset=Profile.objects.filter(is_active=True),
        source="profiles",
        write_only=True,
        required=False,
        allow_null=True
    )

    permissions = PermissionDetailsField(
        queryset=Permission.objects.filter(
            content_type__app_label="users",
            content_type__model__in=[
                "user",
                "project",
                "projecttask",
                "projectsubtask"
            ]
        ),
        many=True,
        required=True
    )

    profiles = serializers.SerializerMethodField()

    class Meta:
        model = User

        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
            "password",
            "profiles",
            "profile",
            "profile_id",
            "date_of_birth",
            "gender",
            "nationality",
            "image",
            "blood_group",
            "communications",
            "addresses",
            "permissions",
            "phone",
            "permanent_address",
            "country",
            "current_address",
            "emergency_contact_name",
            "emergency_contact_number",
            "emergency_contact_relationship",
            "status",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at"
        ]

        read_only_fields = ["id"]

    # INITIALIZE

    def __init__(self, *args, **kwargs):

        super().__init__(*args, **kwargs)

        if self.instance:

            self.fields["email"].required = False
            self.fields["profile_id"].required = False
            self.fields["username"].required = False
            self.fields["communications"].required = False
            self.fields["addresses"].required = False
            self.fields["permissions"].required = False

    # PROFILE OUTPUT

    def get_profiles(self, obj):

        if obj.profiles:

            return {
                "id": obj.profiles.id,
                "role": obj.profiles.name,
                "is_active": obj.profiles.is_active,
                "is_default": obj.profiles.is_default
            }

        return None

    # PERMISSIONS OUTPUT

    def to_representation(self, instance):

        data = super().to_representation(instance)

        if instance.profiles:

            permissions = instance.profiles.permissions.all()

            data["permissions"] = [
                {
                    "id": permission.id,
                    "codename": permission.codename,
                    "label": permission.name
                }
                for permission in permissions
            ]

        else:

            data["permissions"] = []

        return data

    def to_internal_value(self, data):

        data = data.copy()

        if "profiles" in data:
            data["profile_id"] = data.pop("profiles")

        return super().to_internal_value(data)

    # EMAIL VALIDATION

    def validate_email(self, value):

        value = value.strip().lower()

        existing_user = User.objects.filter(
            email__iexact=value
        )

        if self.instance:
            existing_user = existing_user.exclude(
                id=self.instance.id
            )

        if existing_user.exists():

            raise serializers.ValidationError(
                "A user with this email already exists."
            )

        existing_contact = UsersCommunication.objects.filter(
            email__iexact=value
        )

        if self.instance:
            existing_contact = existing_contact.exclude(
                user_id=self.instance.pk
            )

        if existing_contact.exists():

            raise serializers.ValidationError(
                "This email is already used by another user."
            )

        return value

    # USERNAME VALIDATION

    def validate_username(self, value):

        if value is None:
            return value

        value = value.strip()

        existing_user = User.objects.filter(
            username__iexact=value
        )

        if self.instance:
            existing_user = existing_user.exclude(
                id=self.instance.id
            )

        if existing_user.exists():

            raise serializers.ValidationError(
                "A user with this username already exists."
            )

        return value or None

    # PROFILE VALIDATION

    def validate_profile(self, value):

        if not isinstance(value, str) or not value.strip():

            raise serializers.ValidationError(
                "Role must contain a valid string value."
            )

        value = value.strip()

        if value.isdigit():

            raise serializers.ValidationError(
                "Role must contain a string value, not a number."
            )

        if self.instance and self.instance.profiles:

            current_profile = self.instance.profiles

            if (
                current_profile.is_default
                and current_profile.created_by_id is None
            ):

                raise serializers.ValidationError(
                    "Default profiles cannot be edited."
                )

        profile = Profile.objects.filter(
            name__iexact=value,
            is_active=True
        ).first()

        if not profile:

            raise serializers.ValidationError(
                "Profile does not exist."
            )

        return profile

    # MAIN VALIDATION

    def validate(self, attrs):

        communications = attrs.get("communications", [])
        addresses = attrs.get("addresses", [])

        request = self.context.get("request")

        is_patch = (
            request
            and request.method == "PATCH"
            and self.instance is not None
        )

        is_put = (
            request
            and request.method == "PUT"
            and self.instance is not None
        )

        # PATCH: SAME PROFILE ALLOWED, DIFFERENT PROFILE NOT ALLOWED

        if is_patch:

            requested_profile = (
                attrs.get("profiles") or attrs.get("profile")
            )

            if requested_profile is not None:

                if requested_profile.id != self.instance.profiles_id:

                    raise serializers.ValidationError({
                        "profile_id": (
                            "Profile cannot be changed using PATCH."
                        )
                    })

        # PUT: FIND COMMUNICATIONS THAT WILL BE DELETED

        incoming_ids = {
            contact.get("id")
            for contact in communications
            if contact.get("id")
        }

        omitted_ids = set()

        if is_put and "communications" in attrs:

            omitted_ids = set(
                UsersCommunication.objects.filter(
                    user=self.instance
                ).exclude(
                    id__in=incoming_ids
                ).values_list("id", flat=True)
            )

        # PUT: FIND ADDRESSES THAT WILL BE DELETED

        incoming_address_ids = {
            address.get("id")
            for address in addresses
            if address.get("id")
        }

        omitted_address_ids = set()

        if is_put and "addresses" in attrs:

            omitted_address_ids = set(
                UserAddress.objects.filter(
                    user=self.instance
                ).exclude(
                    id__in=incoming_address_ids
                ).values_list("id", flat=True)
            )

        # REQUIRED FIELDS ONLY DURING POST

        if self.instance is None:

            if not attrs.get("username"):

                raise serializers.ValidationError({
                    "username": "This field is required."
                })

            if not communications:

                raise serializers.ValidationError({
                    "communications": (
                        "At least one communication is required."
                    )
                })

            if not addresses:

                raise serializers.ValidationError({
                    "addresses": "At least one address is required."
                })

        primary_by_type = {}
        seen_contacts = set()

        # VALIDATE COMMUNICATIONS

        for contact in communications:

            contact_id = contact.get("id")
            existing_record = None

            if contact_id and self.instance:

                existing_record = UsersCommunication.objects.filter(
                    pk=contact_id,
                    user=self.instance
                ).first()

                if not existing_record:

                    raise serializers.ValidationError({
                        "communications": (
                            f"Communication ID {contact_id} does not "
                            "belong to this user."
                        )
                    })

            elif contact_id:

                raise serializers.ValidationError({
                    "communications": (
                        "Communication IDs cannot be supplied when "
                        "creating a user."
                    )
                })

            # PATCH: MATCH EXISTING COMMUNICATION BY VALUE

            elif is_patch:

                email_value = contact.get("email")
                phone_value = contact.get("phone")

                if email_value:

                    existing_record = UsersCommunication.objects.filter(
                        user=self.instance,
                        email__iexact=email_value.strip()
                    ).first()

                elif phone_value:

                    existing_record = UsersCommunication.objects.filter(
                        user=self.instance,
                        phone=phone_value.strip()
                    ).first()

                if existing_record:

                    contact["id"] = existing_record.id
                    contact_id = existing_record.id

            # GET EXISTING EMAIL AND PHONE

            if existing_record:

                email = contact.get(
                    "email",
                    existing_record.email
                )

                phone = contact.get(
                    "phone",
                    existing_record.phone
                )

            else:

                email = contact.get("email")
                phone = contact.get("phone")

            email = email.strip().lower() if email else None
            phone = phone.strip() if phone else None

            # EACH COMMUNICATION MUST HAVE EITHER EMAIL OR PHONE

            if bool(email) == bool(phone):

                raise serializers.ValidationError({
                    "communications": (
                        "Each communication must contain either an email "
                        "or a phone number, not both."
                    )
                })

            if email:

                email = serializers.EmailField().run_validation(
                    email
                ).lower()

                if "email" in contact:
                    contact["email"] = email

                contact_type = "email"
                contact_value = email

                existing_contact = UsersCommunication.objects.filter(
                    email__iexact=email
                )

            else:

                if "phone" in contact:
                    contact["phone"] = phone

                contact_type = "phone"
                contact_value = phone

                existing_contact = UsersCommunication.objects.filter(
                    phone__iexact=phone
                )

            # CHECK DUPLICATES IN REQUEST

            contact_key = (
                contact_type,
                contact_value.casefold()
            )

            if contact_key in seen_contacts:

                raise serializers.ValidationError({
                    "communications": (
                        "Duplicate communication values are not allowed."
                    )
                })

            seen_contacts.add(contact_key)

            if contact_id:

                existing_contact = existing_contact.exclude(
                    pk=contact_id
                )

            # CHECK DUPLICATE ACROSS USERS

            duplicate_contacts = existing_contact

            if self.instance:

                duplicate_contacts = duplicate_contacts.exclude(
                    user_id=self.instance.pk
                )

            if duplicate_contacts.exists():

                if contact_type == "email":
                    message = (
                        "This email is already used by another user."
                    )
                else:
                    message = (
                        "This phone number is already used by another user."
                    )

                raise serializers.ValidationError({
                    "communications": message
                })

            # CHECK DUPLICATE WITHIN SAME USER

            if self.instance:

                same_user_contacts = existing_contact.filter(
                    user=self.instance
                )

                if is_put and omitted_ids:

                    same_user_contacts = same_user_contacts.exclude(
                        pk__in=omitted_ids
                    )

                if same_user_contacts.exists():

                    if contact_type == "email":
                        message = (
                            "This email is already used by this user."
                        )
                    else:
                        message = (
                            "This phone number is already used by this user."
                        )

                    raise serializers.ValidationError({
                        "communications": message
                    })

            # PRIMARY COMMUNICATION VALIDATION

            if contact.get("is_primary", False):

                if contact_type in primary_by_type:

                    raise serializers.ValidationError({
                        "communications": (
                            f"Only one primary {contact_type} is allowed "
                            "per user."
                        )
                    })

                if self.instance:

                    existing_primary = UsersCommunication.objects.filter(
                        user=self.instance,
                        is_primary=True
                    )

                    if is_put and omitted_ids:

                        existing_primary = existing_primary.exclude(
                            pk__in=omitted_ids
                        )

                    if contact_id:

                        existing_primary = existing_primary.exclude(
                            pk=contact_id
                        )

                    if existing_primary.exists():

                        raise serializers.ValidationError({
                            "communications": (
                                f"There is already a primary {contact_type}. "
                                "Change it first before assigning another "
                                f"primary {contact_type}."
                            )
                        })

                primary_by_type[contact_type] = contact_value

        # VALIDATE PRIMARY EMAIL

        primary_email = primary_by_type.get("email")

        if primary_email:

            if (
                "email" in attrs
                and attrs["email"].strip().casefold()
                != primary_email.casefold()
            ):

                raise serializers.ValidationError({
                    "email": (
                        "The primary communication email must match "
                        "the user's primary email."
                    )
                })

            if "email" not in attrs and self.instance is None:

                attrs["email"] = primary_email

        target_email = primary_email or attrs.get(
            "email",
            self.instance.email if self.instance else None
        )

        if target_email:

            target_email = target_email.strip().lower()

            duplicate_users = User.objects.filter(
                email__iexact=target_email
            )

            if self.instance:

                duplicate_users = duplicate_users.exclude(
                    pk=self.instance.pk
                )

            if duplicate_users.exists():

                raise serializers.ValidationError({
                    "email": "A user with this email already exists."
                })

            duplicate_contacts = UsersCommunication.objects.filter(
                email__iexact=target_email
            )

            if self.instance:

                duplicate_contacts = duplicate_contacts.exclude(
                    user_id=self.instance.pk
                )

            if duplicate_contacts.exists():

                raise serializers.ValidationError({
                    "email": (
                        "This email is already used by another user."
                    )
                })

        # VALIDATE PRIMARY PHONE

        primary_phone = primary_by_type.get("phone")

        if (
            primary_phone
            and attrs.get("phone") not in (None, "", primary_phone)
        ):

            raise serializers.ValidationError({
                "phone": (
                    "The primary communication phone must match "
                    "the user's primary phone."
                )
            })

        # VALIDATE ADDRESSES

        if len([
            item for item in addresses
            if item.get("is_primary")
        ]) > 1:

            raise serializers.ValidationError({
                "addresses": (
                    "Only one primary address is allowed per user."
                )
            })

        for address in addresses:

            address_id = address.get("id")

            if address_id and self.instance:

                if not UserAddress.objects.filter(
                    pk=address_id,
                    user=self.instance
                ).exists():

                    raise serializers.ValidationError({
                        "addresses": (
                            f"Address ID {address_id} does not belong "
                            "to this user."
                        )
                    })

            elif address_id:

                raise serializers.ValidationError({
                    "addresses": (
                        "Address IDs cannot be supplied when "
                        "creating a user."
                    )
                })

            # PATCH: MATCH EXISTING ADDRESS BY DETAILS

            elif is_patch and address.get("address"):

                existing_address = UserAddress.objects.filter(
                    user=self.instance,
                    address=address.get("address"),
                    city=address.get("city", ""),
                    state=address.get("state", ""),
                    zip_code=address.get("zip_code", "")
                ).first()

                if existing_address:

                    address["id"] = existing_address.id
                    address_id = existing_address.id

            # CHECK EXISTING PRIMARY ADDRESS

            if address.get("is_primary", False) and self.instance:

                existing_primary = UserAddress.objects.filter(
                    user=self.instance,
                    is_primary=True
                )

                if is_put and omitted_address_ids:

                    existing_primary = existing_primary.exclude(
                        pk__in=omitted_address_ids
                    )

                if address_id:

                    existing_primary = existing_primary.exclude(
                        pk=address_id
                    )

                if existing_primary.exists():

                    raise serializers.ValidationError({
                        "addresses": (
                            "There is already a primary address. "
                            "Change it first before assigning another "
                            "primary address."
                        )
                    })

        # PREVENT MIXING NESTED AND LEGACY ADDRESS FIELDS

        if "addresses" in attrs and (
            "permanent_address" in attrs
            or "current_address" in attrs
        ):

            raise serializers.ValidationError({
                "addresses": (
                    "Use either the addresses list or legacy address "
                    "fields, not both."
                )
            })

        return attrs

    # CREATE

    @transaction.atomic
    def create(self, validated_data):

        communications = validated_data.pop(
            "communications", []
        )

        addresses = validated_data.pop(
            "addresses", []
        )

        phone = validated_data.pop("phone", None)

        permanent_address = validated_data.pop(
            "permanent_address", None
        )

        current_address = validated_data.pop(
            "current_address", None
        )

        profile = validated_data.pop("profile", None)
        profiles = validated_data.pop("profiles", None)

        permissions = validated_data.pop("permissions")

        profile = profile or profiles

        if profile is None:

            profile = Profile.objects.filter(
                name="Standard",
                is_active=True,
                is_default=True
            ).first()

            if profile is None:

                raise serializers.ValidationError({
                    "profile_id": "Default Standard profile not found."
                })

        password = validated_data.pop("password", None)

        if not password:

            email = validated_data.get(
                "email", ""
            ).strip().lower()

            password = email.split("@")[0] + "@123"

        user = User(**validated_data)

        user.profiles = profile
        user.set_password(password)
        user.save()

        # ASSIGN PERMISSIONS TO THE SELECTED PROFILE

        profile.permissions.set(permissions)

        self._save_communications(user, communications)
        self._save_addresses(user, addresses)

        if phone:
            self._save_legacy_phone(user, phone)

        if permanent_address:

            self._save_legacy_address(
                user,
                permanent_address,
                True
            )

        if current_address:

            has_primary = user.addresses.filter(
                is_primary=True
            ).exists()

            self._save_legacy_address(
                user,
                current_address,
                not has_primary
            )

        self._sync_primary_email(user)

        return user

    # UPDATE

    @transaction.atomic
    def update(self, instance, validated_data):

        communications = validated_data.pop(
            "communications", serializers.empty
        )

        addresses = validated_data.pop(
            "addresses", serializers.empty
        )

        phone = validated_data.pop(
            "phone", serializers.empty
        )

        permanent_address = validated_data.pop(
            "permanent_address", serializers.empty
        )

        current_address = validated_data.pop(
            "current_address", serializers.empty
        )

        password = validated_data.pop("password", None)

        profile = validated_data.pop("profile", None)
        profiles = validated_data.pop("profiles", None)

        permissions = validated_data.pop(
            "permissions", serializers.empty
        )

        requested_profile = profile or profiles

        request = self.context.get("request")
        is_patch = request and request.method == "PATCH"

        # PROFILE UPDATE

        if requested_profile is not None:

            if is_patch:

                if requested_profile.id != instance.profiles_id:

                    raise serializers.ValidationError({
                        "profile_id": (
                            "Profile cannot be changed using PATCH."
                        )
                    })

            else:

                if (
                    instance.profiles
                    and instance.profiles.is_default
                    and instance.profiles.created_by_id is None
                ):

                    raise serializers.ValidationError({
                        "profile": "Default profiles cannot be edited."
                    })

                instance.profiles = requested_profile

        # UPDATE PROFILE PERMISSIONS WHEN PROVIDED

        if permissions is not serializers.empty:

            if instance.profiles:

                instance.profiles.permissions.set(permissions)

            else:

                raise serializers.ValidationError({
                    "permissions": "Please assign a profile first."
                })

        # USERNAME VALIDATION

        new_username = validated_data.get(
            "username",
            instance.username
        )

        if new_username == "":

            new_username = None
            validated_data["username"] = None

        if new_username is not None:

            if User.objects.filter(
                username__iexact=new_username
            ).exclude(pk=instance.pk).exists():

                raise serializers.ValidationError({
                    "username": "This username is already in use."
                })

        # UPDATE NORMAL USER FIELDS

        for field, value in validated_data.items():

            setattr(instance, field, value)

        if password:
            instance.set_password(password)

        instance.save()

        # SYNC DIRECT EMAIL UPDATE WITH PRIMARY COMMUNICATION

        if "email" in validated_data:

            primary_email = instance.communications.filter(
                email__isnull=False,
                is_primary=True
            ).first()

            if primary_email:

                primary_email.email = instance.email
                primary_email.save(update_fields=["email"])

        # UPDATE COMMUNICATIONS ONLY WHEN PROVIDED

        if communications is not serializers.empty:

            self._save_communications(
                instance,
                communications
            )

        # UPDATE ADDRESSES ONLY WHEN PROVIDED

        if addresses is not serializers.empty:

            self._save_addresses(
                instance,
                addresses
            )

        if phone is not serializers.empty:

            self._save_legacy_phone(
                instance,
                phone
            )

        if permanent_address is not serializers.empty:

            self._save_legacy_address(
                instance,
                permanent_address,
                True
            )

        if current_address is not serializers.empty:

            self._save_legacy_address(
                instance,
                current_address,
                False
            )

        self._sync_primary_email(instance)

        return instance

    # SAVE COMMUNICATIONS

    def _save_communications(self, user, communications):

        request = self.context.get("request")

        is_put = request and request.method == "PUT"

        # PUT: DELETE COMMUNICATIONS WHOSE IDS ARE NOT PROVIDED

        if is_put:

            incoming_ids = [
                data["id"]
                for data in communications
                if data.get("id")
            ]

            UsersCommunication.objects.filter(
                user=user
            ).exclude(
                id__in=incoming_ids
            ).delete()

        # SAVE PRIMARY COMMUNICATIONS FIRST

        communications = sorted(
            communications,
            key=lambda item: not item.get("is_primary", False)
        )

        for data in communications:

            contact_id = data.get("id")

            # UPDATE EXISTING COMMUNICATION

            if contact_id:

                contact = UsersCommunication.objects.get(
                    pk=contact_id,
                    user=user
                )

                was_primary = contact.is_primary

                if "email" in data:
                    contact.email = data["email"]

                if "phone" in data:
                    contact.phone = data["phone"]

                if "is_primary" in data:
                    contact.is_primary = data["is_primary"]

                contact.save()

                # GENERATE PASSWORD WHEN SECONDARY EMAIL BECOMES PRIMARY

                if (
                    not was_primary
                    and contact.is_primary
                    and contact.email
                ):

                    password = (
                        contact.email.split("@")[0] + "@123"
                    )

                    user.set_password(password)
                    user.save(update_fields=["password"])

            # CREATE NEW COMMUNICATION

            else:

                contact = UsersCommunication.objects.create(
                    user=user,
                    email=data.get("email"),
                    phone=data.get("phone"),
                    is_primary=data.get("is_primary", False)
                )

                if contact.is_primary and contact.email:

                    password = (
                        contact.email.split("@")[0] + "@123"
                    )

                    user.set_password(password)
                    user.save(update_fields=["password"])

        self._sync_primary_email(user)

    # SAVE ADDRESSES

    def _save_addresses(self, user, addresses):

        request = self.context.get("request")

        is_put = request and request.method == "PUT"

        # PUT: DELETE ADDRESSES WHOSE IDS ARE NOT PROVIDED

        if is_put:

            incoming_ids = [
                data["id"]
                for data in addresses
                if data.get("id")
            ]

            UserAddress.objects.filter(
                user=user
            ).exclude(
                id__in=incoming_ids
            ).delete()

        for data in addresses:

            address_id = data.get("id")

            # UPDATE EXISTING ADDRESS

            if address_id:

                address = UserAddress.objects.get(
                    pk=address_id,
                    user=user
                )

                for field in (
                    "address",
                    "city",
                    "state",
                    "zip_code",
                    "is_primary"
                ):

                    if field in data:
                        setattr(address, field, data[field])

                address.save()

            # CREATE NEW ADDRESS

            else:

                UserAddress.objects.create(
                    user=user,
                    address=data["address"],
                    city=data.get("city", ""),
                    state=data.get("state", ""),
                    zip_code=data.get("zip_code", ""),
                    is_primary=data.get("is_primary", False)
                )

    # LEGACY PHONE

    def _save_legacy_phone(self, user, phone):

        contact = user.communications.filter(
            phone__isnull=False,
            is_primary=True
        ).first()

        if not phone:

            if contact:
                contact.delete()

        elif contact:

            contact.phone = phone
            contact.save(update_fields=["phone"])

        else:

            user.communications.create(
                phone=phone,
                is_primary=True
            )

    # LEGACY ADDRESS

    def _save_legacy_address(self, user, value, is_primary):

        address = user.addresses.filter(
            is_primary=is_primary
        ).first()

        if not value:

            if address:
                address.delete()

        elif address:

            address.address = value
            address.save()

        else:

            UserAddress.objects.create(
                user=user,
                address=value,
                is_primary=is_primary
            )

    # PRIMARY EMAIL SYNC

    def _sync_primary_email(self, user):

        primary_email = user.communications.filter(
            email__isnull=False,
            is_primary=True
        ).first()

        if primary_email:

            if user.email != primary_email.email:

                User.objects.filter(
                    pk=user.pk
                ).update(email=primary_email.email)

                user.email = primary_email.email
                
class AssignedUserDetailsSerializer(serializers.ModelSerializer):

    profile = serializers.CharField(
        source="profiles.name",
        read_only=True
    )

    class Meta:
        model = User
        fields = [
            "id",
            "first_name",
            "last_name",
            "profile"
        ]
class NestedProjectField(serializers.PrimaryKeyRelatedField):

    def to_representation(self, value):
        project = Project.objects.get(pk=value.pk)
        return ProjectDetailsSerializer(project).data

class NestedUserField(serializers.PrimaryKeyRelatedField):

    def to_representation(self, value):
        user = User.objects.get(pk=value.pk)
        return AssignedUserDetailsSerializer(user).data
    

class ProjectTaskSerializer(serializers.ModelSerializer):

    title = StrictStringField()

    project = NestedProjectField(
        queryset=Project.objects.all(),
        required=True
    )

    assigned_to = NestedUserField(
        queryset=User.objects.filter(
            profiles__name__iexact="developer",
            status="Active"
        ),
        required=False
    )

    # Accept status ID from Postman.
    status = serializers.PrimaryKeyRelatedField(
        queryset=ProjectTaskStatus.objects.filter(is_active=True),
        required=True
    )

    assigned_by = AssignedUserDetailsSerializer(
        read_only=True
    )

    created_by = AssignedUserDetailsSerializer(
        read_only=True
    )

    updated_by = AssignedUserDetailsSerializer(
        read_only=True
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance:
            self.fields["title"].required = False

    def validate_assigned_to(self, value):

        if value is None:
            return value

        if value.profiles is None:
            raise serializers.ValidationError(
                "This user does not have an assigned profile."
            )

        if value.profiles.name.lower() != "developer":
            raise serializers.ValidationError(
                "Only developers can be assigned to a task."
            )

        if value.status != "Active":
            raise serializers.ValidationError(
                "Only active developers can be assigned to a task."
            )

        return value

    def validate_title(self, value):
        return value.strip()

    def validate_project(self, value):

        request = self.context.get("request")

        if request:
            profile = getattr(request.user, "profiles", None)

            if profile and profile.name.strip().lower() == "teamleader":

                assigned_project = ProjectMapping.objects.filter(
                    project=value,
                    assign_to=request.user
                ).exists()

                if not assigned_project:
                    raise serializers.ValidationError(
                        "You cannot create tasks for this project because "
                        "it has not been assigned to you."
                    )

        return value

    def validate(self, attrs):

        request = self.context.get("request")

        user = request.user if request else None

        profile = getattr(user, "profiles", None) if user else None

        role = profile.name.strip().lower() if profile else ""

        # GET VALUES FOR POST, PUT AND PATCH
        title = attrs.get(
            "title",
            self.instance.title if self.instance else None
        )

        project = attrs.get(
            "project",
            self.instance.project if self.instance else None
        )

        assigned_to = attrs.get(
            "assigned_to",
            self.instance.assigned_to if self.instance else None
        )

        # DATE VALIDATION
        start_date = attrs.get(
            "start_date",
            getattr(self.instance, "start_date", None)
        )

        deadline_date = attrs.get(
            "deadline_date",
            getattr(self.instance, "deadline_date", None)
        )

        completion_date = attrs.get(
            "completion_date",
            getattr(self.instance, "completion_date", None)
        )

        if start_date and deadline_date:
            if deadline_date < start_date:
                raise serializers.ValidationError({
                    "deadline_date": "Deadline cannot be before the start date."
                })

        if completion_date and start_date:
            if completion_date < start_date:
                raise serializers.ValidationError({
                    "completion_date": "Completion date cannot be before the start date."
                })

        # DUPLICATE TASK VALIDATION

        if title and project and assigned_to:

            existing_task = ProjectTask.objects.filter(
                title__iexact=title.strip(),
                project=project,
                assigned_to=assigned_to
            )

            if self.instance:
                existing_task = existing_task.exclude(
                    id=self.instance.id
                )

            if existing_task.exists():
                raise serializers.ValidationError({
                    "title": (
                        "This task is already created for this developer "
                        "in this project."
                    )
                })

        # TEAM LEADER VALIDATION
        if role == "teamleader":

            if not assigned_to:
                raise serializers.ValidationError({
                    "assigned_to": "Please select a developer."
                })

            is_assigned = ProjectMapping.objects.filter(
                project=project,
                assign_to=user,
                developers=assigned_to
            ).exists()

            if not is_assigned:
                raise serializers.ValidationError({
                    "assigned_to": (
                        "You can assign tasks only to developers "
                        "assigned by you for this project."
                    )
                })

        # DUPLICATE TASK VALIDATION
        if title and project and assigned_to:

            existing_task = ProjectTask.objects.filter(
                title__iexact=title.strip(),
                project=project,
                assigned_to=assigned_to
            )

            # Exclude current task during PUT/PATCH
            if self.instance:
                existing_task = existing_task.exclude(
                    id=self.instance.id
                )

            if existing_task.exists():
                raise serializers.ValidationError({
                    "title": (
                        "This task is already created for this developer "
                        "in this project."
                    )
                })

        return attrs
    
    def to_representation(self, instance):

        data = super().to_representation(instance)

        # Add email to user details
        user_fields = [
            "assigned_to",
            "assigned_by",
            "created_by",
            "updated_by"
        ]

        for field in user_fields:

            user = getattr(instance, field, None)

            if user and data.get(field):
                data[field]["email"] = user.email

        # Custom status representation
        data["status"] = {
            "id": instance.status.id,
            "name": instance.status.name
        }

        return data


    class Meta:
        model = ProjectTask

        fields = [
            "id",
            "title",
            "project",
            "assigned_to",
            "assigned_by",
            "start_date",
            "completion_date",
            "deadline_date",
            "status",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at"
        ]

        read_only_fields = [
            "id",
            "assigned_by",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at"
        ]


class ProjectTaskDetailsSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProjectTask

        fields = [
            "id",
            "title",
            "start_date",
            "completion_date",
            "deadline_date",
            "status"
        ]

    def to_representation(self, instance):

        data = super().to_representation(instance)

        data["status"] = {
            "id": instance.status.id,
            "name": instance.status.name
        }

        return data


class ProjectTaskDetailsSerializer(serializers.ModelSerializer):

    class Meta:
        model = ProjectTask
        fields = [
            "id",
            "title",
            "start_date",
            "completion_date",
            "deadline_date",
            "status"
        ]

    def to_representation(self, instance):

        data = super().to_representation(instance)

        data["status"] = {
            "id": instance.status.id if instance.status else None,
            "name": instance.status.name if instance.status else None
        }

        return data


class NestedProjectTaskField(serializers.PrimaryKeyRelatedField):

    def to_representation(self, value):
        task = ProjectTask.objects.get(pk=value.pk)
        return ProjectTaskDetailsSerializer(task).data
    


class ProjectTaskCommentSerializer(serializers.ModelSerializer):

    comment = StrictStringField()

    commented_by = AssignedUserDetailsSerializer(read_only=True),


    project_task = NestedProjectTaskField(
        queryset=ProjectTask.objects.all(),
        required=False
    )

    project = NestedProjectField(
        queryset=Project.objects.all(),
        required=False
    )

    def validate(self, attrs):
        task = attrs.get(
            "project_task",
            getattr(self.instance, "project_task", None)
        )

        project = attrs.get(
            "project",
            getattr(self.instance, "project", None)
        )

        if task and project and task.project_id != project.id:
            raise serializers.ValidationError(
                "The selected project does not belong to this task."
            )

        return attrs

    class Meta:
        model = ProjectTaskcomment

        fields = [
            "id",
            "commented_by",
            "comment",
            "created_at",
            "updated_at",
            "project_task",
            "project",
        ]

        read_only_fields = [
            "id",
            "commented_by",
            "created_at",
            "updated_at"
        ]


class SendOTPSerializer(serializers.Serializer):

    email = serializers.EmailField(
        required=True,
        allow_blank=False,
    )

    def validate_email(self, value):
        value = value.strip().lower()

        if not User.objects.filter(
            email__iexact=value,
            status="Active",
        ).exists():
            raise serializers.ValidationError(
                "No active user found with this email."
            )

        return value

from django.contrib.auth import get_user_model
from rest_framework import serializers

User = get_user_model()


class UserDetailSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "first_name",
            "last_name",
            "email",
        ]
class ClientRelatedField(serializers.RelatedField):
    def to_internal_value(self, value):
        if isinstance(value, int) or (
            isinstance(value, str) and value.isdigit()
        ):
            client = Client.objects.filter(pk=int(value)).first()
        elif isinstance(value, str) and "@" in value:
            client = Client.objects.filter(
                email__iexact=value.strip()
            ).first()
        elif isinstance(value, str):
            parts = value.strip().split(maxsplit=1)

            if len(parts) == 2:
                client = Client.objects.filter(
                    fname__iexact=parts[0],
                    lname__iexact=parts[1],
                ).first()
            else:
                matches = Client.objects.filter(
                    fname__iexact=value.strip()
                )
                if matches.count() > 1:
                    raise serializers.ValidationError(
                        "Multiple clients match this name. Use the client ID or email."
                    )
                client = matches.first()
        else:
            client = None

        if client is None:
            raise serializers.ValidationError(
                "Client not found. Provide a valid ID, email, or name."
            )

        return client

    def to_representation(self, client):
        return {
            "id": client.id,
            "first_name": client.fname,
            "last_name": client.lname,
            "email": client.email,
        }


class ManagerRelatedField(serializers.RelatedField):
    def to_internal_value(self, value):
        if isinstance(value, int) or (
            isinstance(value, str) and value.isdigit()
        ):
            manager = User.objects.filter(pk=int(value)).first()
        elif isinstance(value, str) and "@" in value:
            manager = User.objects.filter(
                email__iexact=value.strip()
            ).first()
        elif isinstance(value, str):
            value = value.strip()
            matches = User.objects.filter(
                username__iexact=value
            )

            if not matches.exists():
                parts = value.split(maxsplit=1)
                if len(parts) == 2:
                    matches = User.objects.filter(
                        first_name__iexact=parts[0],
                        last_name__iexact=parts[1],
                    )
                else:
                    matches = User.objects.filter(
                        first_name__iexact=value
                    )

            if matches.count() > 1:
                raise serializers.ValidationError(
                    "Multiple users match this name. Use the manager ID or email."
                )

            manager = matches.first()
        else:
            manager = None

        if manager is None:
            raise serializers.ValidationError(
                "Manager not found. Provide a valid ID, email, username, or name."
            )

        return manager

    def to_representation(self, manager):
        return {
            "id": manager.id,
            "username": manager.username,
            "first_name": manager.first_name,
            "last_name": manager.last_name,
            "email": manager.email,
            "role": manager.profiles.name if manager.profiles else None,
        }



class ProjectAttachementSerializer(serializers.ModelSerializer):

    file = serializers.SerializerMethodField()

    class Meta:
        model = ProjectAttachement
        fields = [
            "id",
            "file",
            "uploaded_by",
            "uploaded_at",
        ]

    def get_file(self, obj):
        if not obj.file:
            return None

        request = self.context.get("request")

        if request:
            return request.build_absolute_uri(obj.file.url)

        return obj.file.url

        


class ProjectSerializer(serializers.ModelSerializer):
    title = StrictStringField()
    description = StrictStringField()

    client = ClientRelatedField(
        queryset=Client.objects.all(),
        required=False,
        allow_null=True,
    )

    manager = ManagerRelatedField(
        queryset=User.objects.all(),
        required=True,
        allow_null=False
    )

    created_by = AssignedUserDetailsSerializer(read_only=True)
    updated_by = UserDetailSerializer(read_only=True)

    attachments = serializers.ListField(
        child=serializers.FileField(),
        write_only=True,
        required=False,
    )

    class Meta:
        model = Project
        fields = "__all__"

    def validate_title(self, value):
        value = value.strip()

        existing_project = Project.objects.filter(
            title__iexact=value
        )

        if self.instance:
            existing_project = existing_project.exclude(
                id=self.instance.id
            )

        if existing_project.exists():
            raise serializers.ValidationError(
                "A project with this title already exists."
            )

        return value

    def validate_type(self, value):
        from .models import ProjectType

        value = str(value).strip()

        if not value:
            raise serializers.ValidationError(
                "Project type cannot be empty."
            )

        # If ID is provided
        if value.isdigit():
            project_type = ProjectType.objects.filter(
                id=int(value)
            ).first()

            if not project_type:
                raise serializers.ValidationError(
                    "Invalid project type ID."
                )

            if not project_type.is_active:
                raise serializers.ValidationError(
                    "This project type is inactive."
                )

            return project_type.name

        # If name is provided
        project_type = ProjectType.objects.filter(
            name__iexact=value
        ).first()

        if project_type:
            if not project_type.is_active:
                raise serializers.ValidationError(
                    "This project type is inactive."
                )

            return project_type.name

        # Create new type if it does not exist
        project_type = ProjectType.objects.create(
            name=value,
            is_active=True
        )

        return project_type.name
    def validate_status(self, value):
        from .models import ProjectStatus

        value = str(value).strip()

        if not value:
            raise serializers.ValidationError(
                "Project status cannot be empty."
            )

        # If ID is provided
        if value.isdigit():
            project_status = ProjectStatus.objects.filter(
                id=int(value)
            ).first()

            if not project_status:
                raise serializers.ValidationError(
                    "Invalid project status ID."
                )

            if not project_status.is_active:
                raise serializers.ValidationError(
                    "This project status is inactive."
                )

            return project_status.name

        # If name is provided
        project_status = ProjectStatus.objects.filter(
            name__iexact=value
        ).first()

        if project_status:
            if not project_status.is_active:
                raise serializers.ValidationError(
                    "This project status is inactive."
                )

            return project_status.name

        # Create new status if it does not exist
        project_status = ProjectStatus.objects.create(
            name=value,
            is_active=True
        )

        return project_status.name

    def create(self, validated_data):
        # Get uploaded files
        attachments = validated_data.pop("attachments", [])

        # Get request from serializer context
        request = self.context.get("request")

        if request:
            attachments = (
                request.FILES.getlist("attachments") or attachments
            )

            # Automatically set created_by
            validated_data["created_by"] = request.user

            # Keep updated_by empty during creation
            validated_data["updated_by"] = None

        # Create project
        project = Project.objects.create(**validated_data)

        # Save attachments
        for uploaded_file in attachments:
            ProjectAttachement.objects.create(
                project=project,
                file=uploaded_file,
                uploaded_by=request.user if request else None
            )

        return project

    def update(self, instance, validated_data):
        request = self.context.get("request")

        # Get attachment ID to delete
        attachment_id = (
            request.data.get("attachments_id") if request else None
        )

        # Get newly uploaded files
        files = validated_data.pop("attachments", [])

        if request:
            files = files or request.FILES.getlist("attachments")

        # Delete selected attachment
        if attachment_id:
            try:
                attachment = instance.attachments.get(
                    id=attachment_id
                )
            except ProjectAttachement.DoesNotExist:
                raise serializers.ValidationError({
                    "attachments_id":
                    "Attachment not found in this project."
                })

            attachment.file.delete(save=False)
            attachment.delete()

        # Update project fields
        for field, value in validated_data.items():
            setattr(instance, field, value)

        # Automatically set updated_by
        if request:
            instance.updated_by = request.user

        instance.save()

        # Save newly uploaded attachments
        for uploaded_file in files:
            ProjectAttachement.objects.create(
                project=instance,
                file=uploaded_file,
                uploaded_by=request.user if request else None,
            )

        return instance

    def to_representation(self, instance):

        data = super().to_representation(instance)

        data["attachments"] = ProjectAttachementSerializer(
            instance.attachments.all(),
            many=True,
            context=self.context,
        ).data

        project_type = ProjectType.objects.filter(
            name__iexact=instance.type
        ).first()

        project_status = ProjectStatus.objects.filter(
            name__iexact=instance.status
        ).first()

        data["type"] = {
            "id": project_type.id if project_type else None,
            "name": instance.type
        }

        data["status"] = {
            "id": project_status.id if project_status else None,
            "name": instance.status
        }

        return data
    def validate_manager(self, value):

        if value.status != "Active":
            raise serializers.ValidationError(
                "Cannot assign an inactive or soft-deleted user."
            )

        if value.profiles is None:
            raise serializers.ValidationError(
                "This user has no assigned role."
            )

        allowed_profiles = [
            "manager",
        ]

        if value.profiles.name.strip().lower() not in allowed_profiles:
            raise serializers.ValidationError(
                "Projects can only be assigned to users with Manager profiles."
            )

        return value

class ProjectDetailsSerializer(serializers.ModelSerializer):
    

    class Meta:
        model = Project
        fields = [
            "id",
            "title",
            "status",
           
        ]

    def get_client_name(self, obj):
        return f"{obj.client.fname} {obj.client.lname}"

    def get_manager_name(self, obj):
        return f"{obj.manager.first_name} {obj.manager.last_name}"

class ProjectNestedField(serializers.PrimaryKeyRelatedField):

    def use_pk_only_optimization(self):
        return False

    def to_representation(self, value):
        return ProjectSerializer(value).data

class ProjectMappingSerializer(serializers.ModelSerializer):

    project = ProjectNestedField(
        queryset=Project.objects.all()
    )


    # Manager assigns Team Leaders
    assign_to = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=User.objects.filter(
            profiles__name__iexact="teamleader",
            status="Active"
        ),
        required=False
    )

    # Team Leader assigns Developers
    developers = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=User.objects.filter(
            profiles__name__iexact="developer",
            status="Active"
        ),
        required=False
    )

    class Meta:
        model = ProjectMapping
        fields = [
            "id",
            "project",
            "assign_to",
            "developers",
            "created_at",
            "updated_at"
        ]
        read_only_fields = ["id", "created_at", "updated_at"]

    def validate(self, attrs):

        request = self.context.get("request")

        if not request:
            raise serializers.ValidationError(
                "Request context is missing."
            )

        user = request.user
        profile = getattr(user, "profiles", None)

        if not profile:
            raise serializers.ValidationError(
                "User profile not found."
            )

        role = profile.name.strip().lower()

        # MANAGER: assign_to is required
        if role == "manager":

            if not attrs.get("assign_to"):
                raise serializers.ValidationError({
                    "assign_to": "Please provide at least one Team Leader ID."
                })

        # TEAM LEADER: developers is required
        elif role == "teamleader":

            if not attrs.get("developers"):
                raise serializers.ValidationError({
                    "developers": "Please provide at least one Developer ID."
                })

        else:
            raise serializers.ValidationError(
                "You do not have permission to manage project mappings."
            )

    # Keep your remaining existing validation below this point.

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Project is optional during PUT/PATCH updates
        if self.instance is not None:
            self.fields["project"].required = False

    def to_representation(self, instance):

        data = super().to_representation(instance)

        data["assign_to"] = [
            {
                "id": user.id,
                "username": user.username,
                "first_name": user.first_name,
                "last_name": user.last_name,
                "email": user.email,
                "role": user.profiles.name if user.profiles else None
            }
            for user in instance.assign_to.all()
        ]
        data["developers"] = [
                    {
                        "id": user.id,
                        "username": user.username,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        "email": user.email,
                        "role": user.profiles.name if user.profiles else None
                    }
                    for user in instance.developers.all()
                ]

        return data

    
    
    
    def validate(self, attrs):

        request = self.context.get("request")

        if not request:
            raise serializers.ValidationError(
                "Request context is missing."
            )

        user = request.user
        profile = getattr(user, "profiles", None)

        if profile is None:
            raise serializers.ValidationError(
                "User profile not found."
            )

        user_role = profile.name.strip().lower()

        project = attrs.get(
            "project",
            self.instance.project if self.instance else None
        )

        if user_role in ["superadmin", "admin"]:
            if project is None:
                raise serializers.ValidationError({
                    "project": "Project is required."
                })

            if (
                self.instance is None
                and not attrs.get("assign_to")
                and not attrs.get("developers")
            ):
                raise serializers.ValidationError({
                    "members": (
                        "Provide at least one Team Leader or Developer."
                    )
                })

            existing_mapping = ProjectMapping.objects.filter(
                project=project
            )
            if self.instance:
                existing_mapping = existing_mapping.exclude(
                    pk=self.instance.pk
                )
            if existing_mapping.exists():
                raise serializers.ValidationError({
                    "project": "A mapping already exists for this project."
                })

            return attrs

        # MANAGER VALIDATION
        if user_role == "manager":

            if not attrs.get("assign_to"):
                raise serializers.ValidationError({
                    "assign_to": "Please provide at least one Team Leader ID."
                })

            if "developers" in attrs:
                raise serializers.ValidationError({
                    "developers": "Only Team Leaders can assign Developers."
                })

            if not project:
                raise serializers.ValidationError({
                    "project": "Project is required."
                })

            if project.manager != user:
                raise serializers.ValidationError({
                    "project": "You can only assign team leaders to your own projects."
                })

            team_leaders = attrs["assign_to"]

            for team_leader in team_leaders:

                existing_mapping = ProjectMapping.objects.filter(
                    project=project,
                    assign_to=team_leader
                )

                if self.instance:
                    existing_mapping = existing_mapping.exclude(
                        id=self.instance.id
                    )

                if existing_mapping.exists():
                    raise serializers.ValidationError({
                        "assign_to": (
                            f"Team Leader with ID {team_leader.id} "
                            "is already assigned to this project."
                        )
                    })

        # TEAM LEADER VALIDATION
        elif user_role == "teamleader":

            if not attrs.get("developers"):
                raise serializers.ValidationError({
                    "developers": "Please provide at least one Developer ID."
                })

            if "assign_to" in attrs:
                raise serializers.ValidationError({
                    "assign_to": "Only Managers can assign Team Leaders."
                })

            if not self.instance:
                raise serializers.ValidationError(
                    "Project mapping must be created by a Manager first."
                )

            # Check Team Leader owns this mapping
            if not self.instance.assign_to.filter(id=user.id).exists():
                raise serializers.ValidationError({
                    "project": "This project is not assigned to you."
                })

            # Team Leader cannot change the project
            if "project" in attrs and attrs["project"].id != self.instance.project_id:
                raise serializers.ValidationError({
                    "project": "You cannot change the project assigned to you."
                })

            requested_developers = attrs["developers"]

            requested_developer_ids = {
                developer.id for developer in requested_developers
            }

            # Check duplicates in current mapping
            existing_developer_ids = set(
                self.instance.developers.values_list("id", flat=True)
            )

            already_assigned = (
                existing_developer_ids & requested_developer_ids
            )

            if already_assigned:
                raise serializers.ValidationError({
                    "developers": (
                        f"Developer ID(s) {sorted(already_assigned)} "
                        "already assigned to you for this project."
                    )
                })

            # Check assignment by another Team Leader
            other_mappings = ProjectMapping.objects.filter(
                project=self.instance.project,
                developers__in=requested_developers
            ).exclude(
                id=self.instance.id
            ).distinct()

            if other_mappings.exists():

                assigned_developer_ids = set(
                    other_mappings.values_list(
                        "developers__id",
                        flat=True
                    )
                )

                conflicting_ids = (
                    requested_developer_ids & assigned_developer_ids
                )

                raise serializers.ValidationError({
                    "developers": (
                        f"Developer ID(s) {sorted(conflicting_ids)} "
                        "are already assigned to another Team Leader "
                        "for this project."
                    )
                })

        else:
            raise serializers.ValidationError(
                "You do not have permission to manage project mappings."
            )

        return attrs



class ProjectSubTaskSerializer(serializers.ModelSerializer):

    # Accept IDs in POST, return complete details in response
    project_task = serializers.PrimaryKeyRelatedField(
        queryset=ProjectTask.objects.filter(is_deleted=False)
    )

    assigned_to = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(
            profiles__name__iexact="developer",
            status="Active"
        ),
        allow_null=True
    )

    status = serializers.PrimaryKeyRelatedField(
        queryset=ProjectTaskStatus.objects.filter(is_active=True)
    )

    # User details
    assigned_by = AssignedUserDetailsSerializer(read_only=True)
    created_by = AssignedUserDetailsSerializer(read_only=True)
    updated_by = AssignedUserDetailsSerializer(read_only=True)

    class Meta:
        model = ProjectSubTask

        fields = [
            "id",
            "title",
            "description",
            "project_task",
            "assigned_by",
            "assigned_to",
            "status",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at"
        ]

        read_only_fields = [
            "id",
            "assigned_by",
            "created_by",
            "updated_by",
            "created_at",
            "updated_at"
        ]

    def validate(self, attrs):

        request = self.context.get("request")

        if not request:
            raise serializers.ValidationError(
                "Request context is missing."
            )

        user = request.user

        profile = getattr(user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""

        # GET VALUES FOR POST, PUT AND PATCH
        project_task = attrs.get(
            "project_task",
            self.instance.project_task if self.instance else None
        )

        assigned_to = attrs.get(
            "assigned_to",
            self.instance.assigned_to if self.instance else None
        )

        title = attrs.get(
            "title",
            self.instance.title if self.instance else None
        )

        if project_task is None:
            raise serializers.ValidationError({
                "project_task": "Project task is required."
            })

        project = project_task.project

        # MANAGER VALIDATION
        if role == "manager":

            if project.manager_id != user.id:
                raise serializers.ValidationError({
                    "project_task": (
                        "You can create and manage subtasks only "
                        "in your own projects."
                    )
                })

            # Developer must belong to this project
            if assigned_to and not ProjectMapping.objects.filter(
                project=project,
                developers=assigned_to
            ).exists():
                raise serializers.ValidationError({
                    "assigned_to": (
                        "This developer is not assigned to this project."
                    )
                })

        # TEAM LEADER VALIDATION
        elif role == "teamleader":

            # Team Leader must be assigned to this project
            mapping = ProjectMapping.objects.filter(
                project=project,
                assign_to=user
            ).first()

            if not mapping:
                raise serializers.ValidationError({
                    "project_task": (
                        "You are not assigned to this project."
                    )
                })

            # Developer must belong to this Team Leader's mapping
            if assigned_to and not mapping.developers.filter(
                id=assigned_to.id
            ).exists():
                raise serializers.ValidationError({
                    "assigned_to": (
                        "This developer is not assigned to you "
                        "for this project."
                    )
                })

        # ADMIN AND SUPERADMIN
        elif role not in ["admin", "superadmin"]:

            raise serializers.ValidationError({
                "message": "You do not have permission to create subtasks."
            })

        # PREVENT SELF ASSIGNMENT
        if assigned_to and assigned_to.id == user.id:
            raise serializers.ValidationError({
                "assigned_to": "You cannot assign a subtask to yourself."
            })

        # DUPLICATE SUBTASK VALIDATION
        if title and assigned_to:

            existing_subtask = ProjectSubTask.objects.filter(
                title__iexact=title.strip(),
                project_task=project_task,
                assigned_to=assigned_to,
                is_deleted=False
            )

            # Exclude current subtask during PUT/PATCH
            if self.instance:
                existing_subtask = existing_subtask.exclude(
                    id=self.instance.id
                )

            if existing_subtask.exists():
                raise serializers.ValidationError({
                    "assigned_to": (
                        "This developer is already assigned to this "
                        "subtask."
                    )
                })

        return attrs

    def to_representation(self, instance):

        data = super().to_representation(instance)

        # Parent task details
        data["project_task"] = ProjectTaskDetailsSerializer(
            instance.project_task
        ).data

        # Assigned developer details
        data["assigned_to"] = (
            AssignedUserDetailsSerializer(instance.assigned_to).data
            if instance.assigned_to else None
        )

        # Status details
        data["status"] = {
            "id": instance.status.id,
            "name": instance.status.name
        }

        return data

from django.contrib.auth.models import Permission
from rest_framework import serializers


class ProfilePermissionSerializer(serializers.Serializer):

    permissions = serializers.ListField(
        child=serializers.CharField(
            allow_blank=False,
            trim_whitespace=True
        ),
        required=True,
        allow_empty=True,
        error_messages={
            "required": "Please provide permissions.",
            "not_a_list": "Permissions must be a list."
        }
    )

    def validate_permissions(self, value):

        if len(value) != len(set(value)):
            raise serializers.ValidationError(
                "Duplicate permissions are not allowed."
            )

        permission_objects = []

        for codename in value:

            permission = Permission.objects.filter(
                codename=codename,
                content_type__app_label="users"
            ).first()

            if not permission:
                raise serializers.ValidationError(
                    f"Permission '{codename}' does not exist."
                )

            permission_objects.append(permission)

        return permission_objects