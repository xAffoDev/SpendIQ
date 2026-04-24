import datetime
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth, TruncDay
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from transactions.models import Transaction
from budgets.models import Budget
from categories.models import Category


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard_summary(request):
    """Get financial summary for the dashboard."""
    user = request.user
    period = request.query_params.get('period', 'month')  # month, quarter, year, all
    today = datetime.date.today()

    if period == 'month':
        start_date = today.replace(day=1)
    elif period == 'quarter':
        quarter_month = ((today.month - 1) // 3) * 3 + 1
        start_date = today.replace(month=quarter_month, day=1)
    elif period == 'year':
        start_date = today.replace(month=1, day=1)
    else:
        start_date = None

    transactions = Transaction.objects.filter(user=user)
    if start_date:
        transactions = transactions.filter(date__gte=start_date)

    income = transactions.filter(type='income').aggregate(total=Sum('amount'))['total'] or 0
    expenses = transactions.filter(type='expense').aggregate(total=Sum('amount'))['total'] or 0
    balance = float(income) - float(expenses)
    tx_count = transactions.count()

    # Previous period comparison
    if start_date:
        delta = today - start_date
        prev_start = start_date - delta - datetime.timedelta(days=1)
        prev_transactions = Transaction.objects.filter(user=user, date__gte=prev_start, date__lt=start_date)
        prev_income = prev_transactions.filter(type='income').aggregate(total=Sum('amount'))['total'] or 0
        prev_expenses = prev_transactions.filter(type='expense').aggregate(total=Sum('amount'))['total'] or 0
    else:
        prev_income = 0
        prev_expenses = 0

    income_change = float(income) - float(prev_income) if prev_income else 0
    expense_change = float(expenses) - float(prev_expenses) if prev_expenses else 0

    return Response({
        'total_income': float(income),
        'total_expenses': float(expenses),
        'balance': balance,
        'transaction_count': tx_count,
        'income_change': income_change,
        'expense_change': expense_change,
        'period': period,
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def category_breakdown(request):
    """Get spending breakdown by category."""
    user = request.user
    period = request.query_params.get('period', 'month')
    tx_type = request.query_params.get('type', 'expense')
    today = datetime.date.today()

    if period == 'month':
        start_date = today.replace(day=1)
    elif period == 'quarter':
        quarter_month = ((today.month - 1) // 3) * 3 + 1
        start_date = today.replace(month=quarter_month, day=1)
    elif period == 'year':
        start_date = today.replace(month=1, day=1)
    else:
        start_date = None

    transactions = Transaction.objects.filter(user=user, type=tx_type)
    if start_date:
        transactions = transactions.filter(date__gte=start_date)

    breakdown = transactions.values(
        'category__name', 'category__color', 'category__icon'
    ).annotate(
        total=Sum('amount'), count=Count('id')
    ).order_by('-total')

    total = sum(item['total'] for item in breakdown) if breakdown else 1

    data = [{
        'category': item['category__name'] or 'Uncategorized',
        'color': item['category__color'] or '#94a3b8',
        'icon': item['category__icon'] or 'more-horizontal',
        'total': float(item['total']),
        'count': item['count'],
        'percentage': round(float(item['total']) / float(total) * 100, 1) if total else 0,
    } for item in breakdown]

    return Response(data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def monthly_trend(request):
    """Get monthly income/expense trend for charts."""
    user = request.user
    months = int(request.query_params.get('months', 6))
    today = datetime.date.today()

    # Go back N months
    if today.month > months:
        start_date = today.replace(month=today.month - months, day=1)
    else:
        start_date = today.replace(year=today.year - 1, month=12 + today.month - months, day=1)

    transactions = Transaction.objects.filter(user=user, date__gte=start_date)

    income_trend = transactions.filter(type='income').annotate(
        month=TruncMonth('date')
    ).values('month').annotate(total=Sum('amount')).order_by('month')

    expense_trend = transactions.filter(type='expense').annotate(
        month=TruncMonth('date')
    ).values('month').annotate(total=Sum('amount')).order_by('month')

    # Build combined data
    months_data = {}
    for item in income_trend:
        key = item['month'].strftime('%Y-%m')
        months_data.setdefault(key, {'month': key, 'income': 0, 'expenses': 0})
        months_data[key]['income'] = float(item['total'])

    for item in expense_trend:
        key = item['month'].strftime('%Y-%m')
        months_data.setdefault(key, {'month': key, 'income': 0, 'expenses': 0})
        months_data[key]['expenses'] = float(item['total'])

    sorted_data = sorted(months_data.values(), key=lambda x: x['month'])
    return Response(sorted_data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def daily_spending(request):
    """Get daily spending data for detailed charts."""
    user = request.user
    days = int(request.query_params.get('days', 30))
    today = datetime.date.today()
    start_date = today - datetime.timedelta(days=days)

    transactions = Transaction.objects.filter(
        user=user, type='expense', date__gte=start_date
    ).annotate(day=TruncDay('date')).values('day').annotate(
        total=Sum('amount')
    ).order_by('day')

    data = [{'date': item['day'].strftime('%Y-%m-%d'), 'amount': float(item['total'])} for item in transactions]
    return Response(data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def recent_transactions(request):
    """Get recent transactions for dashboard widget."""
    user = request.user
    limit = int(request.query_params.get('limit', 5))
    transactions = Transaction.objects.filter(user=user).select_related('category')[:limit]

    data = [{
        'id': tx.id,
        'description': tx.description,
        'amount': float(tx.amount),
        'type': tx.type,
        'date': tx.date.strftime('%Y-%m-%d'),
        'category_name': tx.category.name if tx.category else 'Uncategorized',
        'category_emoji': tx.category.emoji if tx.category else '📦',
        'category_color': tx.category.color if tx.category else '#94a3b8',
    } for tx in transactions]

    return Response(data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def budget_overview(request):
    """Get budget status overview for dashboard."""
    user = request.user
    today = datetime.date.today()
    month = int(request.query_params.get('month', today.month))
    year = int(request.query_params.get('year', today.year))

    budgets = Budget.objects.filter(user=user, month=month, year=year).select_related('category')

    data = [{
        'id': b.id,
        'category': b.category.name,
        'emoji': b.category.emoji,
        'color': b.category.color,
        'limit': float(b.amount),
        'spent': b.spent,
        'remaining': b.remaining,
        'percentage': b.percentage_used,
        'over_budget': b.is_over_budget,
        'warning': b.is_warning,
    } for b in budgets]

    return Response(data)
