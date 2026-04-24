from rest_framework import serializers
from .models import Category


class CategorySerializer(serializers.ModelSerializer):
    emoji = serializers.CharField(read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'icon', 'color', 'type', 'emoji', 'is_default', 'created_at']
        read_only_fields = ['id', 'is_default', 'created_at']
