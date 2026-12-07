from datetime import datetime

from django.db import connection
from django.db.models import Max, Min, Q
from django.shortcuts import redirect, render

from .models import Company, Price, Trade
from .strategy import START_CASH, run_bot


# ---------- helper functions ----------

def get_cash():
    """Cash left = starting money - money spent on BUY + money got from SELL (plain SQL)."""
    cash = START_CASH
    with connection.cursor() as cur:
        cur.execute("SELECT action, SUM(quantity * price) FROM bot_trade GROUP BY action")
        for action, total in cur.fetchall():
            cash += -total if action == "BUY" else total
    return cash


def get_qty(company):
    """How many shares of this company we own right now."""
    qty = 0
    for t in company.trade_set.all():
        qty += t.quantity if t.action == "BUY" else -t.quantity
    return qty


def add_trade(data):
    """Add a manual trade. Returns an error message, or None if all is OK."""
    try:
        company = Company.objects.get(id=data.get("company"))
        day = datetime.strptime(data.get("date"), "%Y-%m-%d").date()
        qty = int(data.get("quantity"))
    except (Company.DoesNotExist, ValueError, TypeError):
        return "Please fill all the fields correctly."

    action = data.get("action")
    if action not in ("BUY", "SELL") or qty <= 0:
        return "Choose BUY or SELL and enter a quantity above 0."

    # the price is taken from our saved data, so it is always a real data price
    price_row = Price.objects.filter(company=company, date=day).first()
    if price_row is None:
        return "No price for that company on that date (holiday or outside the 3 months)."

    if action == "BUY" and get_cash() < qty * price_row.close:
        return "Not enough cash for this purchase."
    if action == "SELL" and get_qty(company) < qty:
        return "You do not own that many shares."

    Trade.objects.create(company=company, date=day, action=action,
                         price=price_row.close, quantity=qty)
    return None


# ---------- pages ----------

def dashboard(request):
    cash = get_cash()

    # Trades summary per company: plain SQL with JOIN + GROUP BY
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT c.symbol, t.action, COUNT(*), SUM(t.quantity * t.price)
            FROM bot_trade t
            JOIN bot_company c ON c.id = t.company_id
            GROUP BY c.symbol, t.action
            ORDER BY c.symbol, t.action
            """
        )
        summary = cur.fetchall()

    # Shares still held, valued at the last price
    holdings = []
    holdings_value = 0
    for company in Company.objects.order_by("symbol"):
        qty = get_qty(company)
        last = company.price_set.order_by("-date").first()
        last_price = last.close if last else 0
        holdings.append({"symbol": company.symbol, "qty": qty,
                         "last_price": last_price, "value": qty * last_price})
        holdings_value += qty * last_price

    total = cash + holdings_value
    context = {
        "start_cash": START_CASH,
        "cash": cash,
        "holdings": holdings,
        "holdings_value": holdings_value,
        "total": total,
        "profit": total - START_CASH,
        "summary": summary,
        "trade_count": Trade.objects.count(),
    }
    return render(request, "dashboard.html", context)


def prices(request):
    """Share prices with a search bar (search by company or date)."""
    q = request.GET.get("q", "").strip()
    rows = Price.objects.select_related("company")
    if q:
        rows = rows.filter(Q(company__symbol__icontains=q) | Q(date__icontains=q))
    rows = rows.order_by("-date", "company__symbol")
    total_found = rows.count()
    return render(request, "prices.html",
                  {"rows": rows[:100], "q": q, "total_found": total_found})


def trades(request):
    """Trade history: search bar + add trade form + drop (delete) button."""
    error = None
    if request.method == "POST":
        error = add_trade(request.POST)
        if error is None:
            return redirect("trades")

    q = request.GET.get("q", "").strip()
    rows = Trade.objects.select_related("company")
    if q:
        rows = rows.filter(Q(company__symbol__icontains=q) | Q(action__icontains=q))

    dates = Price.objects.aggregate(first=Min("date"), last=Max("date"))
    return render(request, "trades.html", {
        "trades": rows.order_by("date", "id"),
        "companies": Company.objects.order_by("symbol"),
        "q": q,
        "error": error,
        "min_date": dates["first"],
        "max_date": dates["last"],
    })


def drop_trade(request, trade_id):
    if request.method == "POST":
        Trade.objects.filter(id=trade_id).delete()
    return redirect("trades")


def run(request):
    if request.method == "POST":
        run_bot()
    return redirect("dashboard")
