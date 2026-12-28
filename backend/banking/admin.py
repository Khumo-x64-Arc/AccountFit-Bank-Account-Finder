from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import AccountOption, FinancialProfile, Payment, QualifyingOption, SavedOption, Subscription, User


@admin.register(User)
class EmailUserAdmin(UserAdmin):
    ordering = ["email"]
    list_display = ["email", "first_name", "is_staff", "date_joined"]
    search_fields = ["email", "first_name"]
    fieldsets = [(None, {"fields": ["email", "password"]}), ("Name", {"fields": ["first_name", "last_name"]}),
                 ("Access", {"fields": ["is_active", "is_staff", "is_superuser", "groups", "user_permissions"]})]
    add_fieldsets = [(None, {"fields": ["email", "first_name", "password1", "password2"]})]


@admin.register(AccountOption)
class AccountOptionAdmin(admin.ModelAdmin):
    list_display = ["name", "bank", "min_annual_income", "monthly_fee", "needs_credit_card"]
    list_filter = ["bank", "needs_credit_card"]
    search_fields = ["name", "bank"]


@admin.register(FinancialProfile)
class FinancialProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "income", "level", "current_account", "updated_at"]
    search_fields = ["user__email"]


@admin.register(QualifyingOption)
class QualifyingOptionAdmin(admin.ModelAdmin):
    list_display = ["user", "rank", "account", "net", "monthly_fee", "rewards", "calculated_at"]
    list_filter = ["account__bank"]
    search_fields = ["user__email", "account__name"]
    list_select_related = ["user", "account"]


admin.site.register(SavedOption)


class PaymentInline(admin.TabularInline):
    model = Payment
    extra = 0
    can_delete = False
    readonly_fields = ["payfast_id", "amount", "received_at"]


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ["user", "status", "amount", "paid_until", "created_at"]
    list_filter = ["status"]
    readonly_fields = ["reference", "token"]
    inlines = [PaymentInline]
