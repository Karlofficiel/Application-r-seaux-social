from django.test import TestCase
from django.urls import reverse
from django.contrib.auth.models import Group
from accounts.models import User
from notifications.models import Notification
from moderation.models import Announcement

class DashboardPermissionTests(TestCase):
    def test_dashboard_is_restricted_to_superusers(self):
        regular=User.objects.create_user(username="member",email="member@example.com",password="Strong-Pass-24!",is_active=True)
        self.client.force_login(regular)
        self.assertEqual(self.client.get(reverse("dashboard_admin:index")).status_code,302)
    def test_superuser_can_open_dashboard(self):
        admin=User.objects.create_superuser(username="admin",email="admin@example.com",password="Strong-Pass-24!")
        self.client.force_login(admin)
        self.assertEqual(self.client.get(reverse("dashboard_admin:index")).status_code,200)

    def test_announcement_can_target_one_group(self):
        admin=User.objects.create_superuser(username="admin2",email="admin2@example.com",password="Strong-Pass-24!")
        target=User.objects.create_user(username="target",email="target@example.com",password="Strong-Pass-24!",is_active=True)
        other=User.objects.create_user(username="other",email="other@example.com",password="Strong-Pass-24!",is_active=True)
        group=Group.objects.create(name="Moderators")
        target.groups.add(group)
        self.client.force_login(admin)
        response=self.client.post(reverse("dashboard_admin:announcement"),{"title":"Info","body":"Message réservé","audience":f"group:{group.pk}"})
        self.assertEqual(response.status_code,302)
        self.assertEqual(Announcement.objects.get().audience,f"group:{group.pk}")
        self.assertTrue(Notification.objects.filter(recipient=target,kind=Notification.Kind.ANNOUNCEMENT).exists())
        self.assertFalse(Notification.objects.filter(recipient=other,kind=Notification.Kind.ANNOUNCEMENT).exists())
