from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend
from django.db.models import Q
from django.utils import timezone

class EmailOrUsernameBackend(ModelBackend):
    def user_can_authenticate(self,user):
        if getattr(user,"is_banned",False):return False
        until=getattr(user,"suspended_until",None)
        if until and until>timezone.now():return False
        if until and until<=timezone.now():
            user.suspended_until=None
            user.is_active=True
            user.save(update_fields=["suspended_until","is_active"])
        return super().user_can_authenticate(user)

    def authenticate(self, request, username=None, password=None, **kwargs):
        identifier = username or kwargs.get("email")
        if not identifier or not password:
            return None
        User = get_user_model()
        try:
            user = User.objects.get(Q(email__iexact=identifier) | Q(username__iexact=identifier))
        except User.DoesNotExist:
            User().set_password(password)
            return None
        return user if user.check_password(password) and self.user_can_authenticate(user) else None
