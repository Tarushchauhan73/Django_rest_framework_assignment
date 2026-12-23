
import profile
from typing import Self
from django.contrib.postgres import search
from django.db import IntegrityError, transaction
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.db.migrations import serializer
from django.utils import timezone
from django.http import request
from django.test import client
from rest_framework.parsers import JSONParser, MultiPartParser, FormParser
import json
from django.utils import  timezone
from django.db.models import Q
from django.views.generic import ListView
from rest_framework import generics, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.exceptions import NotFound
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.renderers import JSONRenderer
from config import settings
from django.contrib.auth.models import Permission
from .models import (
    Project,
    ProjectAttachement,
    ProjectMapping,
    ProjectStatus,
    ProjectSubTask,
    ProjectTask,
    ProjectTaskStatus,
    ProjectTaskcomment,
    ProjectType,
    UsersCommunication,
)
from .serializers import OldClientSerializer, ProfilePermissionSerializer, ProjectAttachementSerializer, ProjectMappingSerializer, ProjectStatusSerializer, ProjectSubTaskSerializer, ProjectTaskCommentSerializer, ProjectTaskSerializer, ProjectTaskStatusSerializer, ProjectTypeSerializer
from .models import Client, Project, Profile
from .serializers import (
    UserSerializer,
    ClientSerializer,
    ProjectSerializer,
    SendOTPSerializer,
    ProfileSerializer,
)
from .emails_ytils import send_welcome_email, send_otp_email
from .utils import (
    generate_otp,
    verify_otp,
    clear_otp,
    check_otp_request_limit,
)
from .utils import send_project_notifications

User = get_user_model()



# USER LIST AND CREATE
# GET  /api/users/
# POST /api/users/

from rest_framework.exceptions import PermissionDenied


def check_delete_permission(request):

    profile = getattr(request.user, "profiles", None)

    if profile is None:
        raise PermissionDenied("User profile not found.")

    user_role = profile.name.strip().lower()

    if user_role not in ["superadmin", "admin"]:
        raise PermissionDenied(
            "You do not have permission to delete data. "
            "Only superadmin and admin can delete data."
        )

class ProjectTypeListCreateAPIView(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        project_types = ProjectType.objects.filter(is_active=True)

        serializer = ProjectTypeSerializer(
            project_types,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def post(self, request):
        serializer = ProjectTypeSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )
class ProjectTypeDetailAPIView(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        if not str(pk).isdigit():
            return Response(
                {"message": "Invalid project type ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        project_type = ProjectType.objects.filter(
            id=pk,
            is_active=True
        ).first()

        if not project_type:
            return Response(
                {"message": "No project type found with this ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ProjectTypeSerializer(project_type)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def delete(self, request, pk):

        if not str(pk).isdigit():
            return Response(
                {"message": "Invalid project type ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        project_type = ProjectType.objects.filter(
            id=pk,
            is_active=True
        ).first()

        if not project_type:
            return Response(
                {"message": "No project type found with this ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        if project_type.is_default:
            return Response(
                {"message": "Default project type cannot be deleted."},
                status=status.HTTP_400_BAD_REQUEST
            )

        project_type.is_active = False
        project_type.save(update_fields=["is_active"])

        return Response(
            {"message": "Project type deleted successfully."},
            status=status.HTTP_200_OK
        )

class ProjectStatusListCreateAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        project_statuses = ProjectStatus.objects.filter(is_active=True)

        serializer = ProjectStatusSerializer(
            project_statuses,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def post(self, request):
        serializer = ProjectStatusSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

class ProjectStatusDetailAPIView(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        if not str(pk).isdigit():
            return Response(
                {"message": "Invalid project status ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        project_status = ProjectStatus.objects.filter(
            id=pk,
            is_active=True
        ).first()

        if not project_status:
            return Response(
                {"message": "No project status found with this ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ProjectStatusSerializer(project_status)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def delete(self, request, pk):

        if not str(pk).isdigit():
            return Response(
                {"message": "Invalid project status ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        project_status = ProjectStatus.objects.filter(
            id=pk,
            is_active=True
        ).first()

        if not project_status:
            return Response(
                {"message": "No project status found with this ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        if project_status.is_default:
            return Response(
                {"message": "Default project status cannot be deleted."},
                status=status.HTTP_400_BAD_REQUEST
            )

        project_status.is_active = False
        project_status.save(update_fields=["is_active"])

        return Response(
            {"message": "Project status deleted successfully."},
            status=status.HTTP_200_OK
        )

class ProjectTaskStatusListCreateAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        project_task_statuses = ProjectTaskStatus.objects.filter(is_active=True)

        serializer = ProjectTaskStatusSerializer(
            project_task_statuses,
            many=True
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def post(self, request):
        serializer = ProjectTaskStatusSerializer(data=request.data)

        if serializer.is_valid():
            serializer.save()

            return Response(
                serializer.data,
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

class ProjectTaskStatusDetailAPIView(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request, pk):

        if not str(pk).isdigit():
            return Response(
                {"message": "Invalid project task status ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        task_status = ProjectTaskStatus.objects.filter(
            id=pk,
            is_active=True
        ).first()

        if not task_status:
            return Response(
                {"message": "No project task status found with this ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ProjectTaskStatusSerializer(task_status)

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    def delete(self, request, pk):

        if not str(pk).isdigit():
            return Response(
                {"message": "Invalid project task status ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        task_status = ProjectTaskStatus.objects.filter(
            id=pk,
            is_active=True
        ).first()

        if not task_status:
            return Response(
                {"message": "No project task status found with this ID."},
                status=status.HTTP_404_NOT_FOUND
            )

        if task_status.is_default:
            return Response(
                {"message": "Default project task status cannot be deleted."},
                status=status.HTTP_400_BAD_REQUEST
            )

        task_status.is_active = False
        task_status.save(update_fields=["is_active"])

        return Response(
            {"message": "Project task status deleted successfully."},
            status=status.HTTP_200_OK
        )
    
def has_profile_permission(user, codename, app_label="users"):

    profile = getattr(user, "profiles", None)

    if not profile or not profile.is_active:
        return False

    # Superadmin has unrestricted access
    if profile.name.strip().lower() == "superadmin":
        return True

    return profile.permissions.filter(
        codename=codename,
        content_type__app_label=app_label
    ).exists()


class UserListCreateView(APIView):

    permission_classes = [IsAuthenticated]

    # GET ALL USERS
    def get(self, request):

        # DYNAMIC PERMISSION CHECK
        if not has_profile_permission(request.user, "view_user"):
            return Response(
                {
                    "message": "You do not have permission to view users."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # LOGIN-BASED DATA ACCESS
        profile = getattr(request.user, "profiles", None)
        user_role = profile.name.strip().lower() if profile else ""

        if user_role == "superadmin":

            users = User.objects.filter(
                is_deleted=False
            )

        elif user_role == "admin":

            users = User.objects.filter(
                Q(created_by=request.user) |
                Q(id=request.user.id),
                is_deleted=False
            )

        else:

            users = User.objects.filter(
                id=request.user.id,
                is_deleted=False
            )

        # CLIENT FILTER
        is_client = request.query_params.get("is_client")

        if is_client is not None:

            if is_client.lower() == "true":

                users = users.filter(
                    profiles__name__iexact="client"
                )

            elif is_client.lower() == "false":

                users = users.exclude(
                    profiles__name__iexact="client"
                )

        # GENERAL SEARCH
        search = request.query_params.get("search", "").strip()

        if search.lower() == "inactive":

            users = users.filter(
                status__iexact="Inactive"
            )

        elif search.lower() == "active":

            users = users.filter(
                status__iexact="Active"
            )

        else:

            users = users.filter(status="Active")

            if search:

                users = users.filter(
                    Q(username__icontains=search) |
                    Q(first_name__icontains=search) |
                    Q(last_name__icontains=search) |
                    Q(email__icontains=search) |
                    Q(communications__email__icontains=search) |
                    Q(nationality__icontains=search) |
                    Q(profiles__name__icontains=search)
                )

        # PROFILE ID FILTER
        profile_id = request.query_params.get("profile_id")

        if profile_id:

            users = users.filter(
                profiles_id=profile_id
            )

        # ROLE FILTER
        role = request.query_params.get("role")

        if role:

            users = users.filter(
                profiles__name__iexact=role.strip()
            )

        # FIRST NAME FILTER
        first_name = request.query_params.get("first_name")

        if first_name:

            users = users.filter(
                first_name__icontains=first_name
            )

        # LAST NAME FILTER
        last_name = request.query_params.get("last_name")

        if last_name:

            users = users.filter(
                last_name__icontains=last_name
            )

        # EMAIL FILTER
        email = request.query_params.get("email")

        if email:

            users = users.filter(
                Q(email__icontains=email) |
                Q(communications__email__icontains=email)
            )

        # PHONE FILTER
        phone = request.query_params.get("phone")

        if phone:

            users = users.filter(
                phone__icontains=phone
            )

        # NATIONALITY FILTER
        nationality = request.query_params.get("nationality")

        if nationality:

            users = users.filter(
                nationality__icontains=nationality
            )

        # GENDER FILTER
        gender = request.query_params.get("gender")

        if gender:

            users = users.filter(
                gender__iexact=gender
            )

        # ORDERING
        users = users.order_by("id").distinct()

        # PAGINATION
        paginator = PageNumberPagination()
        paginator.page_size = 100

        page = paginator.paginate_queryset(
            users,
            request,
            view=self
        )

        serializer = UserSerializer(
            page,
            many=True,
            context={"request": request}
        )

        return paginator.get_paginated_response(
            serializer.data
        )

    # CREATE USER
    def post(self, request):

        # DYNAMIC PERMISSION CHECK
        if not has_profile_permission(request.user, "add_user"):
            return Response(
                {
                    "message": "You do not have permission to create users."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = UserSerializer(
            data=request.data,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        user = serializer.save(
            created_by=request.user,
            updated_by=None
        )

        try:
            send_welcome_email(user)
        except Exception:
            pass

        return Response(
            UserSerializer(
                user,
                context={"request": request}
            ).data,
            status=status.HTTP_201_CREATED
        )
    
class UserDetailView(APIView):

    permission_classes = [IsAuthenticated]

    def get_object(self, pk, allow_admin=False):

        # INVALID URL VALIDATION
        if (
            str(pk).lower() in ["null", "none"]
            or not str(pk).isdigit()
            or int(pk) <= 0
        ):
            raise NotFound({
                "message": "Invalid URL. Please provide a valid user ID."
            })

        profile = getattr(self.request.user, "profiles", None)
        user_role = profile.name.strip().lower() if profile else ""

        # SUPERADMIN CAN ACCESS ALL USERS
        # ADMIN CAN ACCESS ALL USERS WHEN allow_admin=True
        if user_role == "superadmin" or (
            allow_admin and user_role == "admin"
        ):

            user = User.objects.filter(
                pk=pk,
                is_deleted=False
            ).first()

        else:

            user = User.objects.filter(
                pk=pk,
                id=self.request.user.id,
                status="Active",
                is_deleted=False
            ).first()

        if user is None:
            raise NotFound({
                "message": "There is no active user with this ID."
            })

        return user

    # GET USER
    def get(self, request, pk):

        # DYNAMIC PERMISSION CHECK
        if not has_profile_permission(request.user, "view_user"):
            return Response(
                {
                    "message": "You do not have permission to view users."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        user = self.get_object(pk)

        return Response(
            UserSerializer(
                user,
                context={"request": request}
            ).data,
            status=status.HTTP_200_OK
        )

    # PUT USER
    def put(self, request, pk):

        # DYNAMIC PERMISSION CHECK
        if not has_profile_permission(request.user, "change_user"):
            return Response(
                {
                    "message": "You do not have permission to update users."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # CHECK EMPTY REQUEST BODY
        if not request.data:

            user = self.get_object(pk)

            return Response(
                {
                    "message": "There is nothing to update.",
                    **UserSerializer(
                        user,
                        context={"request": request}
                    ).data
                },
                status=status.HTTP_200_OK
            )

        return self.update_user(
            request,
            pk,
            partial=False
        )

    # PATCH USER
    def patch(self, request, pk):

        # CHECK EMPTY REQUEST BODY
        if not request.data:

            if not has_profile_permission(
                request.user,
                "change_user"
            ):
                return Response(
                    {
                        "message": "You do not have permission to update users."
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            user = self.get_object(pk)

            return Response(
                {
                    "message": "There is nothing to update.",
                    **UserSerializer(
                        user,
                        context={"request": request}
                    ).data
                },
                status=status.HTTP_200_OK
            )

        action = str(
            request.data.get("action", "")
        ).strip().lower()

        # OPTION 1: SOFT DELETE
        if action == "delete":

            # DYNAMIC PERMISSION CHECK
            if not has_profile_permission(
                request.user,
                "delete_user"
            ):
                return Response(
                    {
                        "message": "You do not have permission to delete users."
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            profile = getattr(request.user, "profiles", None)

            if profile is None:
                return Response(
                    {
                        "message": "User profile not found."
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            user_role = profile.name.strip().lower()

            user = self.get_object(
                pk,
                allow_admin=True
            )

            # ADMIN RESTRICTIONS
            if user_role == "admin":

                creator_role = self.get_creator_role(user)

                if creator_role == "superadmin":
                    return Response(
                        {
                            "message": (
                                "You do not have permission to delete "
                                "users created by Superadmin."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )

                if user.created_by_id != request.user.pk:
                    return Response(
                        {
                            "message": (
                                "Admin can delete only users created "
                                "by themselves."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )

            user.is_deleted = True
            user.updated_by = request.user

            user.save(
                update_fields=[
                    "is_deleted",
                    "updated_by",
                    "updated_at"
                ]
            )

            return Response(
                {
                    "message": "User deleted successfully."
                },
                status=status.HTTP_200_OK
            )

        # OPTION 2: NORMAL PATCH UPDATE

        # DYNAMIC PERMISSION CHECK
        if not has_profile_permission(
            request.user,
            "change_user"
        ):
            return Response(
                {
                    "message": "You do not have permission to update users."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        user = self.get_object(pk)

        serializer = UserSerializer(
            user,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(
            updated_by=request.user
        )

        return Response(
            {
                "message": (
                    "Password changed successfully."
                    if "password" in request.data
                    else "User updated successfully."
                ),
                **serializer.data
            },
            status=status.HTTP_200_OK
        )

    # HELPER METHOD FOR CREATOR ROLE
    @staticmethod
    def get_creator_role(user):

        creator = getattr(user, "created_by", None)

        if not creator:
            return ""

        profile = getattr(creator, "profiles", None)

        return profile.name.strip().lower() if profile else ""

    # COMMON UPDATE METHOD
    def update_user(self, request, pk, partial):

        profile = getattr(request.user, "profiles", None)
        user_role = profile.name.strip().lower() if profile else ""

        # GET ACTIVE, NON-DELETED USER
        user = User.objects.filter(
            pk=pk,
            status="Active",
            is_deleted=False
        ).first()

        if user is None:
            raise NotFound("User not found.")

        # SUPERADMIN CAN UPDATE ALL FIELDS
        if user_role == "superadmin":
            pass

        # ADMIN PERMISSIONS
        elif user_role == "admin":

            is_own_user = user.id == request.user.id

            is_created_by_admin = (
                user.created_by_id == request.user.id
            )

            creator_role = self.get_creator_role(user)

            # ADMIN CAN UPDATE ONLY STATUS OF SUPERADMIN-CREATED USERS
            if creator_role == "superadmin":

                if set(request.data.keys()) != {"status"}:
                    return Response(
                        {
                            "message": (
                                "Admin can update only the status "
                                "of users created by Superadmin."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )

            # ADMIN CAN FULLY UPDATE OWN-CREATED USERS OR OWN ACCOUNT
            elif not is_own_user and not is_created_by_admin:

                return Response(
                    {
                        "message": (
                            "You do not have permission to update this user."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

        # OTHER ROLES CAN UPDATE ONLY THEMSELVES
        else:

            if user.id != request.user.id:
                return Response(
                    {
                        "message": (
                            "You do not have permission to update this user."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

        serializer = UserSerializer(
            user,
            data=request.data,
            partial=partial,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)

        serializer.save(
            updated_by=request.user
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )


class UserRestoreView(APIView):
    permission_classes = [IsAuthenticated   ]

    def patch(self, request, pk=None):
        # Bulk restore
        if pk is None:
            user_ids = request.data.get("user_ids")

            if not isinstance(user_ids, list) or not user_ids:
                return Response(
                    {"error": "Please provide a non-empty user_ids list."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            users = User.objects.filter(
                pk__in=user_ids,
                status="Inactive"
            )

            restored_users = []

            for user in users:
                user.status = "Active"
                user.save(update_fields=["status"])
                restored_users.append(user)

            return Response(
                {
                    "message": "Users already active or restored successfully.",
                    "restored_count": len(restored_users),
                    "users": UserSerializer(
                        restored_users, many=True
                    ).data
                },
                status=status.HTTP_200_OK
            )

        # Single restore
        user = User.objects.filter(pk=pk).first()

        if not user:
            return Response(
                {"error": "User not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if user.status == "Active":
            return Response(
                {"message": "User is already active."},
                status=status.HTTP_200_OK
            )

        user.status = "Active"
        user.save(update_fields=["status"])

        return Response(
            {
                "message": "User restored successfully.",
                "user": UserSerializer(user).data
            },
            status=status.HTTP_200_OK
        )

  # LOGIN
  




class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):

        email = request.data.get("email")
        password = request.data.get("password")

        if not email or not password:
            return Response(
                {"error": "Email and password are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = email.strip().lower()

        # Find user through primary communication email only
        communication = UsersCommunication.objects.select_related(
            "user", "user__profiles"
        ).filter(
            email__iexact=email,
            is_primary=True,
            user__status="Active",
            user__is_deleted=False,
        ).first()

        if communication is None:
            return Response(
                {"error": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user = communication.user

        # Verify password
        if not user.check_password(password):
            return Response(
                {"error": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        profile = getattr(user, "profiles", None)

        # Superadmin gets all permissions
        if profile and profile.name.strip().lower() == "superadmin":

            profile_permissions = Permission.objects.select_related(
                "content_type"
            ).all().order_by("id")

        else:
            profile_permissions = []

            if profile and profile.is_active:
                profile_permissions = profile.permissions.select_related(
                    "content_type"
                ).all().order_by("id")

        permissions = []

        for permission in profile_permissions:

            parts = permission.codename.split("_", 1)

            permissions.append({
                "id": permission.id,
                "label": permission.name,
                "codename": permission.codename,
                "type": parts[0],
                "model": permission.content_type.model
            })

        # Generate JWT tokens
        refresh = RefreshToken.for_user(user)

        return Response(
            {
                "message": "Login successful.",
                "user_id": user.id,
                "email": communication.email,
                "role": profile.name if profile else None,
                "profile": {
                    "id": profile.id,
                   
                } if profile else None,
                "refresh": str(refresh),
                "access": str(refresh.access_token),
                "permissions": permissions,
            },
            status=status.HTTP_200_OK,
        )


class ProjectTaskListCreateAPIView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        # DYNAMIC VIEW PERMISSION
        if not has_profile_permission(
            request.user, "view_projecttask", "users"
        ):
            return Response(
                {"message": "You do not have permission to view project tasks."},
                status=status.HTTP_403_FORBIDDEN
            )

        # GET TASKS
        tasks = ProjectTask.objects.select_related(
            "project",
            "status",
            "assigned_by",
            "assigned_by__profiles",
            "created_by",
            "created_by__profiles",
            "updated_by",
            "updated_by__profiles",
            "assigned_to",
            "assigned_to__profiles"
        ).all()

        # GET LOGGED-IN USER PROFILE
        profile = getattr(request.user, "profiles", None)

        if profile is None:
            return Response(
                {"error": "User profile not found."},
                status=status.HTTP_403_FORBIDDEN
            )

        user_role = profile.name.strip().lower()

        # ROLE-BASED TASK VISIBILITY

        if user_role in ["superadmin", "admin", "human resource"]:
            pass

        elif user_role == "manager":

            tasks = tasks.filter(
                project__manager=request.user
            )

        elif user_role == "teamleader":

            tasks = tasks.filter(
                Q(created_by=request.user) |
                Q(assigned_to=request.user)
            )

        elif user_role == "developer":

            tasks = tasks.filter(
                assigned_to=request.user
            )

        elif user_role == "client":

            tasks = tasks.filter(
                project__client__email__iexact=request.user.email
            )

        else:
            tasks = tasks.none()

        # IS DELETED FILTER

        is_deleted = request.query_params.get("is_deleted")

        if is_deleted is not None:

            if is_deleted.lower() in ["true", "1"]:
                tasks = tasks.filter(is_deleted=True)

            elif is_deleted.lower() in ["false", "0"]:
                tasks = tasks.filter(is_deleted=False)

        else:
            tasks = tasks.filter(is_deleted=False)

        # TASK ID FILTER

        task_id = request.query_params.get("id")

        if task_id:
            tasks = tasks.filter(id=task_id)

        # TITLE FILTER

        title = request.query_params.get("title")

        if title:
            tasks = tasks.filter(
                title__icontains=title
            )

        # PROJECT ID FILTER

        project_id = request.query_params.get("project_id")

        if project_id:
            tasks = tasks.filter(
                project_id=project_id
            )

        # PROJECT TITLE FILTER

        project_title = request.query_params.get("project_title")

        if project_title:
            tasks = tasks.filter(
                project__title__icontains=project_title
            )

        # ASSIGNED TO FILTER

        assigned_to = request.query_params.get("assigned_to")

        if assigned_to:
            tasks = tasks.filter(
                assigned_to__id=assigned_to
            )

        assigned_to_first_name = request.query_params.get(
            "assigned_to_first_name"
        )

        if assigned_to_first_name:
            tasks = tasks.filter(
                assigned_to__first_name__icontains=assigned_to_first_name
            )

        assigned_to_last_name = request.query_params.get(
            "assigned_to_last_name"
        )

        if assigned_to_last_name:
            tasks = tasks.filter(
                assigned_to__last_name__icontains=assigned_to_last_name
            )

        assigned_to_email = request.query_params.get(
            "assigned_to_email"
        )

        if assigned_to_email:
            tasks = tasks.filter(
                assigned_to__email__icontains=assigned_to_email
            )

        assigned_to_profile = request.query_params.get(
            "assigned_to_profile"
        )

        if assigned_to_profile:
            tasks = tasks.filter(
                assigned_to__profiles__name__icontains=assigned_to_profile
            )

        # ASSIGNED BY FILTER

        assigned_by = request.query_params.get("assigned_by")

        if assigned_by:
            tasks = tasks.filter(
                assigned_by_id=assigned_by
            )

        assigned_by_first_name = request.query_params.get(
            "assigned_by_first_name"
        )

        if assigned_by_first_name:
            tasks = tasks.filter(
                assigned_by__first_name__icontains=assigned_by_first_name
            )

        assigned_by_last_name = request.query_params.get(
            "assigned_by_last_name"
        )

        if assigned_by_last_name:
            tasks = tasks.filter(
                assigned_by__last_name__icontains=assigned_by_last_name
            )

        assigned_by_email = request.query_params.get(
            "assigned_by_email"
        )

        if assigned_by_email:
            tasks = tasks.filter(
                assigned_by__email__icontains=assigned_by_email
            )

        # DATE FILTERS

        start_date = request.query_params.get("start_date")

        if start_date:
            tasks = tasks.filter(
                start_date=start_date
            )

        completion_date = request.query_params.get(
            "completion_date"
        )

        if completion_date:
            tasks = tasks.filter(
                completion_date=completion_date
            )

        deadline_date = request.query_params.get("deadline_date")

        if deadline_date:
            tasks = tasks.filter(
                deadline_date=deadline_date
            )

        # STATUS FILTER
        # Accept either status ID or status name.

        status_filter = request.query_params.get("status")

        if status_filter:

            if status_filter.isdigit():
                tasks = tasks.filter(
                    status_id=int(status_filter)
                )

            else:
                tasks = tasks.filter(
                    status__name__iexact=status_filter
                )

        # CREATED BY FILTER

        created_by = request.query_params.get("created_by")

        if created_by:
            tasks = tasks.filter(
                created_by_id=created_by
            )

        created_by_first_name = request.query_params.get(
            "created_by_first_name"
        )

        if created_by_first_name:
            tasks = tasks.filter(
                created_by__first_name__icontains=created_by_first_name
            )

        created_by_email = request.query_params.get(
            "created_by_email"
        )

        if created_by_email:
            tasks = tasks.filter(
                created_by__email__icontains=created_by_email
            )

        # UPDATED BY FILTER

        updated_by = request.query_params.get("updated_by")

        if updated_by:
            tasks = tasks.filter(
                updated_by_id=updated_by
            )

        updated_by_first_name = request.query_params.get(
            "updated_by_first_name"
        )

        if updated_by_first_name:
            tasks = tasks.filter(
                updated_by__first_name__icontains=updated_by_first_name
            )

        updated_by_email = request.query_params.get(
            "updated_by_email"
        )

        if updated_by_email:
            tasks = tasks.filter(
                updated_by__email__icontains=updated_by_email
            )

        # CREATED AT FILTER

        created_at = request.query_params.get("created_at")

        if created_at:
            tasks = tasks.filter(
                created_at__date=created_at
            )

        # UPDATED AT FILTER

        updated_at = request.query_params.get("updated_at")

        if updated_at:
            tasks = tasks.filter(
                updated_at__date=updated_at
            )

        # SEARCH FILTER

        search = request.query_params.get("search")

        if search:

            tasks = tasks.filter(
                Q(title__icontains=search) |
                Q(status__name__icontains=search) |
                Q(project__title__icontains=search) |

                Q(assigned_to__first_name__icontains=search) |
                Q(assigned_to__last_name__icontains=search) |
                Q(assigned_to__email__icontains=search) |
                Q(assigned_to__profiles__name__icontains=search) |

                Q(assigned_by__first_name__icontains=search) |
                Q(assigned_by__last_name__icontains=search) |
                Q(assigned_by__email__icontains=search) |

                Q(created_by__first_name__icontains=search) |
                Q(created_by__last_name__icontains=search) |
                Q(created_by__email__icontains=search) |

                Q(updated_by__first_name__icontains=search) |
                Q(updated_by__last_name__icontains=search) |
                Q(updated_by__email__icontains=search)
            )

        # ORDER BY ID

        tasks = tasks.order_by("id").distinct()

        # SERIALIZER

        serializer = ProjectTaskSerializer(
            tasks,
            many=True,
            context={"request": request}
        )

        return Response(
            {
                "count": tasks.count(),
                "results": serializer.data
            },
            status=status.HTTP_200_OK
        )

    # POST: CREATE TASK

    def post(self, request):

        # DYNAMIC CREATE PERMISSION
        if not has_profile_permission(
            request.user, "add_projecttask", "users"
        ):
            return Response(
                {
                    "message": "You do not have permission to create project tasks."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # PROFILES ALLOWED TO CREATE TASKS

        allowed_profiles = [
            "superadmin",
            "admin",
            "manager",
            "teamleader",
            "human resource"
        ]

        profile = getattr(request.user, "profiles", None)

        if profile is None:
            return Response(
                {"error": "User profile not found."},
                status=status.HTTP_403_FORBIDDEN
            )

        user_role = profile.name.strip().lower()

        # CHECK CREATE PERMISSION

        if user_role not in allowed_profiles:
            return Response(
                {
                    "message": "You do not have permission to create project tasks."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        # VALIDATE REQUEST DATA

        serializer = ProjectTaskSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():

            project = serializer.validated_data["project"]

            # CHECK PROJECT ASSIGNMENT FOR TEAM LEADER

            if user_role == "teamleader":

                assigned_project = ProjectMapping.objects.filter(
                    project=project,
                    assign_to=request.user
                ).exists()

                if not assigned_project:
                    return Response(
                        {
                            "message": (
                                "You cannot create tasks for this project "
                                "because it has not been assigned to you."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )

            # CREATE TASK

            task = serializer.save(
                created_by=request.user,
                updated_by=None,
                assigned_by=project.manager
            )

            return Response(
                {
                    "count": 1,
                    "results": [
                        ProjectTaskSerializer(
                            task,
                            context={"request": request}
                        ).data
                    ]
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class ProjectTaskDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, pk, request):

        # Validate task ID
        if str(pk).strip().lower() in ["null", "none", "0", ""]:
            raise NotFound(
                "Invalid task URL. Please provide a valid task ID."
            )

        if not str(pk).isdigit():
            raise NotFound(
                "Invalid task URL. Please provide a valid task ID."
            )

        # Check logged-in user's profile
        profile = getattr(request.user, "profiles", None)

        if profile is None:
            raise PermissionDenied("User profile not found.")

        user_role = profile.name.strip().lower()

        allowed_profiles = [
            "superadmin",
            "admin",
            "manager",
            "teamleader",
        ]

        # Get task
        tasks = ProjectTask.objects.select_related(
            "project",
            "assigned_by",
            "created_by",
            "updated_by"
        ).prefetch_related(
            "assigned_to"
        ).filter(
            is_deleted=False
        )

        # Other profiles can access only their assigned tasks
        if user_role not in allowed_profiles:
            tasks = tasks.filter(
                assigned_to=request.user
            )

        task = tasks.filter(pk=pk).first()

        if task is None:
            raise NotFound("Project task not found.")

        return task

    # GET: View task details
    def get(self, request, pk):

        if not has_profile_permission(
            request.user, "view_projecttask", "users"
        ):
            return Response(
                {"message": "You do not have permission to view project tasks."},
                status=status.HTTP_403_FORBIDDEN
            )

        task = self.get_object(pk, request)

        serializer = ProjectTaskSerializer(
            task,
            context={"request": request}
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # PUT: Update task
    def put(self, request, pk):
        return self.update_task(request, pk, partial=False)

    # PATCH: Soft delete task or remove developer
    def patch(self, request, pk):

        # REMOVE ASSIGNED DEVELOPER
        if "remove" in request.data:

            if request.data.get("remove") is not True or set(request.data) != {
                "remove"
            }:
                return Response(
                    {"message": "Use {\"remove\": true} to unassign the developer."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if not has_profile_permission(
                request.user, "change_projecttask", "users"
            ):
                return Response(
                    {
                        "message": "You do not have permission to update project tasks."
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            return self.remove_task_assignee(request, pk)

        # DYNAMIC DELETE PERMISSION
        if not has_profile_permission(
            request.user, "delete_projecttask", "users"
        ):
            return Response(
                {
                    "message": "You do not have permission to delete project tasks."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        check_delete_permission(request)

        task = self.get_object(pk, request)

        task.is_deleted = True
        task.updated_by = request.user

        task.save(
            update_fields=["is_deleted", "updated_by", "updated_at"]
        )

        return Response(
            {"message": "Task deleted successfully."},
            status=status.HTTP_200_OK
        )

    def remove_task_assignee(self, request, pk):

        profile = getattr(request.user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""

        allowed_roles = ["superadmin", "admin", "manager", "teamleader"]

        if role not in allowed_roles:
            return Response(
                {"message": "You do not have permission to remove task developers."},
                status=status.HTTP_403_FORBIDDEN
            )

        task = self.get_object(pk, request)

        if role == "manager" and task.project.manager_id != request.user.pk:
            return Response(
                {"message": "You can only remove developers from your own projects."},
                status=status.HTTP_403_FORBIDDEN
            )

        if role == "teamleader" and not ProjectMapping.objects.filter(
            project=task.project,
            assign_to=request.user
        ).exists():
            return Response(
                {"message": "This project is not assigned to you."},
                status=status.HTTP_403_FORBIDDEN
            )

        if task.assigned_to_id is None:
            return Response(
                {"message": "This task has no assigned developer to remove."},
                status=status.HTTP_400_BAD_REQUEST
            )

        task.assigned_to = None
        task.updated_by = request.user

        task.save(
            update_fields=["assigned_to", "updated_by", "updated_at"]
        )

        return Response(
            {"message": "Developer removed from task successfully."},
            status=status.HTTP_200_OK
        )

    # UPDATE TASK
    def update_task(self, request, pk, partial=False):

        # DYNAMIC UPDATE PERMISSION
        if not has_profile_permission(
            request.user, "change_projecttask", "users"
        ):
            return Response(
                {
                    "message": "You do not have permission to update project tasks."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        task = self.get_object(pk, request)

        serializer = ProjectTaskSerializer(
            task,
            data=request.data,
            partial=partial,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save(updated_by=request.user)

            return Response(
                {
                    "message": "Task updated successfully.",
                    "task": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )




class ProjectTaskCommentListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    # GET one comment: only its creator can access it
    def get_comment_object(self, pk, request):

        if str(pk).strip().lower() in ["null", "none", "0", ""]:
            raise NotFound(
                "Invalid URL. Please provide a valid comment ID."
            )

        if not str(pk).isdigit():
            raise NotFound(
                "Invalid URL. Please provide a valid comment ID."
            )

        comment = ProjectTaskcomment.objects.select_related(
            "project_task", "project", "commented_by"
        ).filter(
            id=pk,
            commented_by=request.user
        ).first()

        if comment is None:
            raise NotFound("Project task comment not found.")

        return comment

    # GET comments
    def get(self, request, pk=None):

        # Get single comment
        if pk is not None:
            comment = self.get_comment_object(pk, request)

            serializer = ProjectTaskCommentSerializer(
                comment,
                context={"request": request}
            )

            return Response(serializer.data, status=200)

        # Get only logged-in user's comments
        comments = ProjectTaskcomment.objects.select_related(
            "project_task", "project", "commented_by"
        ).filter(
            commented_by=request.user
        )

        # Query parameters
        task_id = request.query_params.get("task_id")
        project_id = request.query_params.get("project_id")
        user_id = request.query_params.get("user_id")
        search = request.query_params.get("search")

        if task_id:
            comments = comments.filter(project_task_id=task_id)

        if project_id:
            comments = comments.filter(project_id=project_id)

        if user_id:
            comments = comments.filter(commented_by_id=user_id)

        if search:
            comments = comments.filter(
                Q(comment__icontains=search) |
                Q(project_task__title__icontains=search) |
                Q(project__title__icontains=search)
            )

        comments = comments.order_by("created_at").distinct()

        serializer = ProjectTaskCommentSerializer(
            comments,
            many=True,
            context={"request": request}
        )

        return Response(
            {
                "count": comments.count(),
                "results": serializer.data
            },
            status=200
        )

    # POST new comment
    
def post(self, request):

    # Check logged-in user's profile
    profile = getattr(request.user, "profiles", None)

    if profile is None:
        return Response(
            {"error": "User profile not found."},
            status=status.HTTP_403_FORBIDDEN
        )

    user_role = profile.name.strip().lower()

    # Only Admin, Superadmin, Manager and Teamleader can create comments
    allowed_profiles = [
        "superadmin",
        "admin",
        "manager",
        "teamleader"
    ]

    if user_role not in allowed_profiles:
        return Response(
            {
                "message": "You do not have permission to create comments."
            },
            status=status.HTTP_403_FORBIDDEN
        )

    project_task_id = request.data.get("project_task_id")

    if not project_task_id or str(project_task_id).strip().lower() in [
        "null", "none", "0", ""
    ]:
        return Response(
            {
                "message": "Invalid project task ID. Please provide a valid ID."
            },
            status=status.HTTP_400_BAD_REQUEST
        )

    project_task = get_object_or_404(
        ProjectTask,
        id=project_task_id
    )

    serializer = ProjectTaskCommentSerializer(
        data=request.data,
        context={"request": request}
    )

    if serializer.is_valid():

        comment = serializer.save(
            commented_by=request.user,
            project_task=project_task,
            project=project_task.project
        )

        return Response(
            {
                "message": "Comment added successfully.",
                "comment": ProjectTaskCommentSerializer(
                    comment,
                    context={"request": request}
                ).data
            },
            status=status.HTTP_201_CREATED
        )

    return Response(
        serializer.errors,
        status=status.HTTP_400_BAD_REQUEST
    )



class ProjectTaskCommentDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    # Only the comment creator can get, update or delete it
    def get_object(self, pk, request):

        comment = ProjectTaskcomment.objects.filter(
            pk=pk,
            commented_by=request.user
        ).first()

        if comment is None:
            raise NotFound("Comment not found.")

        return comment

    def get(self, request, pk):

        comment = self.get_object(pk, request)

        serializer = ProjectTaskCommentSerializer(
            comment,
            context={"request": request}
        )

        return Response(serializer.data, status=200)

    def put(self, request, pk):
        return self.update_comment(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update_comment(request, pk, partial=True)

    def update_comment(self, request, pk, partial):

        comment = self.get_object(pk, request)

        serializer = ProjectTaskCommentSerializer(
            comment,
            data=request.data,
            partial=partial,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "message": "Comment updated successfully.",
                    "comment": serializer.data
                },
                status=200
            )

        return Response(serializer.errors, status=400)

    def delete(self, request, pk):

        comment = self.get_object(pk, request)

        comment.delete()

        return Response(
            {"message": "Comment deleted successfully."},
            status=200
        )



 # SEND EMAIL VERIFICATION OTP
 # POST /api/send-otp/

class SendOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = SendOTPSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]

        user = User.objects.filter(
            email__iexact=email,
            status="Active",
        ).first()

        if user is None:
            raise ValidationError(
                {"email": "Active user not found."}
            )

        # Shared limit: maximum 3 OTP sends per 12-hour window.
        check_otp_request_limit(user)

        otp = generate_otp(
            user,
            User.OTPPurposeChoices.EMAIL_VERIFICATION,
        )
        send_otp_email(user, otp)

        return Response(
            {"message": "Verification OTP sent to your email."},
            status=status.HTTP_200_OK,
        )



 # VERIFY EMAIL OTP
 # POST /api/verify-otp/

class VerifyOTPView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        entered_otp = request.data.get("otp")

        if not email or not entered_otp:
            return Response(
                {"error": "Email and OTP are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(
            email__iexact=email.strip(),
            status="Active",
        ).first()

        if user is None:
            return Response(
                {"error": "Invalid or expired OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        valid = verify_otp(
            user,
            entered_otp,
            User.OTPPurposeChoices.EMAIL_VERIFICATION,
        )

        if not valid:
            return Response(
                {"error": "Invalid or expired OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        clear_otp(user)

        return Response(
            {"message": "Email OTP verified successfully."},
            status=status.HTTP_200_OK,
        )



 # FORGOT PASSWORD: SEND OTP
 # POST /api/forgot-password/

class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")

        if not email:
            return Response(
                {"error": "Email is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(
            email__iexact=email.strip(),
            status="Active",
        ).first()

        
        if user is not None:
            check_otp_request_limit(user)

            otp = generate_otp(
                user,
                User.OTPPurposeChoices.PASSWORD_RESET,
            )
            send_otp_email(user, otp)

        return Response(
            {
                "message": (
                    "If an active account exists, "
                    "a password reset OTP has been sent."
                )
            },
            status=status.HTTP_200_OK,
        )



 # RESET PASSWORD
 # POST /api/reset-password/

class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        email = request.data.get("email")
        entered_otp = request.data.get("otp")
        new_password = request.data.get("new_password")

        if not email or not entered_otp or not new_password:
            return Response(
                {
                    "error": (
                        "Email, OTP, and new_password are required."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if len(new_password) < 8:
            return Response(
                {
                    "error": (
                        "Password must be at least 8 characters long."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = User.objects.filter(
            email__iexact=email.strip(),
            status="Active",
        ).first()

        if user is None:
            return Response(
                {"error": "Invalid or expired OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        valid = verify_otp(
            user,
            entered_otp,
            User.OTPPurposeChoices.PASSWORD_RESET,
        )

        if not valid:
            return Response(
                {"error": "Invalid or expired OTP."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(new_password)
        user.save(update_fields=["password"])
        clear_otp(user)

        return Response(
            {"message": "Password reset successfully."},
            status=status.HTTP_200_OK,
        )



# CLIENT LIST AND CREATE



class ClientListCreateAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):

       
    # Check logged-in user's profile
        profile = getattr(request.user, "profiles", None)

        if profile is None:
            return Response(
                {"message": "User profile not found."},
                status=status.HTTP_403_FORBIDDEN
            )

        user_role = profile.name.strip().lower()

        # Allow only superadmin and client
        if user_role not in ["superadmin", "client"]:
            return Response(
                {"message": "You can only access your own data."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get clients from User model
        clients = User.objects.filter(
            profiles__name__iexact="client"
        )

        # Client can see only their own record
        if user_role == "client":
            clients = clients.filter(
                email__iexact=request.user.email
            )


        # Query parameters
        fname = request.query_params.get("fname")
        lname = request.query_params.get("lname")
        email = request.query_params.get("email")
        contactno = request.query_params.get("contactno")
        country = request.query_params.get("country")
        address = request.query_params.get("address")
        client_status = request.query_params.get("status")
        search = request.query_params.get("search")

        # Filters for User model
        if fname:
            clients = clients.filter(first_name__icontains=fname)

        if lname:
            clients = clients.filter(last_name__icontains=lname)

        if email:
            clients = clients.filter(email__icontains=email)

        if contactno:
            clients = clients.filter(
                communications__kind=UsersCommunication.Kind.PHONE,
                communications__value__icontains=contactno,
            )

        if country:
            clients = clients.filter(country__icontains=country)

        if address:
            clients = clients.filter(
                addresses__address__icontains=address
            )

        if client_status:
            clients = clients.filter(status__iexact=client_status)

        # General search for User model
        if search:
            clients = clients.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(email__icontains=search)
                | Q(
                    communications__kind=UsersCommunication.Kind.PHONE,
                    communications__value__icontains=search,
                )
                | Q(country__icontains=search)
                | Q(addresses__address__icontains=search)
            )

        clients = clients.order_by("id").distinct()

        # Serialize User model clients
        user_client_data = ClientSerializer(
            clients,
            many=True
        ).data

        # Get emails already migrated into User model
        user_client_emails = User.objects.filter(
            profiles__name__iexact="client"
        ).values_list("email", flat=True)

        # Get only old Client records not already migrated
        old_clients = Client.objects.exclude(
            email__in=user_client_emails
        )

        # Filters for old Client model
        if fname:
            old_clients = old_clients.filter(fname__icontains=fname)

        if lname:
            old_clients = old_clients.filter(lname__icontains=lname)

        if email:
            old_clients = old_clients.filter(email__icontains=email)

        if contactno:
            old_clients = old_clients.filter(contactno__icontains=contactno)

        if country:
            old_clients = old_clients.filter(country__icontains=country)

        if address:
            old_clients = old_clients.filter(address__icontains=address)

        if client_status:
            old_clients = old_clients.filter(status__iexact=client_status)

        # General search for old Client model
        if search:
            old_clients = old_clients.filter(
                Q(fname__icontains=search)
                | Q(lname__icontains=search)
                | Q(email__icontains=search)
                | Q(contactno__icontains=search)
                | Q(country__icontains=search)
                | Q(address__icontains=search)
            )

        # Serialize old Client records
        old_client_data = OldClientSerializer(
            old_clients,
            many=True
        ).data

        # Combine both client lists
        all_clients = list(user_client_data) + list(old_client_data)

        # Pagination
        paginator = PageNumberPagination()
        paginator.page_size = 100

        page = paginator.paginate_queryset(
            all_clients,
            request,
            view=self
        )

        return paginator.get_paginated_response(page)

    def post(self, request):

        serializer = ClientSerializer(data=request.data)

        serializer.is_valid(raise_exception=True)

        serializer.save(
            created_by=request.user,
            updated_by=None,
        )

        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED,
        )


class ClientDetailAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get_object(self, pk):

        if str(pk).lower() == "null" or str(pk) == "0":
            raise NotFound("Invalid client URL.")

        if not str(pk).isdigit():
            raise NotFound("Invalid client URL.")

        client = User.objects.filter(
            pk=pk,
            profiles__name="client"
        ).first()

        if client is None:
            raise NotFound("Client not found.")

        return client

    def get(self, request, pk):
        client = self.get_object(pk)

        serializer = ClientSerializer(client)
        return Response(serializer.data)

    def put(self, request, pk):
        return self.update_client(request, pk, partial=False)

    def patch(self, request, pk):
        client = self.get_object(pk)

        client.status = "Inactive"
        client.updated_by = request.user

        client.save(update_fields=["status", "updated_by", "updated_at"])

        return Response(
            {"message": "Client deleted successfully."},
            status=status.HTTP_200_OK
    )

    def update_client(self, request, pk, partial):
        client = self.get_object(pk)

        serializer = ClientSerializer(
            client,
            data=request.data,
            partial=partial,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save(updated_by=request.user)

        return Response(serializer.data)


class ClientDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):

        client = User.objects.filter(
            pk=pk,
            profiles__name="client",
            status="Active"
        ).first()

        if client is None:
            return Response(
                {"error": "Client not found or already inactive."},
                status=status.HTTP_404_NOT_FOUND
            )

        client.status = "Inactive"
        client.updated_by = request.user
        client.save()

        return Response(
            {"message": "Client soft-deleted successfully."},
            status=status.HTTP_200_OK
        )


class ClientRestoreView(APIView):
    permission_classes = [IsAuthenticated]

    def patch(self, request, pk=None):

        # Bulk restore
        if pk is None:
            client_ids = request.data.get("client_ids")

            if not isinstance(client_ids, list) or not client_ids:
                return Response(
                    {"error": "Please provide a non-empty client_ids list."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            clients = User.objects.filter(
                pk__in=client_ids,
                profiles__name__iexact="client",
                status="Inactive"
            )

            restored_clients = []

            for client in clients:
                client.status = "Active"
                client.updated_by = request.user
                client.save()
                restored_clients.append(client)

            return Response(
                {
                    "message": "Clients restored successfully.",
                    "restored_count": len(restored_clients),
                    "clients": UserSerializer(
                        restored_clients, many=True
                    ).data
                },
                status=status.HTTP_200_OK
            )

        # Single restore
        client = User.objects.filter(
            pk=pk,
            profiles__name__iexact="client",
            status="Inactive"
        ).first()

        if client is None:
            return Response(
                {"error": "Client not found or already active."},
                status=status.HTTP_404_NOT_FOUND
            )

        client.status = "Active"
        client.updated_by = request.user
        client.save()

        return Response(
            {
                "message": "Client restored successfully.",
                "client": UserSerializer(client).data
            },
            status=status.HTTP_200_OK
        )



class ProjectListCreateView(generics.ListCreateAPIView):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def list(self, request, *args, **kwargs):
        if not has_profile_permission(
            request.user, "view_project", "users"
        ):
            return Response(
                {"message": "You do not have permission to view projects."},
                status=status.HTTP_403_FORBIDDEN
            )

        return super().list(request, *args, **kwargs)

    def get_queryset(self):
        user = self.request.user

        if not user.is_authenticated:
            return Project.objects.none()

        profile = getattr(user, "profiles", None)

        if profile is None:
            return Project.objects.none()

        user_role = profile.name.strip().lower()

        is_deleted = self.request.query_params.get(
            "is_deleted", "false"
        ).strip().lower()

        if is_deleted == "true":
            projects = Project.objects.filter(is_deleted=True)
        elif is_deleted == "false":
            projects = Project.objects.filter(is_deleted=False)
        else:
            return Project.objects.none()

        if user_role in ["superadmin", "admin"]:
            pass

        elif user_role == "manager":
            projects = projects.filter(manager=user)

        elif user_role == "teamleader":
            projects = projects.filter(
                project_mappings__assign_to=user
            )

        elif user_role == "developer":
            projects = projects.filter(
                project_mappings__developers=user
            )

        elif user_role == "client":
            projects = projects.filter(
                client__email__iexact=user.email
            )

        else:
            return Project.objects.none()

        search = self.request.query_params.get("search", "").strip()

        if search:
            projects = projects.filter(
                Q(title__icontains=search) |
                Q(manager__username__icontains=search) |
                Q(manager__first_name__icontains=search) |
                Q(manager__last_name__icontains=search) |
                Q(manager__email__icontains=search) |
                Q(client__fname__icontains=search) |
                Q(client__lname__icontains=search) |
                Q(client__email__icontains=search) |
                Q(type__icontains=search)
            )

        manager_id = self.request.query_params.get(
            "manager_id", ""
        ).strip()

        if manager_id:
            projects = projects.filter(manager_id=manager_id)

        manager_first_name = self.request.query_params.get(
            "manager_first_name", ""
        ).strip()

        if manager_first_name:
            projects = projects.filter(
                manager__first_name__icontains=manager_first_name
            )

        manager_last_name = self.request.query_params.get(
            "manager_last_name", ""
        ).strip()

        if manager_last_name:
            projects = projects.filter(
                manager__last_name__icontains=manager_last_name
            )

        manager_email = self.request.query_params.get(
            "manager_email", ""
        ).strip()

        if manager_email:
            projects = projects.filter(
                manager__email__iexact=manager_email
            )

        client_id = self.request.query_params.get(
            "client_id", ""
        ).strip()

        if client_id:
            projects = projects.filter(client_id=client_id)

        client_first_name = self.request.query_params.get(
            "client_first_name", ""
        ).strip()

        if client_first_name:
            projects = projects.filter(
                client__fname__icontains=client_first_name
            )

        client_last_name = self.request.query_params.get(
            "client_last_name", ""
        ).strip()

        if client_last_name:
            projects = projects.filter(
                client__lname__icontains=client_last_name
            )

        client_email = self.request.query_params.get(
            "client_email", ""
        ).strip()

        if client_email:
            projects = projects.filter(
                client__email__icontains=client_email
            )

        project_status = self.request.query_params.get(
            "status", ""
        ).strip()

        if project_status:
            projects = projects.filter(status__iexact=project_status)

        project_type = self.request.query_params.get(
            "type", ""
        ).strip()

        if project_type:
            projects = projects.filter(type__iexact=project_type)

        manager_role = self.request.query_params.get(
            "role", ""
        ).strip()

        if manager_role:
            projects = projects.filter(
                manager__profiles__name__iexact=manager_role
            )

        return projects.order_by("created_at").distinct()

    # ONLY ADMIN AND SUPERADMIN CAN CREATE PROJECTS
    def create(self, request, *args, **kwargs):

        if not has_profile_permission(
            request.user, "add_project", "users"
        ):
            return Response(
                {
                    "message": "You do not have permission to create projects."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        profile = getattr(request.user, "profiles", None)

        if profile is None or profile.name.strip().lower() not in [
            "admin",
            "superadmin"
        ]:
            return Response(
                {
                    "message": "You do not have permission to create projects."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        response = super().create(request, *args, **kwargs)

        if response.status_code == 201:
            response.data["email_notifications"] = getattr(
                self,
                "notification_results",
                {},
            )

        return response

    def perform_create(self, serializer):

        project = serializer.save(
            created_by=self.request.user,
            updated_by=None
        )

        self.notification_results = send_project_notifications(project)

class ProjectRestoreView(APIView):
    parser_classes = [AllowAny]
    authentication_classes = [] 
    permission_classes = [AllowAny]

    def patch(self, request, pk):
        project = Project.objects.filter(pk=pk).first()

        if not project:
            return Response(
                {"error": "Project not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if not project.is_deleted:
            return Response(
                {"message": "Project is already active."},
                status=status.HTTP_200_OK
            )

        project.is_deleted = False
        project.deleted_at = None
        project.deleted_by = None
        project.updated_by = request.user
        project.save()

        return Response(
            {
                "message": "Project restored successfully.",
                "project": ProjectSerializer(
                    project,
                    context={"request": request}
                ).data
            },
            status=status.HTTP_200_OK
        )
class ProjectRestoreView(APIView):
    parser_classes = [JSONParser, FormParser, MultiPartParser]
    authentication_classes = [JWTAuthentication]
    permission_classes = [AllowAny]

    
    def patch(self, request, pk=None):

        # Bulk restore
        if pk is None:

            project_ids = request.data.get("project_ids")

            if not isinstance(project_ids, list) or not project_ids:
                return Response(
                    {"error": "Please provide a non-empty project_ids list."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            projects = Project.objects.filter(
                pk__in=project_ids,
                is_deleted=True
            )

            if projects.count() != len(set(project_ids)):
                return Response(
                    {"error": "Some projects were not found or are already active."},
                    status=status.HTTP_404_NOT_FOUND
                )

            restored_projects = []

            for project in projects:
                project.is_deleted = False
                project.updated_by = request.user

                project.save(
                    update_fields=[
                        "is_deleted",
                        "updated_by",
                        "updated_at"
                    ]
                )

                restored_projects.append(project)

            return Response(
                {
                    "message": "Projects restored successfully.",
                    "restored_count": len(restored_projects),
                    "projects": ProjectSerializer(
                        restored_projects,
                        many=True,
                        context={"request": request}
                    ).data
                },
                status=status.HTTP_200_OK
            )

        # Single restore
        project = Project.objects.filter(pk=pk).first()

        if not project:
            return Response(
                {"error": "Project not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        if not project.is_deleted:
            return Response(
                {"message": "Project is already active."},
                status=status.HTTP_200_OK
            )

        project.is_deleted = False
        project.updated_by = request.user

        project.save(
            update_fields=[
                "is_deleted",
                "updated_by",
                "updated_at"
            ]
        )

        return Response(
            {
                "message": "Project restored successfully.",
                "project": ProjectSerializer(
                    project,
                    context={"request": request}
                ).data
            },
            status=status.HTTP_200_OK
        )

    
class ProfileListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        actor_profile = getattr(request.user, "profiles", None)
        actor_role = actor_profile.name.strip().lower() if actor_profile else ""
        if actor_role not in ["superadmin", "admin"]:
            return Response(
                {"error": "You do not have permission to view profiles."},
                status=status.HTTP_403_FORBIDDEN,
            )

        profiles = Profile.objects.filter(
            is_active=True
        ).order_by("id")

        serializer = ProfileSerializer(profiles, many=True)
        return Response(serializer.data)

    def post(self, request):
        actor_profile = getattr(request.user, "profiles", None)
        actor_role = actor_profile.name.strip().lower() if actor_profile else ""
        if actor_role not in ["superadmin", "admin"]:
            return Response(
                {"error": "Only superadmin and admin can create profiles."},
                status=status.HTTP_403_FORBIDDEN
            )

        role = request.data.get("role")
        if not role or not isinstance(role, str):
            return Response(
                {"error": "Role is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        role = role.strip()
        if Profile.objects.filter(name__iexact=role).exists():
            return Response(
                {"error": "This profile already exists."},
                status=status.HTTP_400_BAD_REQUEST
            )

        serializer = ProfileSerializer(data={"role": role})
        serializer.is_valid(raise_exception=True)
        profile = serializer.save(
            is_default=True,
            is_active=True,
            created_by=request.user,
            created_by_role=actor_role,
        )

        return Response(
            ProfileSerializer(profile).data,
            status=status.HTTP_201_CREATED
        )
class ProfileDetailView(APIView):
    permission_classes = [IsAuthenticated]


    def check_mutation_permission(self,request, target_profile):
        actor_profile = getattr(request.user, "profiles", None)
        actor_role = actor_profile.name.strip().lower() if actor_profile else ""

        if actor_role not in ["superadmin", "admin"]:
            return Response(
                {
                    "error": (
                        "Only superadmin and admin can update or delete profiles."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )

        if actor_role == "admin":
            if target_profile.created_by_id is None:
                return Response(
                    {
                        "error": (
                            "Admins cannot modify profiles created by superadmin."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            creator_role = target_profile.created_by_role.strip().lower()
            if not creator_role and target_profile.created_by_id:
                creator_profile = target_profile.created_by.profiles
                creator_role = (
                    creator_profile.name.strip().lower()
                    if creator_profile
                    else ""
                )
            if creator_role == "superadmin":
                return Response(
                    {
                        "error": (
                            "Admins cannot modify profiles created by a superadmin."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )
            if target_profile.created_by_id != request.user.pk:
                return Response(
                    {"error": "Admins can only modify profiles they created."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        return None

    def get_object(self, pk):

        if str(pk).lower() == "null" or str(pk) == "0":
            raise NotFound("Invalid profile URL.")

        if not str(pk).isdigit():
            raise NotFound("Invalid profile URL.")

        try:
            return Profile.objects.get(pk=pk)

        except Profile.DoesNotExist:
            raise NotFound("Profile not found.")

    def get(self, request, pk):
        actor_profile = getattr(request.user, "profiles", None)
        actor_role = actor_profile.name.strip().lower() if actor_profile else ""
        if actor_role not in ["superadmin", "admin"]:
            return Response(
                {"error": "You do not have permission to view profiles."},
                status=status.HTTP_403_FORBIDDEN,
            )

        profile = self.get_object(pk)

        if profile is None:
            return Response(
                {"error": "Role not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(ProfileSerializer(profile).data)

    def put(self, request, pk):
        return self.update_role(request, pk, partial=False)

    def patch(self, request, pk):
        return self.update_role(request, pk, partial=True)

    def update_role(self, request, pk, partial=False):
        profile = self.get_object(pk)

        permission_error = self.check_mutation_permission(request, profile)
        if permission_error:
            return permission_error

        permissions = request.data.get("permissions", None)

        serializer = ProfileSerializer(
            profile,
            data=request.data,
            partial=partial,
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        if permissions is not None:
            permission_ids = []

            for permission_id in permissions:
                try:
                    permission = Permission.objects.get(
                        id=permission_id,
                        content_type__app_label="users",
                        content_type__model__in=[
                            "user",
                            "project",
                            "projecttask",
                            "projectsubtask",
                        ],
                    )
                    permission_ids.append(permission.id)

                except (Permission.DoesNotExist, ValueError, TypeError):
                    return Response(
                        {"error": f"Invalid permission ID: {permission_id}"},
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            if permission_ids:
                profile.permissions.add(*permission_ids)
            else:
                profile.permissions.clear()

        return Response(
            {
                "message": "Profile updated and permissions assigned successfully.",
                "data": ProfileSerializer(profile).data
            },
            status=status.HTTP_200_OK
        )

    def delete(self, request, pk):
        profile = self.get_object(pk)

        if profile is None:
            return Response(
                {"error": "Role not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        permission_error = self.check_mutation_permission(request, profile)
        if permission_error:
            return permission_error

        profile.delete()

        return Response(
            {"message": "Role deleted successfully."},
            status=status.HTTP_200_OK,
        )

def get_project_actor_role(request):
    profile = getattr(request.user, "profiles", None)
    return profile.name.strip().lower() if profile else ""


def project_created_by_superadmin(project):
    creator_profile = (
        getattr(project.created_by, "profiles", None)
        if project.created_by_id
        else None
    )
    return bool(
        creator_profile
        and creator_profile.name.strip().lower() == "superadmin"
    )


def check_project_admin_access(request, project, action):
    role = get_project_actor_role(request)
    if role == "superadmin":
        return None
    if role == "admin":
        if project_created_by_superadmin(project):
            return Response(
                {
                    "error": (
                        f"Admins cannot {action} a project created by "
                        "superadmin."
                    )
                },
                status=status.HTTP_403_FORBIDDEN,
            )
        return None
    return Response(
        {
            "error": (
                "Only superadmin and admin can update or delete project data."
            )
        },
        status=status.HTTP_403_FORBIDDEN,
    )


def check_project_attachment_upload_access(request, project):
    role = get_project_actor_role(request)

    if role in ["superadmin", "admin"]:
        return check_project_admin_access(
            request, project, "add attachments to"
        )

    if role == "manager" and project.manager_id == request.user.pk:
        return None

    if has_profile_permission(request.user, "change_project"):
        return None

    return Response(
        {"error": "You do not have permission to add attachments to this project."},
        status=status.HTTP_403_FORBIDDEN,
    )

def check_project_attachment_delete_access(request, project, attachment):
    role = get_project_actor_role(request)
    if role == "superadmin":
        return None
    if role == "admin":
        return check_project_admin_access(
            request, project, "delete attachments from"
        )
    if role == "manager":
        if (
            project.manager_id == request.user.pk
            and attachment.uploaded_by_id == request.user.pk
        ):
            return None
        return Response(
            {
                "error": (
                    "Managers can delete only their own attachments from "
                    "their projects."
                )
            },
            status=status.HTTP_403_FORBIDDEN,
        )
    return Response(
        {"error": "You do not have permission to delete project attachments."},
        status=status.HTTP_403_FORBIDDEN,
    )



class ProjectDetailView(APIView):
    serializer_class = ProjectSerializer
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    def get_queryset(self):
        return Project.objects.filter(is_deleted=False)

    def get_object(self, pk):

        if str(pk).lower() == "null" or str(pk) == "0":
            raise NotFound("Invalid project URL.")

        if not str(pk).isdigit():
            raise NotFound("Invalid project URL.")

        project = self.get_queryset().filter(pk=pk).first()

        if project is None:
            raise NotFound("Project not found.")

        return project

    # GET PROJECT
    def get(self, request, pk):

        if not has_profile_permission(
            request.user, "view_project", "users"
        ):
            return Response(
                {"message": "You do not have permission to view projects."},
                status=status.HTTP_403_FORBIDDEN
            )

        project = self.get_object(pk)

        serializer = self.serializer_class(
            project,
            context={"request": request}
        )

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # UPDATE PROJECT USING PUT
    def put(self, request, pk):

        if not has_profile_permission(
            request.user, "change_project", "users"
        ):
            return Response(
                {"message": "You do not have permission to update projects."},
                status=status.HTTP_403_FORBIDDEN
            )

        project = self.get_object(pk)

        permission_error = check_project_attachment_upload_access(
            request, project
        )
        if permission_error:
            return permission_error

        role = get_project_actor_role(request)

        if role == "manager":
            if (
                not set(request.data.keys()).issubset(
                    {"status", "description", "attachments"}
                )
                or not request.data
                or (
                    "attachments" in request.data
                    and not request.FILES.getlist("attachments")
                )
            ):
                return Response(
                    {
                        "error": (
                            "you dont have permission to update this "
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        serializer = self.serializer_class(
            project,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # UPDATE OR SOFT DELETE PROJECT USING PATCH
    def patch(self, request, pk):

        project = self.get_object(pk)

        if request.data.get("action") == "delete":
            permission_codename = "delete_project"
        else:
            permission_codename = "change_project"

        if not has_profile_permission(
            request.user, permission_codename, "users"
        ):
            return Response(
                {
                    "message": "You do not have permission to perform this action."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        role = get_project_actor_role(request)

        if role == "manager":

            if project.manager_id != request.user.pk:
                return Response(
                    {
                        "error": (
                            "Managers can update only their assigned projects."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if (
                not request.data
                or not set(request.data.keys()).issubset(
                    {"status", "description"}
                )
            ):
                return Response(
                    {
                        "error": (
                            "you dont have permissions ."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

        else:
            permission_error = check_project_admin_access(
                request, project, "update"
            )
            if permission_error:
                return permission_error

        if "attachments" in request.data or "attachments_id" in request.data:
            return Response(
                {"error": "Use PUT to add or remove project attachments."},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Soft delete project
        if request.data.get("action") == "delete":

            project.is_deleted = True
            project.updated_by = request.user

            project.save(
                update_fields=[
                    "is_deleted",
                    "updated_by",
                    "updated_at"
                ]
            )

            return Response(
                {"message": "Project deleted successfully."},
                status=status.HTTP_200_OK
            )

        # Normal project update
        serializer = self.serializer_class(
            project,
            data=request.data,
            partial=True,
            context={"request": request}
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(
            serializer.data,
            status=status.HTTP_200_OK
        )

    # DELETE PROJECT OR PROJECT ATTACHMENTS
    def delete(self, request, pk):

        project = Project.objects.filter(pk=pk).first()

        if not project:
            return Response(
                {"error": "Project not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        attachment_ids = request.data.get("attachment_ids")
        delete_all = request.data.get(
            "delete_all_attachments", False
        )

        # Convert form-data string into Boolean
        if isinstance(delete_all, str):
            delete_all = delete_all.lower() in [
                "true", "1", "yes"
            ]

        if delete_all:
            role = get_project_actor_role(request)

            if role == "manager":
                if project.manager_id != request.user.pk:
                    return Response(
                        {
                            "error": (
                                "Managers can delete attachments only from "
                                "their projects."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

                attachments = project.attachments.filter(
                    uploaded_by=request.user
                )

            else:
                permission_error = check_project_admin_access(
                    request, project, "delete attachments from"
                )
                if permission_error:
                    return permission_error

                attachments = project.attachments.all()

        elif attachment_ids is not None:

            if isinstance(attachment_ids, str):
                try:
                    attachment_ids = json.loads(attachment_ids)
                except json.JSONDecodeError:
                    return Response(
                        {"error": "Invalid attachment IDs format."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

            if not isinstance(attachment_ids, list) or not attachment_ids:
                return Response(
                    {
                        "error": "Provide a non-empty list of attachment IDs."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            try:
                attachment_ids = list(
                    set(int(i) for i in attachment_ids)
                )
            except (ValueError, TypeError):
                return Response(
                    {
                        "error": "All attachment IDs must be integers."
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            attachments = project.attachments.filter(
                id__in=attachment_ids
            )

            if attachments.count() != len(attachment_ids):
                return Response(
                    {
                        "error": "One or more attachments were not found in this project."
                    },
                    status=status.HTTP_404_NOT_FOUND
                )

        if attachment_ids is not None:
            for attachment in attachments:
                permission_error = check_project_attachment_delete_access(
                    request, project, attachment
                )
                if permission_error:
                    return permission_error

        elif not delete_all:

            # Dynamic permission check for project deletion
            if not has_profile_permission(
                request.user, "delete_project", "users"
            ):
                return Response(
                    {
                        "message": "You do not have permission to delete projects."
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

            permission_error = check_project_admin_access(
                request, project, "delete"
            )
            if permission_error:
                return permission_error

        if not delete_all and attachment_ids is None:

            # Soft-delete the entire project
            project.is_deleted = True
            project.updated_by = request.user

            project.save(
                update_fields=[
                    "is_deleted",
                    "updated_by",
                    "updated_at"
                ]
            )

            return Response(
                {
                    "message": f"Project {project.id} soft deleted successfully."
                },
                status=status.HTTP_200_OK
            )

        # Permanently delete selected attachments
        deleted_count = attachments.count()

        for attachment in attachments:
            if attachment.file:
                attachment.file.delete(save=False)

        attachments.delete()

        return Response(
            {
                "message": "Attachments deleted successfully.",
                "deleted_count": deleted_count
            },
            status=status.HTTP_200_OK
        )

class ProjectAttachementListCreateView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def get(self, request, project_id):
        project = get_object_or_404(
            Project,
            pk=project_id,
            is_deleted=False,
        )
        attachments = project.attachments.all()
        serializer = ProjectAttachementSerializer(
            attachments,
            many=True,
            context={"request": request},
        )
        return Response(serializer.data)

    def post(self, request, project_id):
        project = Project.objects.filter(
            pk=project_id,
            is_deleted=False,
        ).first()

        if project is None:
            return Response(
                {"error": "Project not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        permission_error = check_project_attachment_upload_access(
            request, project
        )
        if permission_error:
            return permission_error

        uploaded_file = request.FILES.get("file")
        if uploaded_file is None:
            uploaded_files = request.FILES.getlist("attachments")
            uploaded_file = uploaded_files[0] if uploaded_files else None
        if uploaded_file is None:
            return Response(
                {"error": "Provide an attachment file."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        attachment = ProjectAttachement.objects.create(
            project=project,
            file=uploaded_file,
            uploaded_by=request.user,
        )

        return Response(
            ProjectAttachementSerializer(
                attachment,
                context={"request": request},
            ).data,
            status=status.HTTP_201_CREATED,
        )


class ProjectAttachementDetailView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get(self, request, project_id, attachement_id):
        attachment = get_object_or_404(
            ProjectAttachement,
            pk=attachement_id,
            project_id=project_id,
            project__is_deleted=False,
        )

        serializer = ProjectAttachementSerializer(
            attachment,
            context={"request": request},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)

    def delete(self, request, project_id, attachement_id):
        attachment = get_object_or_404(
            ProjectAttachement,
            pk=attachement_id,
            project_id=project_id,
            project__is_deleted=False,
        )
        permission_error = check_project_attachment_delete_access(
            request, attachment.project, attachment
        )
        if permission_error:
            return permission_error

        stored_file = attachment.file
        attachment.delete()
        if stored_file:
            stored_file.delete(save=False)

        return Response(
            {"message": "Attachment permanently deleted."},
            status=status.HTTP_200_OK,
        )

class ProjectTaskRestoreView(APIView):

    permission_classes = [IsAuthenticated]
    def patch(self, request):

        project_task_ids = request.data.get("project_task_ids", [])

        if not project_task_ids:
            return Response(
                {"error": "Please provide project_task_ids."},
                status=status.HTTP_400_BAD_REQUEST
            )

        tasks = ProjectTask.objects.filter(
            id__in=project_task_ids,
            is_deleted=True
        )

        restored_count = tasks.update(is_deleted=False)

        return Response(
            {
                "message": "Project tasks restored successfully.",
                "restored_count": restored_count
            },
            status=status.HTTP_200_OK
        )


class ProjectMappingListCreateAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def check_manager(self, request):
        profile = getattr(request.user, "profiles", None)
        return profile and profile.name.lower() == "manager"

    # GET: Manager can see mappings of their own projects
    
    def get(self, request):

        profile = getattr(request.user, "profiles", None)

        if not profile:
            return Response(
                {"message": "User profile not found."},
                status=status.HTTP_403_FORBIDDEN
            )

        role = profile.name.strip().lower()

        # Superadmin and Admin: See all mappings
        if role in ["superadmin", "admin"]:
            mappings = ProjectMapping.objects.all()

        # Manager: See mappings of their own projects
        elif role == "manager":
            mappings = ProjectMapping.objects.filter(
                project__manager=request.user
            )

        # Team Leader: See mappings assigned to them
        elif role == "teamleader":
            mappings = ProjectMapping.objects.filter(
                assign_to=request.user
            )

        else:
            return Response(
                {"message": "You do not have permission to view project mappings."},
                status=status.HTTP_403_FORBIDDEN
            )

        mappings = mappings.distinct()

        serializer = ProjectMappingSerializer(
            mappings,
            many=True,
            context={"request": request}
        )

        return Response(
            {
                "count": mappings.count(),
                "data": serializer.data
            },
            status=status.HTTP_200_OK
        )


    def get_response_data(self, serializer):

        response_data = serializer.data.copy()

        # Remove fields from ProjectMapping
        response_data.pop("updated_by", None)
        response_data.pop("updated_at", None)

        # Remove fields from nested Project
        if isinstance(response_data.get("project"), dict):

            project_data = response_data["project"].copy()

            project_data.pop("updated_by", None)
            project_data.pop("updated_at", None)

            response_data["project"] = project_data

        return response_data

    # POST: Manager assigns Team Leaders / Team Leader assigns Developers
    
    def post(self, request):

        profile = getattr(request.user, "profiles", None)

        if not profile:
            return Response(
                {"message": "User profile not found."},
                status=status.HTTP_403_FORBIDDEN
            )

        role = profile.name.strip().lower()

        if role in ["superadmin", "admin"]:
            serializer = ProjectMappingSerializer(
                data=request.data,
                context={"request": request}
            )

            if not serializer.is_valid():
                return Response(
                    serializer.errors,
                    status=status.HTTP_400_BAD_REQUEST
                )

            project = serializer.validated_data["project"]
            if ProjectMapping.objects.filter(project=project).exists():
                return Response(
                    {"message": "A mapping already exists for this project."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            with transaction.atomic():
                mapping = serializer.save()

            return Response(
                {
                    "message": "Project mapping created successfully.",
                    "data": ProjectMappingSerializer(
                        mapping,
                        context={"request": request}
                    ).data
                },
                status=status.HTTP_201_CREATED
            )

        

        
        # MANAGER: Assign Multiple Team Leaders to One Project

        if role == "manager":

            serializer = ProjectMappingSerializer(
                data=request.data,
                context={"request": request}
            )

            if not serializer.is_valid():
                return Response(
                    serializer.errors,
                    status=status.HTTP_400_BAD_REQUEST
                )

            project = serializer.validated_data["project"]
            team_leaders = serializer.validated_data.get("assign_to", [])

            if not team_leaders:
                return Response(
                    {"message": "Please provide Team Leader IDs."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            # Check whether mapping already exists
            if ProjectMapping.objects.filter(project=project).exists():
                return Response(
                    {
                        "message": (
                            "A mapping already exists for this project. "
                            "Please update the existing mapping."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            with transaction.atomic():

                # Create ONLY ONE mapping
                mapping = serializer.save()

                # Send email notifications
                for team_leader in team_leaders:

                    if team_leader.email:

                        subject = "New Project Assigned to You"

                        message = f"""
        Hello {team_leader.first_name},

        A new project has been assigned to you.

        Project Details:
        Project ID: {project.id}
        Project Name: {project.title}

        Assigned By: {request.user.first_name} {request.user.last_name}

        Please log in to your account to view the project details.

        Thank you,
        Project Management Team
        """

                        try:
                            send_mail(
                                subject,
                                message,
                                settings.DEFAULT_FROM_EMAIL,
                                [team_leader.email],
                                fail_silently=False
                            )

                        except Exception as e:
                            print(
                                f"Email sending failed for "
                                f"{team_leader.email}: {e}"
                            )

            response_serializer = ProjectMappingSerializer(
                mapping,
                context={"request": request}
            )

            data = response_serializer.data.copy()
            data.pop("updated_by", None)
            data.pop("updated_at", None)

            return Response(
                {
                    "message": "Team Leaders assigned successfully.",
                    "data": data
                },
                status=status.HTTP_201_CREATED
            )


        # Team Leader: Assign Developers
        elif role == "teamleader":

            project_id = request.data.get("project")

            if (
                not project_id
                or not str(project_id).isdigit()
                or int(project_id) <= 0
            ):
                return Response(
                    {"message": "Please provide a valid project ID."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            mapping = ProjectMapping.objects.filter(
                project_id=project_id,
                assign_to=request.user
            ).first()

            if not mapping:
                return Response(
                    {"message": "This project is not assigned to you."},
                    status=status.HTTP_404_NOT_FOUND
                )

            # Check duplicate Developers
            developer_ids = request.data.get("developers", [])

            if isinstance(developer_ids, list):

                existing_ids = set(
                    mapping.developers.values_list("id", flat=True)
                )

                requested_ids = {
                    int(developer_id)
                    for developer_id in developer_ids
                    if str(developer_id).isdigit()
                }

                duplicate_ids = existing_ids.intersection(
                    requested_ids
                )

                if duplicate_ids:
                    return Response(
                        {
                            "message": (
                                f"Developer ID(s) {sorted(duplicate_ids)} "
                                "already assigned to this project."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

            serializer = ProjectMappingSerializer(
                mapping,
                data=request.data,
                partial=True,
                context={"request": request}
            )

            if serializer.is_valid():

                # Get requested Developers
                developers = serializer.validated_data.pop(
                    "developers", []
                )

                # Save mapping without replacing existing Developers
                mapping = serializer.save()

                # Add new Developers without removing old ones
                if developers:
                    mapping.developers.add(*developers)

                response_serializer = ProjectMappingSerializer(
                    mapping,
                    context={"request": request}
                )

                return Response(
                    {
                        "message": "Developers assigned successfully.",
                        "data": {
                            key: value
                            for key, value in response_serializer.data.items()
                            if key not in ["updated_by", "updated_at"]
                        }
                    },
                    status=status.HTTP_200_OK
                )

            return Response(
                serializer.errors,
                status=status.HTTP_400_BAD_REQUEST
            )

        return Response(
            {"message": "You do not have permission to assign project members."},
            status=status.HTTP_403_FORBIDDEN
        )



class ProjectMappingDetailAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get_object(self, request, pk):
        if not str(pk).isdigit() or int(pk) <= 0:
            return None

        profile = getattr(request.user, "profiles", None)

        if not profile:
            return None

        role = profile.name.strip().lower()

        mappings = ProjectMapping.objects.all()

        if role in ["superadmin", "admin"]:
            pass

        elif role == "manager":
            mappings = mappings.filter(project__manager=request.user)

        elif role == "teamleader":
            mappings = mappings.filter(assign_to=request.user)

        else:
            return None

        return mappings.filter(id=pk).first()

    # GET: Only Manager can view one project mapping
    def get(self, request, pk):
        profile = getattr(request.user, "profiles", None)

        if not profile:
            return Response(
                {"message": "User profile not found."},
                status=status.HTTP_403_FORBIDDEN
            )

        role = profile.name.strip().lower()

        if role not in ["superadmin", "admin", "manager", "teamleader"]:
            return Response(
                {"message": "You do not have permission to view project mappings."},
                status=status.HTTP_403_FORBIDDEN
            )

        mapping = self.get_object(request, pk)

        if not mapping:
            return Response(
                {"message": "Project mapping not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ProjectMappingSerializer(
            mapping,
            context={"request": request}
        )

        return Response(serializer.data, status=status.HTTP_200_OK)

    # PUT: Only Manager can replace mapping details
    def put(self, request, pk):
        profile = getattr(request.user, "profiles", None)

        if not profile or profile.name.strip().lower() not in [
            "superadmin",
            "admin",
            "manager",
        ]:
            return Response(
                {
                    "message": (
                        "Only superadmin, admin, and managers can replace "
                        "project mappings."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

        return self.update_mapping(request, pk, partial=False)

    # PATCH: Manager or assigned Team Leader
    def patch(self, request, pk):
        if "remove" in request.data:
            return self.remove_project_members(request, pk)
        return self.update_mapping(request, pk, partial=True)

    @staticmethod
    def parse_member_ids(value):
        if not isinstance(value, list) or not value:
            return None

        ids = []
        for member_id in value:
            if (
                isinstance(member_id, bool)
                or not str(member_id).isdigit()
                or int(member_id) <= 0
            ):
                return None
            ids.append(int(member_id))

        if len(set(ids)) != len(ids):
            return None
        return ids

    def remove_project_members(self, request, pk):
        profile = getattr(request.user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""
        allowed_roles = ["superadmin", "admin", "manager", "teamleader"]
        if role not in allowed_roles:
            return Response(
                {"message": "You do not have permission to remove project members."},
                status=status.HTTP_403_FORBIDDEN
            )

        remove_data = request.data.get("remove")
        allowed_member_keys = {"team_leaders", "developers"}
        if (
            not isinstance(remove_data, dict)
            or not remove_data
            or set(remove_data) - allowed_member_keys
        ):
            return Response(
                {
                    "message": (
                        "The remove value must contain team_leaders and/or "
                        "developers lists."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        member_ids = {}
        for key in allowed_member_keys.intersection(remove_data):
            ids = self.parse_member_ids(remove_data[key])
            if ids is None:
                return Response(
                    {
                        "message": (
                            f"remove.{key} must be a non-empty list of "
                            "unique positive numeric IDs."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )
            member_ids[key] = ids

        mapping = self.get_object(request, pk)
        if not mapping:
            return Response(
                {"message": "Project mapping not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        relationships = {
            "team_leaders": mapping.assign_to,
            "developers": mapping.developers,
        }
        for key, ids in member_ids.items():
            if not set(ids).issubset(
                set(relationships[key].values_list("pk", flat=True))
            ):
                return Response(
                    {
                        "message": (
                            f"Some {key.replace('_', ' ')} are not assigned "
                            "to this project."
                        )
                    },
                    status=status.HTTP_404_NOT_FOUND
                )

        for key, ids in member_ids.items():
            relationships[key].remove(*ids)

        return Response(
            {
                "message": "Project members removed successfully.",
                "removed": {
                    key: len(ids) for key, ids in member_ids.items()
                },
            },
            status=status.HTTP_200_OK
        )

    def delete(self, request, pk):
        profile = getattr(request.user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""
        if role not in ["superadmin", "admin"]:
            return Response(
                {
                    "message": (
                        "Only superadmin and admin can delete project mappings."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

        mapping = self.get_object(request, pk)
        if not mapping:
            return Response(
                {"message": "Project mapping not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        mapping.delete()
        return Response(
            {"message": "Project mapping deleted successfully."},
            status=status.HTTP_200_OK
        )

    def update_mapping(self, request, pk, partial):
        profile = getattr(request.user, "profiles", None)

        if not profile:
            return Response(
                {"message": "User profile not found."},
                status=status.HTTP_403_FORBIDDEN
            )

        role = profile.name.strip().lower()

        mapping = self.get_object(request, pk)

        if not mapping:
            return Response(
                {"message": "Project mapping not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        # Manager can update only their own project mapping
        if role == "manager":
            if mapping.project.manager != request.user:
                return Response(
                    {"message": "Project mapping not found."},
                    status=status.HTTP_404_NOT_FOUND
                )

        # Team Leader can update only their assigned mapping
        elif role == "teamleader":
            if not partial:
                return Response(
                    {"message": "Team Leaders can only use PATCH."},
                    status=status.HTTP_403_FORBIDDEN
                )

            if not mapping.assign_to.filter(id=request.user.id).exists():
                return Response(
                    {"message": "This project is not assigned to you."},
                    status=status.HTTP_403_FORBIDDEN
                )

        elif role in ["superadmin", "admin"]:
            pass

        else:
            return Response(
                {"message": "You do not have permission to update project mappings."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ProjectMappingSerializer(
            mapping,
            data=request.data,
            partial=partial,
            context={"request": request}
        )

        if serializer.is_valid():
            serializer.save()

            return Response(
                {
                    "message": "Project mapping updated successfully.",
                    "data": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

class ProjectTeamLeaderListAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):

        profile = getattr(request.user, "profiles", None)

        if not profile or profile.name.lower() != "manager":
            return Response(
                {"message": "Only managers can view team leaders."},
                status=status.HTTP_403_FORBIDDEN
            )

        team_leaders = User.objects.filter(
            profiles__name__iexact="teamleader",
            status="Active"
        ).values(
            "id",
            "first_name",
            "last_name",
            "email"
        )

        return Response(
            {
                "count": team_leaders.count(),
                "team_leaders": list(team_leaders)
            },
            status=status.HTTP_200_OK
        )

class TeamLeaderDeveloperListAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):

        profile = getattr(request.user, "profiles", None)

        if not profile or profile.name.lower() != "teamleader":
            return Response(
                {"message": "Only team leaders can view developers."},
                status=status.HTTP_403_FORBIDDEN
            )

        developers = User.objects.filter(
            profiles__name__iexact="developer",
            status="Active"
        ).select_related("profiles")

        developer_data = []

        for developer in developers:
            developer_data.append({
                "id": developer.id,
                "first_name": developer.first_name,
                "last_name": developer.last_name,
                "email": developer.email,
                "role": developer.profiles.name
            })

        return Response(
            {
                "count": len(developer_data),
                "developers": developer_data
            },
            status=status.HTTP_200_OK
        )



class ProjectProgressAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, project_id):

        user = request.user
        profile = getattr(user, "profiles", None)

        if profile is None:
            return Response(
                {"message": "You do not have permission to access this project."},
                status=status.HTTP_403_FORBIDDEN
            )

        role = profile.name.strip().lower()

        project = get_object_or_404(
            Project,
            id=project_id,
            is_deleted=False
        )

        # Check project access
        if role in ["superadmin", "admin"]:
            pass

        elif role == "manager":
            if project.manager_id != user.id:
                return Response(
                    {"message": "You do not have permission to access this project."},
                    status=status.HTTP_403_FORBIDDEN
                )

        elif role == "teamleader":
            assigned = ProjectMapping.objects.filter(
                project=project,
                assign_to=user
            ).exists()

            if not assigned:
                return Response(
                    {"message": "You do not have permission to access this project."},
                    status=status.HTTP_403_FORBIDDEN
                )

        elif role == "client":
            if not project.client or project.client.email.lower() != user.email.lower():
                return Response(
                    {"message": "You do not have permission to access this project."},
                    status=status.HTTP_403_FORBIDDEN
                )

        else:
            return Response(
                {"message": "You do not have permission to access this project."},
                status=status.HTTP_403_FORBIDDEN
            )

        # Get all active tasks of this project
        tasks = ProjectTask.objects.filter(
            project=project,
            is_deleted=False
        )

        total_tasks = tasks.count()

        completed_tasks = tasks.filter(
            status__name__iexact="Completed"
        ).count()

        pending_tasks = total_tasks - completed_tasks

        # Calculate project percentage
        percentage = (
            round((completed_tasks / total_tasks) * 100, 2)
            if total_tasks > 0
            else 0
        )

        return Response(
            {
                "project_id": project.id,
                "project_title": project.title,
                "project_status": project.status,
                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "pending_tasks": pending_tasks,
                "progress_percentage": percentage
            },
            status=status.HTTP_200_OK
        )






class ProjectSubTaskListCreateAPIView(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    # GET ALL SUBTASKS
    def get(self, request):

        profile = getattr(request.user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""

        subtasks = ProjectSubTask.objects.filter(
            is_deleted=False
        ).select_related(
            "project_task",
            "project_task__project",
            "assigned_by",
            "assigned_to"
        )

        if role in ["superadmin", "admin"]:
            pass

        elif role == "manager":
            subtasks = subtasks.filter(
                project_task__project__manager=request.user
            )

        elif role == "teamleader":
            subtasks = subtasks.filter(
                project_task__project__project_mappings__assign_to=request.user
            ).distinct()

        elif role == "developer":
            subtasks = subtasks.filter(
                Q(assigned_by=request.user) |
                Q(assigned_to=request.user)
            ).distinct()

        else:
            return Response(
                {"message": "You do not have permission to view subtasks."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ProjectSubTaskSerializer(
            subtasks,
            many=True,
            context={"request": request}
        )

        return Response({
            "count": subtasks.count(),
            "results": serializer.data
        })

    # CREATE SUBTASK
    def post(self, request):

        profile = getattr(request.user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""

        allowed_roles = [
            "superadmin",
            "admin",
            "teamleader",
            "manager"
        ]

        if role not in allowed_roles:
            return Response(
                {
                    "message": "You do not have permission to create subtasks."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ProjectSubTaskSerializer(
            data=request.data,
            context={"request": request}
        )

        if serializer.is_valid():

            project_task = serializer.validated_data.get("project_task")

            # MANAGER: ONLY OWN PROJECTS
            if role == "manager":

                if (
                    not project_task or
                    project_task.project.manager_id != request.user.id
                ):
                    return Response(
                        {
                            "message": (
                                "You can create subtasks only in your own projects."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )

            # TEAM LEADER: ONLY PROJECTS ASSIGNED TO THEM
            elif role == "teamleader":

                is_assigned = ProjectMapping.objects.filter(
                    project=project_task.project,
                    assign_to=request.user
                ).exists()

                if not is_assigned:
                    return Response(
                        {
                            "message": (
                                "You can create subtasks only in projects "
                                "assigned to you."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )

            subtask = serializer.save(
                assigned_by=request.user,
                created_by=request.user,
                updated_by=None
            )

            response_serializer = ProjectSubTaskSerializer(
                subtask,
                context={"request": request}
            )

            return Response(
                {
                    "count": 1,
                    "results": [response_serializer.data]
                },
                status=status.HTTP_201_CREATED
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )


class ProjectSubTaskDetailAPIView(APIView):

    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    # GET OBJECT ACCORDING TO USER ROLE
    def get_object(self, request, pk):

        if not str(pk).isdigit() or int(pk) <= 0:
            return None

        profile = getattr(request.user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""

        subtasks = ProjectSubTask.objects.filter(
            id=pk,
            is_deleted=False
        ).select_related(
            "project_task",
            "project_task__project",
            "assigned_by",
            "assigned_to"
        )

        if role in ["superadmin", "admin"]:
            return subtasks.first()

        elif role == "manager":
            return subtasks.filter(
                project_task__project__manager=request.user
            ).first()

        elif role == "teamleader":
            return subtasks.filter(
                project_task__project__project_mappings__assign_to=request.user
            ).first()

        elif role == "developer":
            return subtasks.filter(
                Q(assigned_by=request.user) |
                Q(assigned_to=request.user)
            ).distinct().first()

        return None

    # GET SINGLE SUBTASK
    def get(self, request, pk):

        subtask = self.get_object(request, pk)

        if not subtask:
            return Response(
                {"message": "SubTask not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        serializer = ProjectSubTaskSerializer(
            subtask,
            context={"request": request}
        )

        return Response(serializer.data)

    # PUT
    def put(self, request, pk):

        return self.update_subtask(request, pk, partial=False)

    # PATCH
    def patch(self, request, pk):

        if "remove" in request.data:

            if (
                request.data.get("remove") is not True or
                set(request.data) != {"remove"}
            ):
                return Response(
                    {
                        "message": (
                            "Use {\"remove\": true} to unassign the developer."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST
                )

            return self.remove_subtask_assignee(request, pk)

        return self.update_subtask(request, pk, partial=True)

    # REMOVE DEVELOPER FROM SUBTASK
    def remove_subtask_assignee(self, request, pk):

        profile = getattr(request.user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""

        allowed_roles = [
            "superadmin",
            "admin",
            "manager",
            "teamleader"
        ]

        if role not in allowed_roles:
            return Response(
                {
                    "message": (
                        "You do not have permission to remove subtask developers."
                    )
                },
                status=status.HTTP_403_FORBIDDEN
            )

        subtask = self.get_object(request, pk)

        if not subtask:
            return Response(
                {
                    "message": (
                        "SubTask not found or you cannot access it."
                    )
                },
                status=status.HTTP_404_NOT_FOUND
            )

        if subtask.assigned_to_id is None:
            return Response(
                {
                    "message": (
                        "This subtask has no assigned developer to remove."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        subtask.assigned_to = None
        subtask.updated_by = request.user

        subtask.save(
            update_fields=[
                "assigned_to",
                "updated_by",
                "updated_at"
            ]
        )

        return Response(
            {
                "message": "Developer removed from subtask successfully."
            },
            status=status.HTTP_200_OK
        )

    # UPDATE SUBTASK
    def update_subtask(self, request, pk, partial):

        subtask = self.get_object(request, pk)

        if not subtask:
            return Response(
                {"message": "SubTask not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        profile = getattr(request.user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""

        # MANAGER, ADMIN AND SUPERADMIN CAN MANAGE SUBTASKS
        if role in ["manager", "admin", "superadmin"]:
            pass

        # DEVELOPER CAN UPDATE ONLY THEIR OWN ASSIGNED SUBTASK
        elif role == "developer":

            if subtask.assigned_to_id != request.user.id:
                return Response(
                    {
                        "message": (
                            "Only the assigned developer can update this subtask."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN
                )

        else:
            return Response(
                {
                    "message": "You do not have permission to update this subtask."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = ProjectSubTaskSerializer(
            subtask,
            data=request.data,
            partial=partial,
            context={"request": request}
        )

        if serializer.is_valid():

            serializer.save(updated_by=request.user)

            return Response(
                {
                    "message": "SubTask updated successfully.",
                    "results": serializer.data
                },
                status=status.HTTP_200_OK
            )

        return Response(
            serializer.errors,
            status=status.HTTP_400_BAD_REQUEST
        )

    # SOFT DELETE SUBTASK
    def delete(self, request, pk):

        subtask = self.get_object(request, pk)

        if not subtask:
            return Response(
                {"message": "SubTask not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        profile = getattr(request.user, "profiles", None)
        role = profile.name.strip().lower() if profile else ""

        if role not in ["superadmin", "admin", "manager"]:
            return Response(
                {
                    "message": "You do not have permission to delete this subtask."
                },
                status=status.HTTP_403_FORBIDDEN
            )

        subtask.is_deleted = True
        subtask.updated_by = request.user

        subtask.save(
            update_fields=[
                "is_deleted",
                "updated_by",
                "updated_at"
            ]
        )

        return Response(
            {
                "message": "SubTask deleted successfully."
            },
            status=status.HTTP_200_OK
        )



class CommonBulkAPIView(APIView):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    MODEL_CONFIG = {
        "users": {
            "model": User,
            "serializer": UserSerializer,
            "update_fields": {
                "username", "first_name", "last_name", "email",
                "profile", "profile_id", "profiles",
                "date_of_birth", "gender", "nationality", "blood_group",
                "communications", "addresses", "phone",
                "permanent_address", "country", "current_address",
                "emergency_contact_name", "emergency_contact_number",
                "emergency_contact_relationship", "status",
            },
        },
        "projects": {
            "model": Project,
            "serializer": ProjectSerializer,
            "update_fields": {
                "title", "description", "type",
                "date_of_completion", "status", "client", "manager",
            },
        },
        "tasks": {
            "model": ProjectTask,
            "serializer": ProjectTaskSerializer,
            "update_fields": {
                "title", "project", "assigned_to",
                "start_date", "completion_date",
                "deadline_date", "status",
            },
        },
        "comments": {
            "model": ProjectTaskcomment,
            "serializer": ProjectTaskCommentSerializer,
            "update_fields": {
                "comment", "project_task", "project",
            },
        },
        "subtasks": {
            "model": ProjectSubTask,
            "serializer": ProjectSubTaskSerializer,
            "update_fields": {
                "title", "description", "project_task",
                "assigned_to", "status",
            },
        },
    }

    @staticmethod
    def get_role(request):
        profile = getattr(request.user, "profiles", None)
        return profile.name.strip().lower() if profile else ""

    @staticmethod
    def get_creator_role(record):
        creator = getattr(record, "created_by", None)

        if not creator:
            return ""

        profile = getattr(creator, "profiles", None)
        return profile.name.strip().lower() if profile else ""

    @staticmethod
    def has_field(model, field_name):
        return any(
            field.name == field_name
            for field in model._meta.fields
        )

    def get_queryset(self, request, model_key, role, action):

        queryset = self.MODEL_CONFIG[model_key]["model"].objects.all()

        # USERS
        if model_key == "users":

            queryset = queryset.filter(is_deleted=False)

            if role in ["superadmin", "admin"]:
                return queryset

            return queryset.filter(pk=request.user.pk)

        # PROJECTS
        if model_key == "projects":

            queryset = queryset.filter(is_deleted=False)

            if role in ["superadmin", "admin"]:
                return queryset

            if role == "manager":
                return queryset.filter(manager=request.user)

            if role == "teamleader":
                return queryset.filter(
                    project_mappings__assign_to=request.user
                ).distinct()

            if role == "developer":
                return queryset.filter(
                    project_mappings__developers=request.user
                ).distinct()

            return queryset.none()

        # TASKS
        if model_key == "tasks":

            queryset = queryset.filter(is_deleted=False)

            if role in ["superadmin", "admin"]:
                return queryset

            if role == "manager":
                return queryset.filter(
                    project__manager=request.user
                )

            if role == "teamleader":
                return queryset.filter(
                    project__project_mappings__assign_to=request.user
                ).distinct()

            if role == "developer":
                return queryset.filter(assigned_to=request.user)

            return queryset.none()

        # COMMENTS
        if model_key == "comments":

            if role == "superadmin":
                return queryset

            return queryset.filter(commented_by=request.user)

        # SUBTASKS
        if model_key == "subtasks":

            queryset = queryset.filter(is_deleted=False)

            if role in ["superadmin", "admin"]:
                return queryset

            # Manager can access subtasks of their own projects
            if role == "manager":
                return queryset.filter(
                    project_task__project__manager=request.user
                ).distinct()

            if role == "teamleader":
                return queryset.filter(
                    project_task__project__project_mappings__assign_to=request.user
                ).distinct()

            if role == "developer":
                return queryset.filter(
                    assigned_to=request.user
                )

            return queryset.none()

        return queryset.none()

    @staticmethod
    def validate_ids(data):

        ids = data.get("ids")

        if not isinstance(ids, list) or not ids:
            return None, Response(
                {"message": "Please provide a non-empty list of IDs."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        parsed_ids = []

        for value in ids:

            if (
                isinstance(value, bool)
                or not str(value).isdigit()
                or int(value) <= 0
            ):
                return None, Response(
                    {"message": "Please provide valid positive numeric IDs."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            parsed_ids.append(int(value))

        if len(set(parsed_ids)) != len(parsed_ids):
            return None, Response(
                {"message": "IDs must not contain duplicates."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return parsed_ids, None

    def get_records(self, request, model_key, role, action, ids):

        queryset = self.get_queryset(
            request, model_key, role, action
        )

        records = list(queryset.filter(pk__in=ids))

        if len(records) != len(ids):
            return None, Response(
                {
                    "message": (
                        "Some records do not exist, are deleted, "
                        "or are not accessible to you."
                    )
                },
                status=status.HTTP_404_NOT_FOUND,
            )

        return records, None

    def check_update_permission(
        self, request, model_key, role, records, update_fields
    ):

        # USER PERMISSIONS
        if model_key == "users" and role == "admin":

            for user in records:

                creator_role = self.get_creator_role(user)

                is_own_user = user.pk == request.user.pk
                is_created_by_admin = (
                    user.created_by_id == request.user.pk
                )

                if creator_role == "superadmin":

                    if update_fields != {"status"}:
                        return Response(
                            {
                                "message": (
                                    "Admin can update only the status "
                                    "of users created by Superadmin."
                                )
                            },
                            status=status.HTTP_403_FORBIDDEN,
                        )

                elif not is_own_user and not is_created_by_admin:

                    return Response(
                        {
                            "message": (
                                "You do not have permission to update this user."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

        # PROJECT PERMISSIONS
        if model_key == "projects":

            if role == "admin":

                for project in records:

                    permission_error = check_project_admin_access(
                        request, project, "update"
                    )

                    if permission_error:
                        return permission_error

            elif role == "teamleader":

                allowed_fields = {"status", "description"}

                if not update_fields.issubset(allowed_fields):
                    return Response(
                        {
                            "message": (
                                "Teamleaders can update only project "
                                "status and description."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

            elif role == "developer":

                if update_fields != {"status"}:
                    return Response(
                        {
                            "message": (
                                "Developers can update only project status."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

            elif role not in ["superadmin", "manager"]:
                return Response(
                    {"message": "You do not have permission to update projects."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        # TASK PERMISSIONS
        if model_key == "tasks":

            if role == "developer" and update_fields != {"status"}:
                return Response(
                    {
                        "message": (
                            "Developers can update only task status."
                        )
                    },
                    status=status.HTTP_403_FORBIDDEN,
                )

            if role == "admin":

                for task in records:

                    if self.get_creator_role(task) == "superadmin":
                        return Response(
                            {
                                "message": (
                                    "Admin cannot update tasks created "
                                    "by Superadmin."
                                )
                            },
                            status=status.HTTP_403_FORBIDDEN,
                        )

        # COMMENT PERMISSIONS
        if model_key == "comments":

            if role not in [
                "superadmin", "admin", "manager", "teamleader", "client"
            ]:
                return Response(
                    {"message": "You do not have permission to update comments."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        # SUBTASK PERMISSIONS
        if model_key == "subtasks":

            if role == "developer":

                if update_fields != {"status"}:
                    return Response(
                        {
                            "message": (
                                "Developers can update only subtask status."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

            elif role not in [
                "superadmin", "admin", "manager", "teamleader"
            ]:
                return Response(
                    {"message": "You do not have permission to update subtasks."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            # Admin cannot update subtasks created by Superadmin
            if role == "admin":

                for subtask in records:

                    if self.get_creator_role(subtask) == "superadmin":
                        return Response(
                            {
                                "message": (
                                    "Admin cannot update subtasks created "
                                    "by Superadmin."
                                )
                            },
                            status=status.HTTP_403_FORBIDDEN,
                        )

        return None

    @staticmethod
    def role_error(model_key, role, action):

        if model_key == "projects":

            if action == "update" and role not in [
                "superadmin", "admin", "manager",
                "teamleader", "developer"
            ]:
                return Response(
                    {"message": "You do not have permission to update projects."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if action == "delete" and role not in [
                "superadmin", "admin"
            ]:
                return Response(
                    {"message": "You do not have permission to delete projects."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if model_key == "tasks":

            if action == "delete" and role not in [
                "superadmin", "admin"
            ]:
                return Response(
                    {"message": "You do not have permission to delete tasks."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if not role:
                return Response(
                    {"message": "User profile not found."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if model_key == "subtasks":

            if action == "update" and role not in [
                "superadmin", "admin", "manager",
                "teamleader", "developer"
            ]:
                return Response(
                    {"message": "You do not have permission to update subtasks."},
                    status=status.HTTP_403_FORBIDDEN,
                )

            if action == "delete" and role not in [
                "superadmin", "admin", "manager", "teamleader"
            ]:
                return Response(
                    {"message": "You do not have permission to delete subtasks."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        if model_key == "users" and action == "delete":

            if role not in ["superadmin", "admin"]:
                return Response(
                    {"message": "You do not have permission to delete users."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        return None

    def post(self, request):

        if not hasattr(request.data, "get"):
            return Response(
                {"message": "Request body must be an object."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if "updates" in request.data:
            return self.bulk_update(request)

        if "ids" in request.data:
            return self.bulk_delete(request)

        return Response(
            {
                "message": (
                    "Provide an 'updates' object and 'ids' list for updates, "
                    "or an 'ids' list for deletion."
                )
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def bulk_update(self, request):

        model_key = request.data.get("model")

        if not isinstance(model_key, str) or not model_key.strip():
            return Response(
                {"message": "Please provide a valid model name."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        model_key = model_key.strip().lower()
        config = self.MODEL_CONFIG.get(model_key)

        if config is None:
            return Response(
                {"message": "Invalid model name."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        role = self.get_role(request)

        permission_error = self.role_error(
            model_key, role, "update"
        )

        if permission_error:
            return permission_error

        updates_data = request.data.get("updates")

        if isinstance(updates_data, list):

            if (
                len(updates_data) != 1
                or not isinstance(updates_data[0], dict)
            ):
                return Response(
                    {
                        "message": (
                            "Provide exactly one update object "
                            "in the 'updates' list."
                        )
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

            update_item = updates_data[0]
            ids_data = {"ids": update_item.get("ids")}

            updates = {
                field: value
                for field, value in update_item.items()
                if field != "ids"
            }

        else:
            ids_data = request.data
            updates = updates_data

        ids, error = self.validate_ids(ids_data)

        if error:
            return error

        if not isinstance(updates, dict) or not updates:
            return Response(
                {
                    "message": (
                        "Provide at least one field in the 'updates' object."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        update_fields = set(updates.keys())

        invalid_fields = update_fields - config["update_fields"]

        if invalid_fields:
            return Response(
                {
                    "message": "These fields cannot be updated.",
                    "fields": sorted(invalid_fields),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Teamleader and Developer can update multiple permitted fields.
        # Other roles retain the original one-field restriction.
        if role not in ["teamleader", "developer"] and len(updates) != 1:
            return Response(
                {
                    "message": (
                        "Provide exactly one field in the 'updates' object."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        for field_name, field_value in updates.items():

            model_field = next(
                (
                    field
                    for field in config["model"]._meta.fields
                    if field.name == field_name
                    or field.attname == field_name
                ),
                None,
            )

            if (
                model_field
                and model_field.unique
                and field_value is not None
                and len(ids) > 1
            ):
                return Response(
                    {
                        "message": (
                            f"Field '{field_name}' must be unique; its shared "
                            "value cannot be applied to multiple records."
                        ),
                        "field": field_name,
                    },
                    status=status.HTTP_400_BAD_REQUEST,
                )

        records, error = self.get_records(
            request, model_key, role, "update", ids
        )

        if error:
            return error

        permission_error = self.check_update_permission(
            request, model_key, role, records, update_fields
        )

        if permission_error:
            return permission_error

        serializers = []
        validation_errors = {}

        try:

            with transaction.atomic():

                for record in records:

                    item_serializer = config["serializer"](
                        record,
                        data=updates,
                        partial=True,
                        context={"request": request},
                    )

                    if not item_serializer.is_valid():
                        validation_errors[str(record.pk)] = (
                            item_serializer.errors
                        )

                    serializers.append(item_serializer)

                if validation_errors:

                    transaction.set_rollback(True)

                else:

                    for item_serializer in serializers:

                        if model_key == "comments":
                            item_serializer.save()
                        else:
                            item_serializer.save(
                                updated_by=request.user
                            )

        except IntegrityError:

            return Response(
                {
                    "message": (
                        "Bulk update violates a database uniqueness "
                        "or integrity constraint."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        if validation_errors:
            return Response(
                {
                    "message": "Bulk update validation failed.",
                    "errors": validation_errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(
            {
                "message": (
                    f"{config['model'].__name__} records updated successfully."
                ),
                "updated_count": len(records),
            },
            status=status.HTTP_200_OK,
        )

    def bulk_delete(self, request):

        model_key = request.data.get("model")

        if not isinstance(model_key, str) or not model_key.strip():
            return Response(
                {"message": "Please provide a valid model name."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        model_key = model_key.strip().lower()
        config = self.MODEL_CONFIG.get(model_key)

        if config is None:
            return Response(
                {"message": "Invalid model name."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        role = self.get_role(request)

        permission_error = self.role_error(
            model_key, role, "delete"
        )

        if permission_error:
            return permission_error

        ids, error = self.validate_ids(request.data)

        if error:
            return error

        records, error = self.get_records(
            request, model_key, role, "delete", ids
        )

        if error:
            return error

        # USER DELETE PERMISSIONS
        if model_key == "users" and role == "admin":

            for user in records:

                if self.get_creator_role(user) == "superadmin":
                    return Response(
                        {
                            "message": (
                                "You do not have permission to delete users "
                                "created by Superadmin."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

                if user.created_by_id != request.user.pk:
                    return Response(
                        {
                            "message": (
                                "Admin can delete only users created by themselves."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

        # PROJECT DELETE PERMISSIONS
        if model_key == "projects" and role == "admin":

            for project in records:

                permission_error = check_project_admin_access(
                    request, project, "delete"
                )

                if permission_error:
                    return permission_error

        # TASK DELETE PERMISSIONS
        if model_key == "tasks" and role == "admin":

            for task in records:

                if self.get_creator_role(task) == "superadmin":
                    return Response(
                        {
                            "message": (
                                "Admin cannot delete tasks created by Superadmin."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

        # SUBTASK DELETE PERMISSIONS
        if model_key == "subtasks" and role == "admin":

            for subtask in records:

                if self.get_creator_role(subtask) == "superadmin":
                    return Response(
                        {
                            "message": (
                                "Admin cannot delete subtasks created by Superadmin."
                            )
                        },
                        status=status.HTTP_403_FORBIDDEN,
                    )

        with transaction.atomic():

            if model_key == "comments":

                for record in records:
                    record.delete()

            else:

                updates = {
                    "is_deleted": True,
                    "updated_at": timezone.now(),
                }

                if self.has_field(config["model"], "updated_by"):
                    updates["updated_by_id"] = request.user.pk

                config["model"].objects.filter(pk__in=ids).update(
                    **updates
                )

        return Response(
            {
                "message": (
                    f"{config['model'].__name__} records deleted successfully."
                ),
                "deleted_count": len(records),
            },
            status=status.HTTP_200_OK,
        )


class ProfilePermissionAPIView(APIView):

    renderer_classes = [JSONRenderer]
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):

        model_names = [
            "user",
            "project",
            "projecttask",
            "projectsubtask",
            "profile",
            "projecttaskcomment"

        ]

        data = {}

        for model_name in model_names:

            permissions = Permission.objects.filter(
                content_type__app_label="users",
                content_type__model=model_name
            ).order_by("id")

            data[model_name] = [
                {
                    "id": permission.id,
                    "label": permission.name,
                    "codename": permission.codename
                }
                for permission in permissions
            ]

        return Response(
            {
                "permissions": data
            },
            status=status.HTTP_200_OK
        )
    
class MetadataAPIView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = getattr(request.user, "profiles", None)

        if not profile or not profile.is_active:
            return Response(
                {"message": "User profile not found or inactive."},
                status=status.HTTP_403_FORBIDDEN
            )

        role = profile.name.strip().lower().replace(" ", "")

        if role not in ["superadmin", "admin","manager"]:
            return Response(
                {"message": "You do not have permission to access metadata."},
                status=status.HTTP_403_FORBIDDEN
            )

        permissions = profile.permissions.all().order_by("codename")

        profiles = Profile.objects.filter(
            is_active=True
        ).order_by("id")

        project_types = ProjectType.objects.filter(
            is_active=True
        ).order_by("id")

        project_statuses = ProjectStatus.objects.filter(
            is_active=True
        ).order_by("id")

        task_statuses = ProjectTaskStatus.objects.filter(
            is_active=True
        ).order_by("id")

        return Response(
            {
                "profile": profile.name,

                "permissions": list(
                    permissions.values_list("codename", flat=True)
                ),

                "user": {
                    "name": "Profile",
                    "total_count": profiles.count(),
                    "items": list(
                        profiles.values("id", "name", "is_default")
                    )
                },

                "project_type": {
                    "name": "Project Type",
                    "total_count": project_types.count(),
                    "items": list(
                        project_types.values("id", "name", "is_default")
                    )
                },

                "project": {
                    "name": "Project Status",
                    "total_count": project_statuses.count(),
                    "items": list(
                        project_statuses.values("id", "name", "is_default")
                    )
                },

                "task": {
                    "name": "Task Status",
                    "total_count": task_statuses.count(),
                    "items": list(
                        task_statuses.values("id", "name", "is_default")
                    )
                }
            },
            status=status.HTTP_200_OK
        )
