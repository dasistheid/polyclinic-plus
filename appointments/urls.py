
from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("search/", views.ticket_search, name="ticket_search"),
    path("book/<int:ticket_id>/", views.book_ticket, name="book_ticket"),
    path("journal/", views.doctor_journal, name="doctor_journal"),
    path(
        "visit/<int:ticket_id>/complete/",
        views.complete_visit,
        name="complete_visit"
    ),
]
