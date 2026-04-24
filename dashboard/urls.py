from django.urls import path
from . import views

urlpatterns = [
    path('summary/', views.dashboard_summary, name='dashboard-summary'),
    path('categories/', views.category_breakdown, name='category-breakdown'),
    path('trend/', views.monthly_trend, name='monthly-trend'),
    path('daily/', views.daily_spending, name='daily-spending'),
    path('recent/', views.recent_transactions, name='recent-transactions'),
    path('budgets/', views.budget_overview, name='budget-overview'),
]
