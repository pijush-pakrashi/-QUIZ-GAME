from django.http import HttpResponse
from django.shortcuts import render, redirect
from django.contrib.auth import login, logout, authenticate
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .forms import RegisterForm, LoginForm
from django.contrib.auth.models import User
from django.contrib.auth import update_session_auth_hash



# Landing page
def landing(request):
    return render(request, 'Authentication/landing.html')


# Signup view
def signup_view(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Account created successfully. Please log in.")
            return redirect("login")
        else:
            print(form.errors)  # Debug
            messages.error(request, "Please correct the errors below.")
    else:
        form = RegisterForm()
    return render(request, "Authentication/signup.html", {"form": form})

# Login view with next parameter support
def login_view(request):
    if request.method == "POST":
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            request.session['user_id'] = user.id

            # Redirect to the next page if exists, otherwise home
            next_url = request.GET.get('next') or "home"
            return redirect(next_url)
        else:
            messages.error(request, "Invalid email or password.")
    else:
        form = LoginForm()
    return render(request, 'Authentication/login.html', {"form": form})


# Home page (login required)
@login_required(login_url='login')
def home(request):
    user_id = request.session.get('user_id')
    return render(request, "home.html", {"user": request.user, "user_id": user_id})


# Profile page (login required)
@login_required(login_url='login')
def profile_view(request):
    user = request.user

    if request.method == "POST":
        action = request.POST.get("action")

        # --- Update profile name ---
        if action == "update_profile":
            name = request.POST.get("name", "").strip()
            if name:
                # Store everything in first_name only
                user.first_name = name
                user.last_name = ""  # clear last_name to avoid duplication
                user.save()
                messages.success(request, "Name updated successfully.")
            else:
                messages.error(request, "Name cannot be empty.")
            return redirect("profile")

        # --- Change password ---
        elif action == "change_password":
            old_password = request.POST.get("old_password")
            new_password = request.POST.get("new_password")
            confirm_password = request.POST.get("confirm_password")

            if not user.check_password(old_password):
                messages.error(request, "Old password is incorrect.")
            elif new_password != confirm_password:
                messages.error(request, "New password and confirm password do not match.")
            else:
                user.set_password(new_password)
                user.save()
                update_session_auth_hash(request, user)  # keep logged in
                messages.success(request, "Password changed successfully.")
                return redirect("profile")

    return render(request, "profile.html", {"user": user})



# Logout view
def logout_view(request):
    logout(request)
    messages.success(request, "Logged out successfully.")
    return redirect("landing")
