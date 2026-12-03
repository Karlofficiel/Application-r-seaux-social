from django import forms
from .models import Post, Comment

class PostForm(forms.ModelForm):
    class Meta:
        model=Post;fields=["text","audience","location"]
        widgets={"text":forms.Textarea(attrs={"rows":4,"placeholder":"Quoi de neuf ?","maxlength":5000}),"location":forms.TextInput(attrs={"placeholder":"Ajouter une localisation"})}
    def clean(self):
        data=super().clean()
        if not data.get("text") and not self.files.getlist("images") and not (self.instance.pk and self.instance.media.exists()):raise forms.ValidationError("Ajoutez un texte ou au moins une image.")
        if len(self.files.getlist("images"))>8:raise forms.ValidationError("Vous pouvez ajouter jusqu’à 8 images.")
        return data

class CommentForm(forms.ModelForm):
    class Meta:
        model=Comment;fields=["text"];widgets={"text":forms.TextInput(attrs={"placeholder":"Écrire un commentaire…","maxlength":2000})}
