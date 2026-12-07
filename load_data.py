import csv
from datetime import datetime

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from bot.models import Company, Price, Trade

MAX_COMPANIES = 5
MAX_DAYS = 92  # about 3 months


class Command(BaseCommand):
    help = "Load share prices from data/prices.csv into the database"

    def handle(self, *args, **options):
        path = settings.BASE_DIR / "data" / "prices.csv"

        rows = []
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                rows.append((r["symbol"], datetime.strptime(r["date"], "%Y-%m-%d").date(),
                             float(r["close"])))

        symbols = {r[0] for r in rows}
        dates = [r[1] for r in rows]
        if len(symbols) > MAX_COMPANIES:
            raise CommandError("Only %d companies are allowed." % MAX_COMPANIES)
        if (max(dates) - min(dates)).days > MAX_DAYS:
            raise CommandError("Data must not be more than 3 months.")

        # clear old data and load fresh
        Trade.objects.all().delete()
        Price.objects.all().delete()
        Company.objects.all().delete()

        companies = {s: Company.objects.create(symbol=s) for s in sorted(symbols)}
        Price.objects.bulk_create(
            [Price(company=companies[s], date=d, close=c) for s, d, c in rows]
        )
        self.stdout.write(self.style.SUCCESS(
            "Loaded %d prices for %d companies." % (len(rows), len(symbols))))
