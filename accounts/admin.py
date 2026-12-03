from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User

@admin.register(User)
class VocialaUserAdmin(UserAdmin):
    list_display = ("username", "email", "is_verified", "is_active", "is_banned", "is_staff")
    list_filter = ("is_verified", "is_private", "is_active", "is_staff")
    fieldsets = UserAdmin.fieldsets + (("Vociala", {"fields":("is_verified","bio","avatar","is_private","created_at","is_banned","suspended_until")}),)
    readonly_fields = ("created_at",)
