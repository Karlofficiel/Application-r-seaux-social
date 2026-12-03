from django.test import TestCase,override_settings
from django.core import mail
from django.urls import reverse
from .models import User
from .forms import SignUpForm

@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AccountFlowTests(TestCase):
    def test_signup_requires_terms_and_matching_passwords(self):
        form=SignUpForm(data={"username":"amina","email":"amina@example.com","password1":"Strong-Pass-24!","password2":"different","accept_terms":"on"})
        self.assertFalse(form.is_valid())
        self.assertIn("password2",form.errors)
    def test_signup_activates_and_signs_in_without_email_confirmation(self):
        response=self.client.post(reverse("accounts:signup"),{"username":"amina","email":"amina@example.com","password1":"Strong-Pass-24!","password2":"Strong-Pass-24!","accept_terms":"on"})
        self.assertRedirects(response,reverse("core:home"))
        user=User.objects.get(username="amina")
        self.assertTrue(user.is_active)
        self.assertEqual(int(self.client.session["_auth_user_id"]),user.pk)
        self.assertEqual(mail.outbox,[])
    def test_signup_returns_to_the_public_page_that_invited_registration(self):
        response=self.client.post(reverse("accounts:signup"),{"username":"amina","email":"amina@example.com","password1":"Strong-Pass-24!","password2":"Strong-Pass-24!","accept_terms":"on","next":"/recherche/"})
        self.assertRedirects(response,"/recherche/")
    def test_login_redirects_to_feed_for_active_user(self):
        user=User.objects.create_user(username="amina",email="amina@example.com",password="Strong-Pass-24!",is_active=True)
        response=self.client.post(reverse("accounts:login"),{"username":user.email,"password":"Strong-Pass-24!"})
        self.assertRedirects(response,reverse("core:home"))
