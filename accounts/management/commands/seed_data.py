"""Seed demo data for SpendIQ application."""
import random
import datetime
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from categories.models import Category
from transactions.models import Transaction
from budgets.models import Budget


class Command(BaseCommand):
    help = 'Seed database with sample data for demo purposes'

    def handle(self, *args, **options):
        # Create demo user
        user, created = User.objects.get_or_create(
            username='demo',
            defaults={
                'email': 'demo@spendiq.com',
                'first_name': 'Alex',
                'last_name': 'Johnson',
            }
        )
        if created:
            user.set_password('demo1234')
            user.save()
            self.stdout.write(self.style.SUCCESS('Created demo user (demo / demo1234)'))
        else:
            self.stdout.write('Demo user already exists')

        # Update profile
        profile = user.profile
        profile.currency = 'USD'
        profile.monthly_income_goal = 8000
        profile.monthly_savings_goal = 2000
        profile.save()

        # Create categories
        Category.create_defaults_for_user(user)
        categories = Category.objects.filter(user=user)
        self.stdout.write(f'Created {categories.count()} categories')

        expense_cats = list(categories.filter(type='expense'))
        income_cats = list(categories.filter(type='income'))

        # Create transactions for the last 4 months
        today = datetime.date.today()
        Transaction.objects.filter(user=user).delete()

        descriptions = {
            'Food & Dining': ['Whole Foods grocery', 'Chipotle lunch', 'DoorDash delivery', 'Starbucks coffee', 'Restaurant dinner'],
            'Shopping': ['Amazon order', 'Target essentials', 'Nike shoes', 'IKEA furniture', 'Best Buy electronics'],
            'Housing': ['Monthly rent', 'Home insurance', 'Home repairs', 'Furniture store'],
            'Transportation': ['Gas station', 'Uber ride', 'Car insurance', 'Parking fee', 'Oil change'],
            'Health': ['Gym membership', 'Doctor visit', 'Pharmacy', 'Vitamins & supplements'],
            'Education': ['Online course', 'Textbooks', 'Workshop fee', 'Udemy subscription'],
            'Entertainment': ['Netflix subscription', 'Spotify premium', 'Movie tickets', 'Concert tickets', 'Video game'],
            'Bills & Utilities': ['Electric bill', 'Internet bill', 'Phone bill', 'Water bill', 'Gas bill'],
            'Technology': ['iCloud storage', 'Domain renewal', 'GitHub Pro', 'Software license'],
            'Travel': ['Flight booking', 'Hotel stay', 'Airbnb', 'Travel insurance'],
            'Other': ['Dry cleaning', 'Pet supplies', 'Miscellaneous'],
            'Salary': ['Monthly salary', 'Overtime pay'],
            'Freelance': ['Web design project', 'Consulting fee', 'Content writing'],
            'Investments': ['Dividend payment', 'Stock sale profit', 'Interest income'],
            'Gifts Received': ['Birthday gift', 'Holiday bonus'],
        }

        transactions = []
        for month_offset in range(4):
            if today.month - month_offset < 1:
                m = 12 + today.month - month_offset
                y = today.year - 1
            else:
                m = today.month - month_offset
                y = today.year

            # Income transactions
            for cat in income_cats:
                if cat.name == 'Salary':
                    amount = random.uniform(6000, 8500)
                    day = min(random.randint(1, 5), 28)
                    tx_date = datetime.date(y, m, day)
                    desc_list = descriptions.get(cat.name, ['Payment received'])
                    transactions.append(Transaction(
                        user=user, type='income', amount=round(amount, 2),
                        category=cat, description=random.choice(desc_list),
                        date=tx_date
                    ))
                elif random.random() > 0.4:
                    amount = random.uniform(200, 2000)
                    day = random.randint(1, 28)
                    tx_date = datetime.date(y, m, day)
                    desc_list = descriptions.get(cat.name, ['Payment received'])
                    transactions.append(Transaction(
                        user=user, type='income', amount=round(amount, 2),
                        category=cat, description=random.choice(desc_list),
                        date=tx_date
                    ))

            # Expense transactions
            for cat in expense_cats:
                num_txs = random.randint(1, 6) if cat.name in ['Food & Dining', 'Shopping', 'Transportation'] else random.randint(0, 3)
                desc_list = descriptions.get(cat.name, ['Purchase'])

                for _ in range(num_txs):
                    if cat.name == 'Housing':
                        amount = random.uniform(1200, 2200)
                    elif cat.name in ['Food & Dining', 'Shopping']:
                        amount = random.uniform(8, 180)
                    elif cat.name in ['Bills & Utilities']:
                        amount = random.uniform(40, 200)
                    else:
                        amount = random.uniform(10, 120)

                    day = random.randint(1, 28)
                    tx_date = datetime.date(y, m, day)
                    transactions.append(Transaction(
                        user=user, type='expense', amount=round(amount, 2),
                        category=cat, description=random.choice(desc_list),
                        date=tx_date
                    ))

        Transaction.objects.bulk_create(transactions)
        self.stdout.write(self.style.SUCCESS(f'Created {len(transactions)} transactions'))

        # Create budgets for current month
        Budget.objects.filter(user=user).delete()
        budget_amounts = {
            'Food & Dining': 600, 'Shopping': 400, 'Housing': 2000,
            'Transportation': 300, 'Entertainment': 200, 'Bills & Utilities': 500,
            'Health': 150, 'Technology': 100,
        }

        budgets_created = 0
        for cat in expense_cats:
            if cat.name in budget_amounts:
                Budget.objects.create(
                    user=user, category=cat,
                    amount=budget_amounts[cat.name],
                    month=today.month, year=today.year
                )
                budgets_created += 1

        self.stdout.write(self.style.SUCCESS(f'Created {budgets_created} budgets'))
        self.stdout.write(self.style.SUCCESS('\n✅ Demo data seeded successfully!'))
        self.stdout.write(self.style.SUCCESS('Login with: demo / demo1234'))
