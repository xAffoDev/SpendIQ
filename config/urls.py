"""Main URL configuration for SpendIQ."""
from django.contrib import admin
from django.urls import path, include
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect


def home_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return redirect('login')


@login_required
def dashboard_view(request):
    return render(request, 'dashboard.html')


@login_required
def transactions_view(request):
    return render(request, 'transactions.html')


@login_required
def budgets_view(request):
    return render(request, 'budgets.html')


@login_required
def assistant_view(request):
    return render(request, 'assistant.html')


@login_required
def profile_view(request):
    return render(request, 'profile.html')


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    path('dashboard/', dashboard_view, name='dashboard'),
    path('transactions/', transactions_view, name='transactions'),
    path('budgets/', budgets_view, name='budgets'),
    path('assistant/', assistant_view, name='assistant'),
    path('profile/', profile_view, name='profile'),
    # Auth
    path('', include('accounts.urls')),
    # API
    path('api/categories/', include('categories.urls')),
    path('api/transactions/', include('transactions.urls')),
    path('api/budgets/', include('budgets.urls')),
    path('api/dashboard/', include('dashboard.urls')),
    path('api/assistant/', include('assistant.urls')),
]
