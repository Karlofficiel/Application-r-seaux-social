from django.contrib import admin
from .models import Report,AuditLog,LoginEvent,UserSession,PlatformSetting,Announcement,BlockedIP

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    list_display=("id","reason","reporter","status","moderator","created_at")
    list_filter=("status","created_at")
    search_fields=("reason","details","reporter__username")

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display=("action","actor","target","ip_address","created_at")
    readonly_fields=("actor","action","target","ip_address","metadata","created_at")
    def has_add_permission(self,request,obj=None):return False
    def has_change_permission(self,request,obj=None):return False
    def has_delete_permission(self,request,obj=None):return False

admin.site.register([LoginEvent,UserSession,PlatformSetting,Announcement,BlockedIP])
