from django.urls import path
from rest_framework_simplejwt.views import (
    TokenRefreshView,
)
from payments.views import UserSubscriptionDetailView

from .views import (
    JobListCreateView, 
    JobDetailView, 
    JobApplicationCreateView,
    JobApplicationListView,
    JobApplicationUpdateView,
    JobUpdateView,
    UserJobListView,
    UserApplicationListView,
    UserJobPreferencesView,
    job_statistics,
    UserProfileView,
    DeleteAccountView,
    IDCardListView,
    IDCardDetailView,
    PhotoUploadView,
    ProfilePhotoUploadView,
    ResumeUploadView,
    ResumeFileListView,
    ResumeFileDetailView,
    GetResumeSignedUrlView,
    HireRequestCreateView,
    HireRequestListView,
    SeekerHireRequestListView,
    RequesterHireRequestListView,
    HireRequestUpdateView,
    UserProfileDetailView,
    UserSearchView,
    FollowView,
    FollowStatusView,
    FollowedUsersView,
    BlockView,
    BlockStatusView,
    BlockedUsersView,
    health_check,
    health_check_db,
    NotificationListView,
    NotificationDetailView,
    NotificationMarkAllReadView,
    NotificationClearAllView,
    GoogleAuthView,
    SetUsernameView,
    CheckUsernameView,
    ConversationListView,
    ConversationDetailView,
    MessageListView,
    MessageCreateView,
    ConversationCreateView,
    MarkMessagesReadView,
    CanSendMessageView,
    DeviceTokenRegisterView,
    DeviceTokenUnregisterView,
    ReportCreateView
)

urlpatterns = [
    # Health check endpoints
    path('health/', health_check, name='health_check'),
    path('health/db/', health_check_db, name='health_check_db'),
    
    # Authentication endpoints
    path('auth/google/', GoogleAuthView.as_view(), name='google_auth'),
    path('auth/set-username/', SetUsernameView.as_view(), name='set_username'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('me/', UserProfileView.as_view(), name='user_profile'),
    path('me/delete/', DeleteAccountView.as_view(), name='delete-account'),
    path('me/subscription/', UserSubscriptionDetailView.as_view(), name='me-subscription'),
    
    # ID Card endpoints
    path('id-cards/', IDCardListView.as_view(), name='id-card-list'),
    path('id-cards/<int:pk>/', IDCardDetailView.as_view(), name='id-card-detail'),
    path('upload-photo/', PhotoUploadView.as_view(), name='upload-photo'),
    path('upload-profile-photo/', ProfilePhotoUploadView.as_view(), name='upload-profile-photo'),
    
    # Resume File endpoints
    path('upload-resume/', ResumeUploadView.as_view(), name='upload-resume'),
    path('resume-files/', ResumeFileListView.as_view(), name='resume-file-list'),
    path('resume-files/<int:pk>/', ResumeFileDetailView.as_view(), name='resume-file-detail'),
    path('resume-files/signed-url/', GetResumeSignedUrlView.as_view(), name='resume-signed-url'),
    
    # Job endpoints
    path('jobs/', JobListCreateView.as_view(), name='job-list-create'),
    path('jobs/<int:pk>/', JobDetailView.as_view(), name='job-detail'),
    path('jobs/<int:pk>/update/', JobUpdateView.as_view(), name='job-update'),
    path('jobs/<int:job_id>/apply/', JobApplicationCreateView.as_view(), name='job-apply'),
    path('jobs/<int:job_id>/applications/', JobApplicationListView.as_view(), name='job-applications'),
    
    # Application endpoints
    path('applications/<int:pk>/update/', JobApplicationUpdateView.as_view(), name='application-update'),
    
    # User-specific endpoints
    path('jobs/my-posts/', UserJobListView.as_view(), name='user-jobs'),
    path('jobs/my-preferences/', UserJobPreferencesView.as_view(), name='user-job-preferences'),
    path('applications/', UserApplicationListView.as_view(), name='user-applications'),
    path('statistics/', job_statistics, name='job-statistics'),
    
        # Hire Request endpoints
    path('hire-requests/', HireRequestCreateView.as_view(), name='hire-request-create'),
    path('hire-requests/all/', HireRequestListView.as_view(), name='hire-request-list'),
    path('hire-requests/received/', SeekerHireRequestListView.as_view(), name='hire-request-received'),
    path('hire-requests/sent/', RequesterHireRequestListView.as_view(), name='hire-request-sent'),
    path('hire-requests/<int:pk>/update/', HireRequestUpdateView.as_view(), name='hire-request-update'),
    
    # User Profile and Follow endpoints
    path('users/<str:user_id>/profile/', UserProfileDetailView.as_view(), name='user-profile-detail'),
    path('users/search/', UserSearchView.as_view(), name='user-search'),
    path('users/<str:user_id>/follow/', FollowView.as_view(), name='follow-user'),
    path('users/<str:user_id>/follow-status/', FollowStatusView.as_view(), name='follow-status'),
    path('users/followed/', FollowedUsersView.as_view(), name='followed-users'),
    path('users/<str:user_id>/block/', BlockView.as_view(), name='block-user'),
    path('users/<str:user_id>/block-status/', BlockStatusView.as_view(), name='block-status'),
    path('users/blocked/', BlockedUsersView.as_view(), name='blocked-users'),
    
    # Notification endpoints
    path('notifications/', NotificationListView.as_view(), name='notification-list'),
    path('notifications/<int:pk>/', NotificationDetailView.as_view(), name='notification-detail'),
    path('notifications/mark-all-read/', NotificationMarkAllReadView.as_view(), name='notification-mark-all-read'),
    path('notifications/clear-all/', NotificationClearAllView.as_view(), name='notification-clear-all'),
    path('notifications/register-device/', DeviceTokenRegisterView.as_view(), name='device-register'),
    path('notifications/unregister-device/', DeviceTokenUnregisterView.as_view(), name='device-unregister'),
    
    # Username availability check
    path('check-username/', CheckUsernameView.as_view(), name='check-username'),
    
    # Messaging endpoints
    path('conversations/', ConversationListView.as_view(), name='conversation-list'),
    path('conversations/<int:pk>/', ConversationDetailView.as_view(), name='conversation-detail'),
    path('conversations/<int:conversation_id>/messages/', MessageListView.as_view(), name='message-list'),
    path('conversations/<int:conversation_id>/mark-read/', MarkMessagesReadView.as_view(), name='mark-messages-read'),
    path('conversations/create/', ConversationCreateView.as_view(), name='conversation-create'),
    path('messages/send/', MessageCreateView.as_view(), name='message-send'),
    path('users/<str:user_id>/can-send-message/', CanSendMessageView.as_view(), name='can-send-message'),
    
    # Reports / Moderation endpoint
    path('reports/', ReportCreateView.as_view(), name='report-create'),
]

