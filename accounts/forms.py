from django import forms
from django.contrib.auth.forms import AuthenticationForm, PasswordResetForm
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError

User = get_user_model()

class SignUpForm(forms.ModelForm):
    password1 = forms.CharField(label="Mot de passe", widget=forms.PasswordInput(attrs={"autocomplete":"new-password"}), strip=False)
    password2 = forms.CharField(label="Confirmer le mot de passe", widget=forms.PasswordInput(attrs={"autocomplete":"new-password"}), strip=False)
    accept_terms = forms.BooleanField(label="J’accepte les conditions d’utilisation et la politique de confidentialité.")

    class Meta:
        model = User
        fields = ("username", "email")
        labels = {"username":"Nom d’utilisateur", "email":"Adresse e-mail"}
        widgets = {"username":forms.TextInput(attrs={"autocomplete":"username","placeholder":"ex. amina_douala"}),"email":forms.EmailInput(attrs={"autocomplete":"email","placeholder":"vous@exemple.com"})}

    def clean_username(self):
        value = self.cleaned_data["username"].strip()
        if not value.replace("_", "").replace(".", "").isalnum():
            raise ValidationError("Utilisez uniquement des lettres, chiffres, points ou tirets bas.")
        if User.objects.filter(username__iexact=value).exists():
            raise ValidationError("Ce nom d’utilisateur est déjà pris.")
        return value

    def clean_email(self):
        value = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise ValidationError("Un compte utilise déjà cette adresse e-mail.")
        return value

    def clean(self):
        cleaned = super().clean()
        first, second = cleaned.get("password1"), cleaned.get("password2")
        if first and second and first != second:
            self.add_error("password2", "Les deux mots de passe ne correspondent pas.")
        if first:
            try:
                validate_password(first, User(username=cleaned.get("username", ""), email=cleaned.get("email", "")))
            except ValidationError as exc:
                self.add_error("password1", exc)
        return cleaned

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        user.set_password(self.cleaned_data["password1"])
        if commit:
            user.save()
        return user

class EmailLoginForm(AuthenticationForm):
    username = forms.CharField(label="Adresse e-mail ou nom d’utilisateur", widget=forms.TextInput(attrs={"autocomplete":"username","autofocus":True,"placeholder":"Adresse e-mail ou nom d’utilisateur"}))
    password = forms.CharField(label="Mot de passe", strip=False, widget=forms.PasswordInput(attrs={"autocomplete":"current-password","placeholder":"Votre mot de passe"}))

class VocialaPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(label="Adresse e-mail", widget=forms.EmailInput(attrs={"autocomplete":"email","placeholder":"vous@exemple.com"}))
