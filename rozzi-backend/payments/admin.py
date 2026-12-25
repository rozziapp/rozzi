from django.contrib import admin
from .models import RazorpayPlanMapping, Subscription, PaymentLog


class PaymentStatusListFilter(admin.SimpleListFilter):
    title = 'payment outcome'
    parameter_name = 'outcome'

    def lookups(self, request, model_admin):
        return (
            ('successful', 'Successful (captured / success)'),
            ('failed', 'Failed'),
            ('pending', 'Pending (created / authorized)'),
            ('refunded', 'Refunded'),
        )

    def queryset(self, request, queryset):
        val = self.value()
        if val == 'successful':
            return queryset.filter(status__in=['captured', 'success'])
        if val == 'failed':
            return queryset.filter(status='failed')
        if val == 'pending':
            return queryset.filter(status__in=['pending', 'created', 'authorized'])
        if val == 'refunded':
            return queryset.filter(status='refunded')
        return queryset


@admin.register(RazorpayPlanMapping)
class RazorpayPlanMappingAdmin(admin.ModelAdmin):
    list_display = ('id', 'plan_name', 'razorpay_plan_id', 'amount', 'created_at')
    search_fields = ('plan_name', 'razorpay_plan_id')
    readonly_fields = ('created_at',)
    ordering = ('amount',)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'plan_name',
        'amount',
        'razorpay_subscription_id',
        'status',
        'is_active',
        'cancellation_status',
        'current_start',
        'current_end',
        'created_at',
    )
    list_filter = ('status', 'is_active', 'plan_name', 'created_at')
    search_fields = (
        'user__username',
        'user__email',
        'razorpay_subscription_id',
        'razorpay_customer_id',
    )
    readonly_fields = (
        'user',
        'plan_name',
        'amount',
        'razorpay_subscription_id',
        'razorpay_customer_id',
        'status',
        'is_active',
        'current_start',
        'current_end',
        'created_at',
        'updated_at',
    )
    ordering = ('-created_at',)
    list_select_related = ('user',)
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        # Subscriptions must originate from Razorpay API / webhooks
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)
        return actions

    @admin.display(description='Cancellation Status')
    def cancellation_status(self, obj):
        if obj.status == 'cancelled' and obj.is_active:
            return 'Cancelled (Active Until Cycle End)'
        if obj.status == 'cancelled':
            return 'Cancelled'
        if obj.is_active:
            return 'Auto-Renewing'
        return obj.status.title()


@admin.register(PaymentLog)
class PaymentLogAdmin(admin.ModelAdmin):
    list_display = (
        'id',
        'user',
        'amount',
        'status',
        'razorpay_payment_id',
        'razorpay_order_id',
        'razorpay_subscription_id',
        'created_at',
    )
    list_filter = (PaymentStatusListFilter, 'status', 'created_at')
    search_fields = (
        'user__username',
        'user__email',
        'razorpay_payment_id',
        'razorpay_order_id',
        'subscription__razorpay_subscription_id',
    )
    exclude = ('razorpay_signature',)
    readonly_fields = (
        'user',
        'subscription',
        'razorpay_payment_id',
        'razorpay_order_id',
        'amount',
        'status',
        'created_at',
    )
    ordering = ('-created_at',)
    list_select_related = ('user', 'subscription')
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)
        return actions

    @admin.display(description='Subscription ID', ordering='subscription__razorpay_subscription_id')
    def razorpay_subscription_id(self, obj):
        return obj.subscription.razorpay_subscription_id if obj.subscription else '-'
