from .forms import ProfileUpdateForm
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.views.decorators.http import require_POST
from .forms import PatientRegistrationForm


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = PatientRegistrationForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, "Account created successfully! Please sign in.")
            return redirect("login")
    else:
        form = PatientRegistrationForm()

    return render(request, "accounts/register.html", {"form": form})


def user_login(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    form = AuthenticationForm(request, data=request.POST or None)
    form.fields["username"].widget.attrs.update({
        "class": "form-input",
        "placeholder": "Enter your email",
        "type": "email",
    })
    form.fields["password"].widget.attrs.update({
        "class": "form-input",
        "placeholder": "Enter your password",
    })

    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect("dashboard")

    return render(request, "accounts/login.html", {"form": form})


@require_POST
def user_logout(request):
    logout(request)
    messages.success(request, "You have successfully logged out.")
    return redirect("login")


@login_required
def dashboard(request):
    if request.user.role == "PATIENT":
        return render(request, "accounts/patient_dashboard.html")

    if request.user.role == "STAFF":
        return render(request, "accounts/staff_dashboard.html")

    return redirect("login")



@login_required
def profile(request):
    form = ProfileUpdateForm(
        request.POST or None,
        instance=request.user
    )

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated successfully!")
        return redirect("profile")

    return render(request, "accounts/profile.html", {
        "form": form
    })
