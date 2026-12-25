from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from django.utils import timezone
from django.utils.html import format_html
from payments.models import Subscription
from .models import (
    Job,
    UserProfile,
    IDCard,
    ResumeFile,
    JobApplication,
    HireRequest,
    Follow,
    Block,
    Notification,
    Conversation,
    Message,
    DeviceToken,
    Report,
)


# --- User & UserProfile Inline + Inspection Inlines ---

class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name = 'User Profile'
    verbose_name_plural = 'Profile'
    fields = (
        'profile_image_preview',
        'bio',
        'skills',
        'profile_picture',
        'google_id',
        'google_email',
        'subscription_plan',
        'is_premium',
        'subscription_active',
        'daily_applications_count',
        'last_application_reset',
        'username_changed_at',
        'last_username_change',
    )
    readonly_fields = (
        'profile_image_preview',
        'google_id',
        'google_email',
        'subscription_plan',
        'is_premium',
        'subscription_active',
        'username_changed_at',
        'last_username_change',
    )

    @admin.display(description='Profile Image Preview')
    def profile_image_preview(self, obj):
        if obj and obj.profile_picture:
            url = str(obj.profile_picture)
            if url.startswith('http://') or url.startswith('https://'):
                return format_html(
                    '<img src="{}" style="height:48px;width:48px;border-radius:50%;object-fit:cover;" />',
                    url,
                )
            return url
        return '-'


class UserJobInline(admin.TabularInline):
    model = Job
    fk_name = 'user'
    extra = 0
    can_delete = False
    show_change_link = True
    verbose_name_plural = 'Posted Jobs'
    fields = ('id', 'title', 'post_type', 'job_type', 'city', 'status', 'applicants_count', 'created_at')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class UserApplicationInline(admin.TabularInline):
    model = JobApplication
    fk_name = 'user'
    extra = 0
    can_delete = False
    show_change_link = True
    verbose_name_plural = 'Job Applications'
    fields = ('id', 'job', 'status', 'applied_date')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class UserSubscriptionInline(admin.TabularInline):
    model = Subscription
    fk_name = 'user'
    extra = 0
    can_delete = False
    show_change_link = True
    verbose_name_plural = 'Subscriptions'
    fields = ('id', 'plan_name', 'amount', 'razorpay_subscription_id', 'status', 'is_active', 'current_end')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


class UserReportTargetInline(admin.TabularInline):
    model = Report
    fk_name = 'reported_user'
    extra = 0
    can_delete = False
    show_change_link = True
    verbose_name_plural = 'Reports Against This User'
    fields = ('id', 'reporter', 'reason', 'status', 'created_at', 'resolved_at')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


# --- User Moderation Actions ---

@admin.action(description="Deactivate selected users")
def deactivate_users(modeladmin, request, queryset):
    safe_qs = queryset.exclude(pk=request.user.pk).exclude(is_superuser=True)
    updated = safe_qs.update(is_active=False)
    skipped = queryset.count() - updated
    msg = f"Deactivated {updated} user(s)."
    if skipped:
        msg += f" Skipped {skipped} superuser/self account(s)."
    modeladmin.message_user(request, msg, level=messages.SUCCESS)


@admin.action(description="Reactivate selected users")
def reactivate_users(modeladmin, request, queryset):
    updated = queryset.update(is_active=True)
    modeladmin.message_user(request, f"Reactivated {updated} user(s).", level=messages.SUCCESS)


@admin.action(description="Grant staff access to selected users")
def grant_staff_access(modeladmin, request, queryset):
    if not request.user.is_superuser:
        modeladmin.message_user(request, "Only superusers can grant staff access.", level=messages.ERROR)
        return
    updated = queryset.update(is_staff=True)
    modeladmin.message_user(request, f"Granted staff access to {updated} user(s).", level=messages.SUCCESS)


@admin.action(description="Remove staff access from selected users")
def revoke_staff_access(modeladmin, request, queryset):
    if not request.user.is_superuser:
        modeladmin.message_user(request, "Only superusers can remove staff access.", level=messages.ERROR)
        return
    safe_qs = queryset.exclude(pk=request.user.pk).exclude(is_superuser=True)
    updated = safe_qs.update(is_staff=False)
    skipped = queryset.count() - updated
    msg = f"Removed staff access from {updated} user(s)."
    if skipped:
        msg += f" Skipped {skipped} superuser/self account(s)."
    modeladmin.message_user(request, msg, level=messages.SUCCESS)


class CustomUserAdmin(BaseUserAdmin):
    inlines = (
        UserProfileInline,
        UserJobInline,
        UserApplicationInline,
        UserSubscriptionInline,
        UserReportTargetInline,
    )
    list_display = (
        'id',
        'username',
        'google_email_display',
        'google_id_display',
        'first_name',
        'profile_image_preview',
        'subscription_plan_display',
        'primary_location_display',
        'is_active',
        'is_staff',
        'is_superuser',
        'date_joined',
    )
    list_filter = (
        'is_staff',
        'is_superuser',
        'is_active',
        'groups',
        'profile__subscription_plan',
        'date_joined',
    )
    search_fields = (
        'username',
        'first_name',
        'last_name',
        'email',
        'profile__google_email',
        'profile__google_id',
    )
    ordering = ('-date_joined',)
    date_hierarchy = 'date_joined'
    actions = [deactivate_users, reactivate_users, grant_staff_access, revoke_staff_access]

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('profile').prefetch_related('id_cards')

    def get_readonly_fields(self, request, obj=None):
        readonly = list(super().get_readonly_fields(request, obj))
        if not request.user.is_superuser:
            readonly.extend(['is_staff', 'is_superuser', 'groups', 'user_permissions', 'last_login', 'date_joined'])
        return tuple(dict.fromkeys(readonly))

    def get_actions(self, request):
        actions = super().get_actions(request)
        if not request.user.is_superuser:
            actions.pop('grant_staff_access', None)
            actions.pop('revoke_staff_access', None)
            actions.pop('delete_selected', None)
        return actions

    def has_delete_permission(self, request, obj=None):
        if not request.user.is_superuser:
            return False
        if obj is not None and obj.pk == request.user.pk:
            return False
        return True

    @admin.display(description='Google Email', ordering='profile__google_email')
    def google_email_display(self, obj):
        profile = getattr(obj, 'profile', None)
        return (profile.google_email if profile and profile.google_email else obj.email) or '-'

    @admin.display(description='Google ID', ordering='profile__google_id')
    def google_id_display(self, obj):
        profile = getattr(obj, 'profile', None)
        return profile.google_id if profile and profile.google_id else '-'

    @admin.display(description='Plan / Role', ordering='profile__subscription_plan')
    def subscription_plan_display(self, obj):
        profile = getattr(obj, 'profile', None)
        return profile.get_subscription_plan_display() if profile else 'Free'

    @admin.display(description='Location')
    def primary_location_display(self, obj):
        cards = list(obj.id_cards.all())
        primary = next((c for c in cards if c.is_primary), cards[0] if cards else None)
        if primary:
            loc = primary.address or primary.nationality
            return (loc[:30] + '...') if loc and len(loc) > 30 else (loc or '-')
        return '-'

    @admin.display(description='Avatar')
    def profile_image_preview(self, obj):
        profile = getattr(obj, 'profile', None)
        if profile and profile.profile_picture:
            url = str(profile.profile_picture)
            if url.startswith('http://') or url.startswith('https://'):
                return format_html(
                    '<img src="{}" style="height:28px;width:28px;border-radius:50%;object-fit:cover;" />',
                    url,
                )
        return '-'


# Re-register UserAdmin
admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)


# --- Job Admin ---

@admin.action(description="Approve / Publish selected jobs (Open)")
def make_jobs_open(modeladmin, request, queryset):
    updated = queryset.update(status='Open')
    modeladmin.message_user(request, f"Published {updated} job(s).", level=messages.SUCCESS)


@admin.action(description="Hide / Unpublish selected jobs (Closed)")
def make_jobs_closed(modeladmin, request, queryset):
    updated = queryset.update(status='Closed')
    modeladmin.message_user(request, f"Closed {updated} job(s).", level=messages.SUCCESS)


@admin.action(description="Mark selected jobs as Suspicious / Suspended")
def mark_jobs_suspended(modeladmin, request, queryset):
    updated = queryset.update(status='Suspended')
    modeladmin.message_user(request, f"Suspended {updated} job(s).", level=messages.WARNING)


@admin.action(description="Reject selected jobs")
def mark_jobs_rejected(modeladmin, request, queryset):
    updated = queryset.update(status='Rejected')
    modeladmin.message_user(request, f"Rejected {updated} job(s).", level=messages.WARNING)


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'title',
        'user',
        'post_type',
        'category',
        'job_type',
        'salary_display',
        'location_summary',
        'is_remote',
        'status',
        'applicants_count',
        'created_at',
    )
    list_filter = (
        'status',
        'post_type',
        'job_type',
        'category',
        'sector',
        'is_remote',
        'created_at',
    )
    search_fields = ('title', 'description', 'location', 'city', 'state', 'pincode', 'user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at', 'applicants_count')
    ordering = ('-created_at',)
    list_select_related = ('user',)
    actions = [make_jobs_open, make_jobs_closed, mark_jobs_suspended, mark_jobs_rejected]
    date_hierarchy = 'created_at'

    @admin.display(description='Location')
    def location_summary(self, obj):
        parts = [p for p in (obj.city, obj.state) if p]
        return ', '.join(parts) if parts else (obj.location or '-')


# --- Job Application Admin ---

@admin.register(JobApplication)
class JobApplicationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'job', 'employer_username', 'status', 'applied_date')
    list_filter = (
        'status',
        'applied_date',
        ('job', admin.RelatedOnlyFieldListFilter),
        ('user', admin.RelatedOnlyFieldListFilter),
    )
    search_fields = ('user__username', 'user__email', 'job__title', 'job__user__username', 'cover_letter')
    readonly_fields = ('applied_date',)
    ordering = ('-applied_date',)
    list_select_related = ('user', 'job', 'job__user')
    actions = None  # Prevent accidental bulk status changes
    date_hierarchy = 'applied_date'

    @admin.display(description='Employer', ordering='job__user__username')
    def employer_username(self, obj):
        return obj.job.user.username if obj.job and obj.job.user else '-'


# --- Hire Request Admin ---

@admin.register(HireRequest)
class HireRequestAdmin(admin.ModelAdmin):
    list_display = ('id', 'requester', 'seeker', 'job', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at')
    search_fields = ('requester__username', 'seeker__username', 'job__title', 'message')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)
    list_select_related = ('requester', 'seeker', 'job')
    date_hierarchy = 'created_at'


# --- Report Admin (Moderation) ---

@admin.action(description="Mark selected reports as Under Review")
def mark_reports_reviewing(modeladmin, request, queryset):
    updated = queryset.update(status='reviewing', moderator=request.user)
    modeladmin.message_user(request, f"Marked {updated} report(s) as Under Review.", level=messages.INFO)


@admin.action(description="Mark selected reports as Resolved")
def mark_reports_resolved(modeladmin, request, queryset):
    updated = queryset.update(status='resolved', moderator=request.user, resolved_at=timezone.now())
    modeladmin.message_user(request, f"Marked {updated} report(s) as Resolved.", level=messages.SUCCESS)


@admin.action(description="Mark selected reports as Dismissed")
def mark_reports_dismissed(modeladmin, request, queryset):
    updated = queryset.update(status='dismissed', moderator=request.user, resolved_at=timezone.now())
    modeladmin.message_user(request, f"Dismissed {updated} report(s).", level=messages.INFO)


@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'reporter',
        'content_type',
        'target_summary',
        'reason',
        'status',
        'moderator',
        'created_at',
        'resolved_at',
    )
    list_filter = ('status', 'reason', 'content_type', 'created_at')
    search_fields = (
        'reporter__username',
        'reported_user__username',
        'reported_job__title',
        'description',
        'moderator_notes',
    )
    ordering = ('-created_at',)
    list_select_related = ('reporter', 'reported_user', 'reported_job', 'moderator')
    date_hierarchy = 'created_at'
    actions = [mark_reports_reviewing, mark_reports_resolved, mark_reports_dismissed]
    readonly_fields = (
        'reporter',
        'content_type',
        'reported_user',
        'reported_job',
        'reported_message',
        'created_at',
        'updated_at',
    )
    fieldsets = (
        ('Report Details', {
            'fields': (
                'reporter',
                'content_type',
                'reason',
                'description',
                'created_at',
                'updated_at',
            )
        }),
        ('Reported Target', {
            'fields': (
                'reported_user',
                'reported_job',
                'reported_message',
            )
        }),
        ('Moderation Actions', {
            'fields': (
                'status',
                'moderator',
                'moderator_notes',
                'resolved_at',
            )
        }),
    )

    def save_model(self, request, obj, form, change):
        if obj.status in ('reviewing', 'resolved', 'dismissed') and not obj.moderator:
            obj.moderator = request.user
        if obj.status in ('resolved', 'dismissed') and not obj.resolved_at:
            obj.resolved_at = timezone.now()
        super().save_model(request, obj, form, change)

    @admin.display(description='Target')
    def target_summary(self, obj):
        if obj.content_type == 'user' and obj.reported_user:
            return f"User: {obj.reported_user.username}"
        elif obj.content_type == 'job' and obj.reported_job:
            return f"Job: {obj.reported_job.title[:30]}"
        elif obj.content_type == 'message' and obj.reported_message:
            return f"Msg: {obj.reported_message.content[:30]}..."
        return "-"


# --- Notification Admin ---

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('id', 'recipient', 'sender', 'notification_type', 'title', 'read', 'created_at')
    list_filter = ('notification_type', 'read', 'created_at')
    search_fields = ('recipient__username', 'sender__username', 'title', 'message')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
    list_select_related = ('recipient', 'sender')
    date_hierarchy = 'created_at'


# --- Chat & Messaging Admin ---

class ConversationMessageInline(admin.TabularInline):
    model = Message
    extra = 0
    can_delete = False
    fields = ('id', 'sender', 'content', 'message_type', 'is_read', 'created_at')
    readonly_fields = fields

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ('id', 'display_participants', 'message_count', 'created_at', 'updated_at')
    list_filter = ('created_at', 'updated_at')
    search_fields = ('participants__username',)
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-updated_at',)
    inlines = (ConversationMessageInline,)

    def has_delete_permission(self, request, obj=None):
        return False

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)
        return actions

    @admin.display(description='Participants')
    def display_participants(self, obj):
        return ", ".join([u.username for u in obj.participants.all()])

    @admin.display(description='Messages')
    def message_count(self, obj):
        return obj.messages.count()


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'conversation',
        'sender',
        'participants_display',
        'short_content',
        'is_read',
        'message_type',
        'created_at',
    )
    list_filter = ('is_read', 'message_type', 'created_at')
    search_fields = ('sender__username', 'conversation__participants__username', 'content')
    readonly_fields = ('conversation', 'sender', 'content', 'message_type', 'attachment_url', 'is_read', 'read_at', 'created_at', 'updated_at')
    ordering = ('-created_at',)
    list_select_related = ('conversation', 'sender')
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)
        return actions

    @admin.display(description='Participants')
    def participants_display(self, obj):
        return ", ".join([u.username for u in obj.conversation.participants.all()])

    @admin.display(description='Content')
    def short_content(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content


# --- Device Tokens ---

@admin.register(DeviceToken)
class DeviceTokenAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'token_preview', 'device_type', 'created_at', 'updated_at')
    list_filter = ('device_type', 'created_at')
    search_fields = ('user__username', 'token')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-updated_at',)

    @admin.display(description='Token')
    def token_preview(self, obj):
        return f"{obj.token[:20]}..." if len(obj.token) > 20 else obj.token


# --- IDCard & ResumeFile ---

@admin.register(IDCard)
class IDCardAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'name', 'gender', 'nationality', 'is_primary', 'created_at')
    list_filter = ('gender', 'is_primary', 'created_at')
    search_fields = ('user__username', 'name', 'phone_number', 'nationality')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)


@admin.register(ResumeFile)
class ResumeFileAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'file_name', 'file_url', 'is_default', 'uploaded_at')
    list_filter = ('is_default', 'uploaded_at')
    search_fields = ('user__username', 'file_name', 'file_url')
    readonly_fields = ('uploaded_at',)
    ordering = ('-uploaded_at',)


# --- Follow & Block ---

@admin.register(Follow)
class FollowAdmin(admin.ModelAdmin):
    list_display = ('id', 'follower', 'following', 'created_at')
    search_fields = ('follower__username', 'following__username')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)


@admin.register(Block)
class BlockAdmin(admin.ModelAdmin):
    list_display = ('id', 'blocker', 'blocked', 'created_at')
    search_fields = ('blocker__username', 'blocked__username')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)
