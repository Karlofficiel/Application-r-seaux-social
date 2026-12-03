from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.views import LoginView, PasswordResetView, PasswordResetDoneView, PasswordResetConfirmView, PasswordResetCompleteView
from django.utils.decorators import method_decorator
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django_ratelimit.decorators import ratelimit
from .forms import SignUpForm, EmailLoginForm, VocialaPasswordResetForm
from .models import User
from moderation.models import PlatformSetting

@ratelimit(key="ip", rate="10/h", method="POST", block=True)
def signup(request):
    if request.user.is_authenticated:
        return redirect("core:home")
    config=PlatformSetting.objects.filter(key="platform").values_list("value",flat=True).first() or {}
    if not config.get("registrations", True):
        return render(request,"accounts/registrations_closed.html",status=403)
    next_url=request.POST.get("next",request.GET.get("next",""))
    form = SignUpForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request,user,backend="accounts.backends.EmailOrUsernameBackend")
        messages.success(request,"Bienvenue sur Vociala ! Votre compte est prêt.")
        if next_url and url_has_allowed_host_and_scheme(next_url,allowed_hosts={request.get_host()},require_https=request.is_secure()):
            return redirect(next_url)
        return redirect("core:home")
    return render(request, "accounts/signup.html", {"form":form,"next":next_url})

class VocialaLoginView(LoginView):
    template_name = "accounts/login.html"
    authentication_form = EmailLoginForm
    redirect_authenticated_user = True

    @method_decorator(ratelimit(key="ip", rate="10/15m", method="POST", block=True))
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        response = super().form_valid(form)
        self.request.session.set_expiry(1209600 if self.request.POST.get("remember") else 0)
        return response

class LimitedPasswordResetView(PasswordResetView):
    @method_decorator(ratelimit(key="ip", rate="5/h", method="POST", block=True))
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)

    template_name = "registration/password_reset_form.html"
    email_template_name = "accounts/email/password_reset.txt"
    html_email_template_name = "accounts/email/password_reset.html"
    subject_template_name = "accounts/email/password_reset_subject.txt"
    form_class = VocialaPasswordResetForm
    success_url = reverse_lazy("accounts:password_reset_done")

class StyledPasswordResetDoneView(PasswordResetDoneView):
    template_name = "registration/password_reset_done.html"

class StyledPasswordResetConfirmView(PasswordResetConfirmView):
    template_name = "registration/password_reset_confirm.html"
    success_url = reverse_lazy("accounts:password_reset_complete")

class StyledPasswordResetCompleteView(PasswordResetCompleteView):
    template_name = "registration/password_reset_complete.html"


def username_availability(request):
    username = request.GET.get("username", "").strip()
    valid_format = bool(username) and len(username) <= 150 and username.replace("_", "").replace(".", "").isalnum()
    existing = User.objects.filter(username__iexact=username)
    if request.user.is_authenticated: existing = existing.exclude(pk=request.user.pk)
    available = valid_format and not existing.exists()
    return JsonResponse({"available": available, "valid": valid_format})

