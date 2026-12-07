from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("prices/", views.prices, name="prices"),
    path("trades/", views.trades, name="trades"),
    path("trades/<int:trade_id>/drop/", views.drop_trade, name="drop_trade"),
    path("run/", views.run, name="run"),
]
