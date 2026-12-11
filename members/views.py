import random
from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login, logout, get_user_model
from django.contrib.auth.forms import AuthenticationForm, SetPasswordForm
from django.contrib.auth.models import Group, Permission
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.shortcuts import render, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from .forms import SignupForm, ProfileForm, OTPForm
from .models import Profile

User = get_user_model()

def signup(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            role_name = form.cleaned_data["role"]
            role, _ = Group.objects.get_or_create(name=role_name)
            user.groups.add(role)
            if role_name == "Owner":
                owner_permissions = Permission.objects.filter(
                    content_type__app_label="listings",
                    codename__in=[
                        "add_pg", "change_pg", "delete_pg", "view_pg",
                        "add_locality", "change_locality", "view_locality",
                    ],
                )
                role.permissions.set(owner_permissions)
            Profile.objects.get_or_create(user=user)
            messages.success(request, "Account created. Please log in.")
            return redirect("login")
    else:
        form = SignupForm()
    return render(request, "members/signup.html", {"form": form})


def login_view(request):
    if request.method == "POST":
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            next_url = request.POST.get("next") or request.GET.get("next") or ""
            if next_url and url_has_allowed_host_and_scheme(next_url, {request.get_host()}, request.is_secure()):
                return redirect(next_url)
            return redirect("home")
    else:
        form = AuthenticationForm(request)
    return render(request, "members/login.html", {"form": form, "next": request.GET.get("next", "")})


def logout_view(request):
    logout(request)
    return redirect("home")


@login_required
def profile_edit(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=profile)
    return render(request, "members/profile.html", {"form": form, "profile": profile})


def forgot_password(request):
    if request.method == "POST":
        email = request.POST.get("email", "").strip()
        user = User.objects.filter(email__iexact=email).first()
        if user:
            otp = str(random.randint(100000, 999999))
            request.session["reset_email"] = user.email
            request.session["reset_otp"] = otp
            request.session["otp_tries"] = 0
            request.session["otp_verified"] = False
            request.session.set_expiry(settings.OTP_VALIDITY_SECONDS)
            verify_url = request.build_absolute_uri("/members/verify-otp/")
            send_mail(
                "StayFinder password reset OTP",
                f"Your OTP is {otp}. It expires in 5 minutes. Verify it here: {verify_url}",
                settings.DEFAULT_FROM_EMAIL,
                [user.email],
            )
        messages.info(request, "If this email is registered, an OTP has been sent.")
        return redirect("verify_otp")
    return render(request, "members/forgot.html")


def verify_otp(request):
    if not request.session.get("reset_email") or not request.session.get("reset_otp"):
        return redirect("forgot_password")
    form = OTPForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["otp"] == request.session.get("reset_otp"):
            request.session["otp_verified"] = True
            return redirect("reset_password")
        tries = request.session.get("otp_tries", 0) + 1
        request.session["otp_tries"] = tries
        if tries >= 3:
            request.session.flush()
            messages.error(request, "Three incorrect attempts. Request a new OTP.")
            return redirect("forgot_password")
        messages.error(request, f"Incorrect OTP. Attempts remaining: {3-tries}.")
    return render(request, "members/verify_otp.html", {"form": form})


def reset_password(request):
    if not request.session.get("otp_verified"):
        return redirect("forgot_password")
    user = User.objects.filter(email=request.session.get("reset_email")).first()
    if not user:
        request.session.flush()
        return redirect("forgot_password")
    if request.method == "POST":
        form = SetPasswordForm(user, request.POST)
        if form.is_valid():
            form.save()
            request.session.flush()
            messages.success(request, "Password changed. Please log in.")
            return redirect("login")
    else:
        form = SetPasswordForm(user)
    return render(request, "members/reset_password.html", {"form": form})
