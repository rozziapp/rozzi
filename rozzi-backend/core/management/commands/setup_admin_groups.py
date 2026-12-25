from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission


class Command(BaseCommand):
    help = 'Sets up default admin permission groups (Super Admin, Moderator, Support)'

    def handle(self, *args, **options):
        self.stdout.write("Setting up admin permission groups...")

        # 1. Super Admin (all permissions)
        super_admin_group, created = Group.objects.get_or_create(name='Super Admin')
        all_permissions = Permission.objects.all()
        super_admin_group.permissions.set(all_permissions)
        self.stdout.write(self.style.SUCCESS(
            f"{'[Created]' if created else '[Updated]'} Super Admin group with {all_permissions.count()} permissions."
        ))

        # 2. Moderator (Manage users, jobs, and reports; inspect chats/applications without destructive access)
        moderator_group, created = Group.objects.get_or_create(name='Moderator')
        moderator_perms_codenames = [
            # Reports
            'view_report', 'change_report',
            # Users (activate/deactivate via CustomUserAdmin; staff/superuser fields locked to superuser)
            'view_user', 'change_user', 'view_userprofile',
            # Jobs (approve/close/suspend/reject)
            'view_job', 'change_job',
            # Inspection only
            'view_jobapplication',
            'view_hirerequest',
            'view_message',
            'view_conversation',
            'view_notification',
            'view_idcard',
            'view_resumefile',
            'view_block',
            'view_follow',
        ]
        moderator_perms = Permission.objects.filter(codename__in=moderator_perms_codenames)
        moderator_group.permissions.set(moderator_perms)
        self.stdout.write(self.style.SUCCESS(
            f"{'[Created]' if created else '[Updated]'} Moderator group with {moderator_perms.count()} permissions."
        ))

        # 3. Support (View-only for Users, Jobs, Applications, Subscriptions, Payments, Reports)
        support_group, created = Group.objects.get_or_create(name='Support')
        support_perms_codenames = [
            'view_user', 'view_userprofile',
            'view_job',
            'view_jobapplication',
            'view_hirerequest',
            'view_idcard',
            'view_resumefile',
            'view_subscription',
            'view_paymentlog',
            'view_razorpayplanmapping',
            'view_report',
            'view_notification',
        ]
        support_perms = Permission.objects.filter(codename__in=support_perms_codenames)
        support_group.permissions.set(support_perms)
        self.stdout.write(self.style.SUCCESS(
            f"{'[Created]' if created else '[Updated]'} Support group with {support_perms.count()} permissions."
        ))

        self.stdout.write(self.style.SUCCESS("All admin groups configured successfully!"))
