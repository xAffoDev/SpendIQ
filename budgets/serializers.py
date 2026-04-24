from rest_framework import serializers
from .models import Budget


class BudgetSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    category_emoji = serializers.CharField(source='category.emoji', read_only=True)
    category_color = serializers.CharField(source='category.color', read_only=True)
    spent = serializers.FloatField(read_only=True)
    remaining = serializers.FloatField(read_only=True)
    percentage_used = serializers.FloatField(read_only=True)
    is_over_budget = serializers.BooleanField(read_only=True)
    is_warning = serializers.BooleanField(read_only=True)

    class Meta:
        model = Budget
        fields = [
            'id', 'category', 'category_name', 'category_emoji', 'category_color',
            'amount', 'month', 'year', 'spent', 'remaining',
            'percentage_used', 'is_over_budget', 'is_warning',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
