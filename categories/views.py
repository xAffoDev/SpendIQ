from rest_framework import viewsets, permissions
from .models import Category
from .serializers import CategorySerializer


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        queryset = Category.objects.filter(user=self.request.user)
        cat_type = self.request.query_params.get('type')
        if cat_type:
            queryset = queryset.filter(type=cat_type)
        return queryset

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
