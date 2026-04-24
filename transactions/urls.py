from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

router = DefaultRouter()
router.register(r'', views.TransactionViewSet, basename='transaction')

urlpatterns = [
    path('export/', views.export_transactions, name='export-transactions'),
    path('', include(router.urls)),
]
