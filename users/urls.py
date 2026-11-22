
from django.urls import path, re_path
from django.http import JsonResponse

from . import views
from .views import ProfileListView, ProjectTaskCommentListCreateAPIView


# Custom response for incorrect API URLs
def api_not_found(request):
    return JsonResponse(
        {
            "message": "Invalid API URL. Please check the endpoint and try again."
        },
        status=404
    )


urlpatterns = [

    # USER URLS

    path(
        "users/",
        views.UserListCreateView.as_view(),
        name="user-list-create"
    ),

    path(
        "users/restore/",
        views.UserRestoreView.as_view(),
        name="user-restore"
    ),

    path(
        "users/<str:pk>/",
        views.UserDetailView.as_view(),
        name="user-detail"
    ),

    # AUTHENTICATION URLS

    path("login/", views.LoginView.as_view(), name="login"),

    path("send-otp/", views.SendOTPView.as_view(), name="send-otp"),

    path("verify-otp/", views.VerifyOTPView.as_view(), name="verify-otp"),

    path(
        "forgot-password/",
        views.ForgotPasswordView.as_view(),
        name="forgot-password"
    ),

    path(
        "reset-password/",
        views.ResetPasswordView.as_view(),
        name="reset-password"
    ),

    # CLIENT URLS

    path(
        "clients/",
        views.ClientListCreateAPIView.as_view(),
        name="client-list-create"
    ),

    path(
        "clients/restore/<int:pk>/",
        views.ClientRestoreView.as_view(),
        name="client-restore"
    ),

    path(
        "clients/restore/",
        views.ClientRestoreView.as_view(),
        name="client-bulk-restore"
    ),

    path(
        "clients/<str:pk>/",
        views.ClientDetailAPIView.as_view(),
        name="client-detail"
    ),

    # PROJECT URLS

    path(
        "projects/",
        views.ProjectListCreateView.as_view(),
        name="project-list-create"
    ),

    path(
        "projects/restore/<int:pk>/",
        views.ProjectRestoreView.as_view(),
        name="project-restore"
    ),

    path(
        "projects/restore/",
        views.ProjectRestoreView.as_view(),
        name="project-bulk-restore"
    ),

    path(
        "projects/<str:pk>/",
        views.ProjectDetailView.as_view(),
        name="project-detail"
    ),

    # PROJECT ATTACHMENT URLS

    path(
        "projects/<int:project_id>/attachements/",
        views.ProjectAttachementListCreateView.as_view(),
        name="project-attachement-list-create"
    ),

    path(
        "projects/<int:project_id>/attachements/<int:attachement_id>/",
        views.ProjectAttachementDetailView.as_view(),
        name="project-attachement-detail"
    ),

    # PROFILE URLS

    path(
        "profiles/",
        ProfileListView.as_view(),
        name="profile-list-create"
    ),

    path(
        "profiles/<str:pk>/",
        views.ProfileDetailView.as_view(),
        name="profile-detail"
    ),

    # PROJECT TASK URLS

    path(
        "project-tasks/",
        views.ProjectTaskListCreateAPIView.as_view(),
        name="project-task-list-create"
    ),

    path(
        "project-tasks/restore/",
        views.ProjectTaskRestoreView.as_view(),
        name="project-task-bulk-restore"
    ),

    path(
        "project-tasks/<str:pk>/",
        views.ProjectTaskDetailAPIView.as_view(),
        name="project-task-detail"
    ),

    # PROJECT TASK COMMENT URLS

    path(
        "project-task-comments/",
        ProjectTaskCommentListCreateAPIView.as_view(),
        name="project-task-comment-list-create"
    ),

    path(
        "project-task-comments/<str:pk>/",
        views.ProjectTaskCommentDetailAPIView.as_view(),
        name="project-task-comment-detail"
    ),

    # INVALID API URL - KEEP THIS AT THE END

    re_path(
        r"^.*$",
        api_not_found,
        name="api-not-found"
    ),

]
