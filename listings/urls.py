from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("pgs/", views.pg_list, name="pg_list"),
    path("search/", views.pg_list, name="search"),
    path("pgs/add/", views.add_pg, name="add_pg"),
    path("pgs/<int:pk>/", views.pg_detail, name="pg_detail"),
    path("pgs/<int:pk>/edit/", views.edit_pg, name="edit_pg"),
    path("pgs/<int:pk>/delete/", views.delete_pg, name="delete_pg"),
    path("pgs/<int:pk>/beds/", views.update_beds, name="update_beds"),
    path("localities/add/", views.add_locality, name="add_locality"),
    path("visit/", views.visit_request, name="visit_request"),
    path("members/dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/", views.dashboard, name="dashboard_legacy"),
    path("pgs/<int:pk>/book/", views.book_pg, name="book_pg"),
    path("bookings/<int:booking_id>/", views.booking_detail, name="booking_detail"),
    path("bookings/<int:booking_id>/pay/", views.create_checkout, name="create_checkout"),
    path("bookings/<int:booking_id>/verify-payment/", views.payment_success, name="payment_success"),
    path("bookings/<int:booking_id>/demo-pay/", views.demo_payment, name="demo_payment"),
    path("bookings/<int:booking_id>/cancel/", views.payment_cancel, name="payment_cancel"),
    path("bookings/<int:booking_id>/edit/", views.edit_booking, name="edit_booking"),
    path("bookings/<int:booking_id>/remove/", views.remove_booking, name="remove_booking"),
    path("members/bookings/", views.my_bookings, name="my_bookings"),
    path("nearby/", views.nearby_pgs, name="nearby"),
    path("stats/", views.stats, name="stats"),
]
