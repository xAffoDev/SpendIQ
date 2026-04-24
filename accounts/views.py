from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from .serializers import RegisterSerializer, UserSerializer, ProfileSerializer
from .models import Profile
from categories.models import Category


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            return redirect('dashboard')
        return render(request, 'accounts/login.html', {'error': 'Invalid credentials'})
    return render(request, 'accounts/login.html')


def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')

        if password != password_confirm:
            return render(request, 'accounts/register.html', {'error': 'Passwords do not match'})

        from django.contrib.auth.models import User
        if User.objects.filter(username=username).exists():
            return render(request, 'accounts/register.html', {'error': 'Username already taken'})

        user = User.objects.create_user(
            username=username, email=email, password=password,
            first_name=first_name, last_name=last_name
        )
        Category.create_defaults_for_user(user)
        login(request, user)
        return redirect('dashboard')
    return render(request, 'accounts/register.html')


def logout_view(request):
    logout(request)
    return redirect('login')


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def profile_api(request):
    profile = request.user.profile
    if request.method == 'GET':
        user_data = UserSerializer(request.user).data
        return Response(user_data)
    elif request.method == 'PUT':
        # Update profile fields FIRST (before user.save which triggers signal)
        serializer = ProfileSerializer(profile, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
        else:
            return Response(serializer.errors, status=400)
        # Update user fields — use update_fields to avoid post_save signal
        # that would re-save profile with stale data
        user = request.user
        changed_fields = []
        if 'first_name' in request.data:
            user.first_name = request.data['first_name']
            changed_fields.append('first_name')
        if 'last_name' in request.data:
            user.last_name = request.data['last_name']
            changed_fields.append('last_name')
        if 'email' in request.data:
            user.email = request.data['email']
            changed_fields.append('email')
        if changed_fields:
            user.save(update_fields=changed_fields)
        # Refresh from DB to return accurate data
        user.refresh_from_db()
        profile.refresh_from_db()
        return Response(UserSerializer(user).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def change_password_api(request):
    user = request.user
    old_password = request.data.get('old_password')
    new_password = request.data.get('new_password')
    if not user.check_password(old_password):
        return Response({'error': 'Current password is incorrect'}, status=400)
    user.set_password(new_password)
    user.save()
    login(request, user)
    return Response({'message': 'Password changed successfully'})
