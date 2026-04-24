import json
import datetime
from django.conf import settings
from django.db.models import Sum, Count
from django.db.models.functions import TruncMonth
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from .models import ChatMessage
from .serializers import ChatMessageSerializer
from transactions.models import Transaction
from budgets.models import Budget
from categories.models import Category


def get_financial_context(user):
    """Build comprehensive financial context for the AI assistant.
    
    Includes current month, previous month, last 3 months trend,
    and all-time data so the AI can answer questions about any time period accurately.
    """
    today = datetime.date.today()
    currency = user.profile.currency_symbol

    # ---- Current Month ----
    current_month_start = today.replace(day=1)
    current_txs = Transaction.objects.filter(user=user, date__gte=current_month_start)
    current_income = current_txs.filter(type='income').aggregate(t=Sum('amount'))['t'] or 0
    current_expenses = current_txs.filter(type='expense').aggregate(t=Sum('amount'))['t'] or 0
    current_count = current_txs.count()

    # Current month category breakdown
    current_cat_spending = current_txs.filter(type='expense').values(
        'category__name'
    ).annotate(total=Sum('amount')).order_by('-total')

    # ---- Previous Month ----
    if today.month == 1:
        prev_month_start = datetime.date(today.year - 1, 12, 1)
        prev_month_end = datetime.date(today.year, 1, 1) - datetime.timedelta(days=1)
    else:
        prev_month_start = datetime.date(today.year, today.month - 1, 1)
        prev_month_end = current_month_start - datetime.timedelta(days=1)

    prev_txs = Transaction.objects.filter(user=user, date__gte=prev_month_start, date__lte=prev_month_end)
    prev_income = prev_txs.filter(type='income').aggregate(t=Sum('amount'))['t'] or 0
    prev_expenses = prev_txs.filter(type='expense').aggregate(t=Sum('amount'))['t'] or 0
    prev_count = prev_txs.count()

    # Previous month category breakdown
    prev_cat_spending = prev_txs.filter(type='expense').values(
        'category__name'
    ).annotate(total=Sum('amount')).order_by('-total')

    # ---- Monthly Trend (Last 6 months) ----
    six_months_ago = today - datetime.timedelta(days=180)
    monthly_trend = Transaction.objects.filter(
        user=user, date__gte=six_months_ago
    ).annotate(
        month=TruncMonth('date')
    ).values('month', 'type').annotate(
        total=Sum('amount'), count=Count('id')
    ).order_by('month')

    trend_data = {}
    for row in monthly_trend:
        m_label = row['month'].strftime('%B %Y')
        if m_label not in trend_data:
            trend_data[m_label] = {'income': 0, 'expenses': 0, 'count': 0}
        if row['type'] == 'income':
            trend_data[m_label]['income'] = float(row['total'])
        else:
            trend_data[m_label]['expenses'] = float(row['total'])
        trend_data[m_label]['count'] += row['count']

    # ---- All-Time Totals ----
    all_txs = Transaction.objects.filter(user=user)
    all_income = all_txs.filter(type='income').aggregate(t=Sum('amount'))['t'] or 0
    all_expenses = all_txs.filter(type='expense').aggregate(t=Sum('amount'))['t'] or 0
    all_count = all_txs.count()
    first_tx = all_txs.order_by('date').first()
    tracking_since = first_tx.date.strftime('%B %d, %Y') if first_tx else 'N/A'

    # ---- Budget Status (Current Month) ----
    budgets = Budget.objects.filter(user=user, month=today.month, year=today.year)
    budget_info = []
    for b in budgets:
        status = 'OVER BUDGET' if b.is_over_budget else ('WARNING' if b.is_warning else 'On Track')
        budget_info.append(
            f"  - {b.category.name}: {currency}{b.spent:.2f} spent of {currency}{b.amount:.2f} limit "
            f"({b.percentage_used}% used) [{status}]"
        )

    # ---- Recent Transactions (last 15) ----
    recent = Transaction.objects.filter(user=user).order_by('-date')[:15]
    recent_info = []
    for tx in recent:
        sign = '+' if tx.type == 'income' else '-'
        recent_info.append(
            f"  - {tx.date.strftime('%b %d, %Y')}: {sign}{currency}{tx.amount:.2f} "
            f"({tx.category.name}) - {tx.description}"
        )

    # ---- Top Spending Categories (All Time) ----
    top_cats_alltime = Transaction.objects.filter(
        user=user, type='expense'
    ).values('category__name').annotate(
        total=Sum('amount'), count=Count('id')
    ).order_by('-total')[:8]

    # ---- Build Context String ----
    context = f"""
=== TODAY'S DATE: {today.strftime('%A, %B %d, %Y')} ===
=== User Currency: {user.profile.currency} ({currency}) ===
=== Monthly Savings Goal: {currency}{user.profile.monthly_savings_goal} ===
=== Monthly Income Goal: {currency}{user.profile.monthly_income_goal} ===
=== Tracking Since: {tracking_since} ===

--- CURRENT MONTH ({today.strftime('%B %Y')}) ---
  Income: {currency}{float(current_income):,.2f}
  Expenses: {currency}{float(current_expenses):,.2f}
  Net: {currency}{float(current_income) - float(current_expenses):,.2f}
  Transaction Count: {current_count}
  Category Breakdown:
{chr(10).join([f'    - {c["category__name"]}: {currency}{float(c["total"]):,.2f}' for c in current_cat_spending]) or '    No expense transactions this month'}

--- PREVIOUS MONTH ({prev_month_start.strftime('%B %Y')}) ---
  Income: {currency}{float(prev_income):,.2f}
  Expenses: {currency}{float(prev_expenses):,.2f}
  Net: {currency}{float(prev_income) - float(prev_expenses):,.2f}
  Transaction Count: {prev_count}
  Category Breakdown:
{chr(10).join([f'    - {c["category__name"]}: {currency}{float(c["total"]):,.2f}' for c in prev_cat_spending]) or '    No expense transactions last month'}

--- MONTHLY TREND (Last 6 Months) ---
{chr(10).join([f'  {m}: Income {currency}{d["income"]:,.2f}, Expenses {currency}{d["expenses"]:,.2f}, ({d["count"]} transactions)' for m, d in trend_data.items()]) or '  No trend data available'}

--- ALL-TIME TOTALS ---
  Total Income: {currency}{float(all_income):,.2f}
  Total Expenses: {currency}{float(all_expenses):,.2f}
  Net Balance: {currency}{float(all_income) - float(all_expenses):,.2f}
  Total Transactions: {all_count}

--- TOP SPENDING CATEGORIES (All Time) ---
{chr(10).join([f'  - {c["category__name"]}: {currency}{float(c["total"]):,.2f} ({c["count"]} transactions)' for c in top_cats_alltime]) or '  No expense data'}

--- CURRENT MONTH BUDGETS ---
{chr(10).join(budget_info) or '  No budgets set for this month'}

--- RECENT TRANSACTIONS (Latest 15) ---
{chr(10).join(recent_info) or '  No transactions recorded yet'}
"""
    return context


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def chat_history(request):
    """Get chat message history."""
    messages = ChatMessage.objects.filter(user=request.user).order_by('-created_at')[:50]
    messages = list(reversed(list(messages)))
    serializer = ChatMessageSerializer(messages, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def chat_send(request):
    """Send a message to the AI assistant."""
    message = request.data.get('message', '').strip()
    if not message:
        return Response({'error': 'Message is required'}, status=400)

    # Save user message
    user_msg = ChatMessage.objects.create(
        user=request.user, role='user', content=message
    )

    # Get financial context
    context = get_financial_context(request.user)

    # Get recent chat history for context
    recent_messages = ChatMessage.objects.filter(user=request.user).order_by('-created_at')[:20]
    recent_messages = list(reversed(list(recent_messages)))

    # Try to use Gemini API
    ai_response = generate_ai_response(message, context, recent_messages)

    # Save assistant response
    assistant_msg = ChatMessage.objects.create(
        user=request.user, role='assistant', content=ai_response
    )

    return Response({
        'user_message': ChatMessageSerializer(user_msg).data,
        'assistant_message': ChatMessageSerializer(assistant_msg).data,
    })


def generate_ai_response(message, context, history):
    """Generate AI response using Gemini or fallback."""
    api_key = settings.GEMINI_API_KEY

    if api_key and api_key != 'your-gemini-api-key-here':
        try:
            import google.generativeai as genai
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-2.0-flash')

            system_prompt = f"""You are SpendIQ AI, a friendly and expert personal finance assistant embedded in the SpendIQ finance tracking app.

TODAY'S DATE: {datetime.date.today().strftime('%A, %B %d, %Y')}

Here is the user's COMPLETE financial data from their SpendIQ account:
{context}

=== CRITICAL RULES — YOU MUST FOLLOW THESE ===

1. **ACCURACY IS PARAMOUNT**: Only cite numbers that exist in the data above. NEVER invent, estimate, or hallucinate financial data.

2. **TIME PERIOD AWARENESS**: Pay close attention to WHICH month/period the user asks about:
   - "last month" / "previous month" = the PREVIOUS MONTH section in the data
   - "this month" / "current month" = the CURRENT MONTH section
   - "overall" / "total" / "all time" = the ALL-TIME TOTALS section
   - If a specific month is named (e.g. "March"), check the MONTHLY TREND section
   
3. **ZERO DATA = SAY SO**: If a period shows Transaction Count: 0 or no data, clearly tell the user:
   "You don't have any transactions recorded for [period]. Would you like to add some?"
   Do NOT substitute data from another period.

4. **USE CORRECT CURRENCY**: Always use the user's currency symbol from the data (shown above).

5. **BE CONCISE**: Keep responses to 2-4 short paragraphs. Use bullet points for lists.

6. **BE ACTIONABLE**: Always end with a specific, helpful suggestion or follow-up question.

7. **BUDGET ALERTS**: If any budget is marked OVER BUDGET or WARNING, proactively mention it.

8. **STAY ON TOPIC**: You are a finance assistant. If asked about non-financial topics, politely redirect: "I'm SpendIQ AI, specialized in personal finance. I can help you with spending analysis, budgets, savings tips, and financial planning!"

=== WHAT YOU CAN HELP WITH ===
- Spending analysis (by category, by month, trends)
- Budget tracking and recommendations
- Savings tips and strategies
- Income vs expense comparisons
- Financial goal tracking
- Month-over-month comparisons
- Category-specific deep dives
- General financial literacy (50/30/20 rule, emergency funds, etc.)
"""

            chat_history = []
            for msg in history[:-1]:  # Exclude the latest user message
                role = 'user' if msg.role == 'user' else 'model'
                chat_history.append({'role': role, 'parts': [msg.content]})

            chat = model.start_chat(history=chat_history)
            response = chat.send_message(f"{system_prompt}\n\nUser: {message}")
            return response.text

        except Exception as e:
            print(f"Gemini API error: {e}")
            return generate_fallback_response(message, context)
    else:
        return generate_fallback_response(message, context)


def generate_fallback_response(message, context):
    """Generate a helpful response without AI API."""
    message_lower = message.lower()

    # Parse context for quick data access
    today = datetime.date.today()
    currency = '$'
    try:
        # Extract currency from context
        if '===' in context:
            for line in context.split('\n'):
                if 'User Currency' in line and '(' in line:
                    currency = line.split('(')[-1].strip().rstrip(')')
                    break
    except:
        pass

    if any(word in message_lower for word in ['last month', 'previous month', 'prev month']):
        # Extract previous month data from context
        try:
            prev_section = context.split('--- PREVIOUS MONTH')[1].split('--- MONTHLY')[0]
            if 'Transaction Count: 0' in prev_section or 'No expense transactions last month' in prev_section:
                if today.month == 1:
                    prev_name = datetime.date(today.year - 1, 12, 1).strftime('%B %Y')
                else:
                    prev_name = datetime.date(today.year, today.month - 1, 1).strftime('%B %Y')
                return f"""📊 **{prev_name} Summary**

You don't have any transactions recorded for {prev_name}. This could mean:
- You hadn't started tracking yet
- No transactions were added for that period

💡 **Tip:** You can still add past transactions! Go to the **Transactions** page, click "+ Add Transaction", and set the date to any past date.

Would you like to know about your current month's spending instead?"""
            else:
                return f"""📊 **Previous Month Summary:**

{prev_section.strip()}

💡 **Tip:** Compare this with your current month to identify spending trends. Consistency in tracking helps you make better financial decisions!

Would you like a comparison between last month and this month?"""
        except:
            pass

    if any(word in message_lower for word in ['spending', 'spend', 'expense', 'expenses', 'how much']):
        try:
            current_section = context.split('--- CURRENT MONTH')[1].split('--- PREVIOUS')[0]
            return f"""📊 **This Month's Spending Overview:**

{current_section.strip()}

💡 **Tip:** Track your daily expenses to identify areas where you can cut back. Even small reductions in your top spending categories can lead to significant savings over time.

Would you like me to analyze a specific category or help you set up a budget?"""
        except:
            return "I can help you analyze your spending! Try asking about a specific month or category."

    elif any(word in message_lower for word in ['budget', 'budgets']):
        try:
            budget_section = context.split('--- CURRENT MONTH BUDGETS')[1].split('--- RECENT')[0]
            return f"""🎯 **Budget Status:**

{budget_section.strip()}

💡 **Tip:** The 50/30/20 rule suggests allocating 50% for needs, 30% for wants, and 20% for savings. Would you like help adjusting your budgets?"""
        except:
            return "I can help with your budgets! Go to the Budgets page to set spending limits per category."

    elif any(word in message_lower for word in ['save', 'saving', 'savings']):
        return f"""💰 **Smart Savings Strategies:**

1. **Automate savings** — Set aside a fixed amount right after payday
2. **Track subscriptions** — Review and cancel unused services
3. **24-hour rule** — Wait before making non-essential purchases over {currency}50
4. **Cook at home** — Reducing dining out can save {currency}200-400/month
5. **Review insurance** — Shop around annually for better rates
6. **Build an emergency fund** — Aim for 3-6 months of expenses

💡 **Your savings goal is set to {currency}2,000/month.** Check your Profile page to update this anytime.

Would you like me to analyze your spending to find specific opportunities to save?"""

    elif any(word in message_lower for word in ['income', 'earn', 'salary', 'earned']):
        try:
            current_section = context.split('--- CURRENT MONTH')[1].split('--- PREVIOUS')[0]
            income_line = [l for l in current_section.split('\n') if 'Income:' in l][0]
            return f"""💵 **Income Overview:**

**This month:** {income_line.strip()}

💡 **Tip:** Diversifying income streams strengthens financial resilience. Consider freelancing, investing, or building passive income alongside your primary source.

Would you like to see your income trends over the past few months?"""
        except:
            return "I can help you track your income! Add income transactions to see trends."

    elif any(word in message_lower for word in ['trend', 'compare', 'comparison', 'month over month']):
        try:
            trend_section = context.split('--- MONTHLY TREND')[1].split('--- ALL-TIME')[0]
            return f"""📈 **Monthly Trend (Last 6 Months):**

{trend_section.strip()}

💡 **Tip:** Look for patterns — are your expenses growing faster than income? Consistent tracking helps you spot and correct trends early.

Would you like specific advice on reducing expenses?"""
        except:
            return "Add more transactions over time to see meaningful trends!"

    elif any(word in message_lower for word in ['hello', 'hi', 'hey', 'help', 'what can you do']):
        return """👋 **Hello! I'm SpendIQ AI, your personal finance assistant.**

Here's everything I can help you with:

📊 **Spending Analysis**
- "How much did I spend this month?"
- "What are my top spending categories?"
- "How much did I spend last month?"

🎯 **Budget Tracking**
- "How are my budgets doing?"
- "Am I over budget on anything?"

💰 **Savings & Goals**
- "How can I save more money?"
- "Am I meeting my savings goal?"

📈 **Trends & Comparisons**
- "Compare this month vs last month"
- "Show me my spending trend"

💵 **Income**
- "How much did I earn this month?"
- "Show me my income overview"

📚 **Financial Literacy**
- "What is the 50/30/20 rule?"
- "How to build an emergency fund?"
- "Tips for reducing debt"

Just ask me anything about your finances! 💡"""

    elif any(word in message_lower for word in ['50/30/20', 'rule', 'financial rule']):
        return """📚 **The 50/30/20 Budget Rule:**

This popular budgeting framework divides your after-tax income into three categories:

• **50% — Needs:** Essential expenses like rent, utilities, groceries, insurance, minimum debt payments
• **30% — Wants:** Non-essentials like dining out, entertainment, subscriptions, shopping
• **20% — Savings & Debt:** Emergency fund, investments, extra debt payments, retirement

💡 **How to apply it:**
1. Calculate your monthly after-tax income
2. Set budget limits using these percentages
3. Track your spending in SpendIQ against these categories
4. Adjust as needed — some months may vary

Go to the **Budgets** page to set limits that align with this rule!"""

    elif any(word in message_lower for word in ['emergency fund', 'emergency', 'rainy day']):
        return """🏦 **Building an Emergency Fund:**

An emergency fund is your financial safety net. Here's how to build one:

• **Target:** 3-6 months of essential expenses
• **Start small:** Even {currency}500 is a great start
• **Automate:** Set up automatic transfers to savings
• **Keep it accessible:** Use a high-yield savings account
• **Don't touch it:** Only for true emergencies

**Steps to calculate your target:**
1. List your monthly essentials (rent, food, utilities, insurance)
2. Multiply by 3 for a starter fund, 6 for full protection
3. Set a timeline and monthly savings amount

Would you like me to help estimate your emergency fund target based on your expenses?"""

    elif any(word in message_lower for word in ['invest', 'investment', 'stock', 'crypto']):
        return """📈 **Getting Started with Investing:**

Before investing, make sure you have:
✅ Emergency fund (3-6 months expenses)
✅ High-interest debt paid off
✅ Clear financial goals

**Beginner-friendly options:**
• **Index Funds** — Low-cost, diversified, great for long-term
• **Robo-advisors** — Automated, hands-off investing
• **Retirement accounts** — 401(k), IRA for tax advantages

💡 **Golden rules:**
1. Start early — time in market beats timing the market
2. Diversify — don't put all eggs in one basket
3. Invest consistently — dollar-cost averaging reduces risk
4. Keep fees low — they eat into returns over time

Would you like tips on how to free up money from your budget for investing?"""

    else:
        try:
            current_section = context.split('--- CURRENT MONTH')[1].split('--- PREVIOUS')[0]
            return f"""Here's a quick snapshot of your finances this month:

{current_section.strip()}

I can help you with many things! Try asking:
• "How much did I spend last month?"
• "Am I over budget?"
• "Give me tips to save money"
• "Compare my spending month over month"
• "What is the 50/30/20 rule?"

What would you like to know? 💡"""
        except:
            return """I'm SpendIQ AI, your personal finance assistant! I can help with:

• Spending analysis & category breakdowns
• Budget tracking & recommendations
• Savings tips & financial strategies
• Income vs expense comparisons
• Financial literacy (50/30/20 rule, emergency funds, etc.)

Try asking me something specific about your finances! 💡"""


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def clear_chat(request):
    """Clear all chat history for the user."""
    ChatMessage.objects.filter(user=request.user).delete()
    return Response({'message': 'Chat history cleared'})
