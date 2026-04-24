from django.db import models
from django.contrib.auth.models import User
from categories.models import Category


class Budget(models.Model):
    """Monthly budget limit per category."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='budgets')
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='budgets')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    month = models.IntegerField()  # 1-12
    year = models.IntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['user', 'category', 'month', 'year']
        ordering = ['-year', '-month']

    def __str__(self):
        return f"{self.category.name} budget: {self.amount} ({self.month}/{self.year})"

    @property
    def spent(self):
        """Calculate total spent in this budget's category for the month."""
        from transactions.models import Transaction
        from django.db.models import Sum
        import datetime
        start = datetime.date(self.year, self.month, 1)
        if self.month == 12:
            end = datetime.date(self.year + 1, 1, 1)
        else:
            end = datetime.date(self.year, self.month + 1, 1)
        total = Transaction.objects.filter(
            user=self.user, category=self.category, type='expense',
            date__gte=start, date__lt=end
        ).aggregate(total=Sum('amount'))['total'] or 0
        return float(total)

    @property
    def remaining(self):
        return float(self.amount) - self.spent

    @property
    def percentage_used(self):
        if self.amount == 0:
            return 0
        return min(round((self.spent / float(self.amount)) * 100, 1), 100)

    @property
    def is_over_budget(self):
        return self.spent > float(self.amount)

    @property
    def is_warning(self):
        return 80 <= self.percentage_used < 100
