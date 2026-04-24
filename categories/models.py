from django.db import models
from django.contrib.auth.models import User


class Category(models.Model):
    """Financial category for organizing transactions."""
    TYPE_CHOICES = [('income', 'Income'), ('expense', 'Expense')]

    ICON_CHOICES = [
        ('shopping-cart', '🛒 Shopping'), ('utensils', '🍽️ Food & Dining'),
        ('home', '🏠 Housing'), ('car', '🚗 Transportation'), ('heart', '❤️ Health'),
        ('book', '📚 Education'), ('gamepad', '🎮 Entertainment'), ('briefcase', '💼 Business'),
        ('gift', '🎁 Gifts'), ('piggy-bank', '🐷 Savings'), ('dollar-sign', '💰 Salary'),
        ('trending-up', '📈 Investments'), ('credit-card', '💳 Bills'),
        ('smartphone', '📱 Technology'), ('plane', '✈️ Travel'), ('more-horizontal', '📦 Other'),
    ]

    EMOJI_MAP = {
        'shopping-cart': '🛒', 'utensils': '🍽️', 'home': '🏠', 'car': '🚗',
        'heart': '❤️', 'book': '📚', 'gamepad': '🎮', 'briefcase': '💼',
        'gift': '🎁', 'piggy-bank': '🐷', 'dollar-sign': '💰', 'trending-up': '📈',
        'credit-card': '💳', 'smartphone': '📱', 'plane': '✈️', 'more-horizontal': '📦',
    }

    name = models.CharField(max_length=100)
    icon = models.CharField(max_length=30, choices=ICON_CHOICES, default='more-horizontal')
    color = models.CharField(max_length=7, default='#6366f1')
    type = models.CharField(max_length=7, choices=TYPE_CHOICES, default='expense')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='categories', null=True, blank=True)
    is_default = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'categories'
        ordering = ['name']

    def __str__(self):
        return f"{self.emoji} {self.name}"

    @property
    def emoji(self):
        return self.EMOJI_MAP.get(self.icon, '📦')

    @classmethod
    def create_defaults_for_user(cls, user):
        """Create default categories for a new user."""
        defaults = [
            {'name': 'Salary', 'icon': 'dollar-sign', 'color': '#10b981', 'type': 'income'},
            {'name': 'Freelance', 'icon': 'briefcase', 'color': '#3b82f6', 'type': 'income'},
            {'name': 'Investments', 'icon': 'trending-up', 'color': '#8b5cf6', 'type': 'income'},
            {'name': 'Gifts Received', 'icon': 'gift', 'color': '#f59e0b', 'type': 'income'},
            {'name': 'Food & Dining', 'icon': 'utensils', 'color': '#ef4444', 'type': 'expense'},
            {'name': 'Shopping', 'icon': 'shopping-cart', 'color': '#f97316', 'type': 'expense'},
            {'name': 'Housing', 'icon': 'home', 'color': '#6366f1', 'type': 'expense'},
            {'name': 'Transportation', 'icon': 'car', 'color': '#14b8a6', 'type': 'expense'},
            {'name': 'Health', 'icon': 'heart', 'color': '#ec4899', 'type': 'expense'},
            {'name': 'Education', 'icon': 'book', 'color': '#8b5cf6', 'type': 'expense'},
            {'name': 'Entertainment', 'icon': 'gamepad', 'color': '#f59e0b', 'type': 'expense'},
            {'name': 'Bills & Utilities', 'icon': 'credit-card', 'color': '#64748b', 'type': 'expense'},
            {'name': 'Technology', 'icon': 'smartphone', 'color': '#0ea5e9', 'type': 'expense'},
            {'name': 'Travel', 'icon': 'plane', 'color': '#a855f7', 'type': 'expense'},
            {'name': 'Other', 'icon': 'more-horizontal', 'color': '#94a3b8', 'type': 'expense'},
        ]
        for d in defaults:
            cls.objects.get_or_create(user=user, name=d['name'], defaults={**d, 'is_default': True})
