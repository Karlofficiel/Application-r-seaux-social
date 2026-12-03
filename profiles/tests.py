from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from accounts.models import User


class ProfileEditTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="profileuser", email="profile@example.com", password="Strong-Pass-24!",
            is_active=True,
        )
        self.client.force_login(self.user)

    def test_invalid_avatar_does_not_save_other_profile_changes(self):
        invalid_image = SimpleUploadedFile("avatar.png", b"not an image", content_type="image/png")
        response = self.client.post(reverse("profiles:edit"), {
            "username": "changedname",
            "display_name": "Changed Name",
            "bio": "Updated bio",
            "avatar": invalid_image,
        })
        self.assertEqual(response.status_code, 400)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "profileuser")
        self.assertEqual(self.user.bio, "")
