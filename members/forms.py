from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Profile

class SignupForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(choices=[("Tenant", "Tenant"), ("Owner", "Owner")])

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "email", "role")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class ProfileForm(forms.ModelForm):
    class Meta:
        model = Profile
        fields = ["full_name", "phone", "photo"]

    def clean_photo(self):
        photo = self.cleaned_data.get("photo")
        if photo:
            if photo.size > 1024 * 1024:
                raise forms.ValidationError("Photo must be 1 MB or smaller.")
            if photo.content_type not in ["image/jpeg", "image/png"]:
                raise forms.ValidationError("Only JPG, JPEG or PNG images are allowed.")
        return photo


class OTPForm(forms.Form):
    otp = forms.CharField(max_length=6, min_length=6)
