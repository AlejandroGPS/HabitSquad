from django.urls import path

from .views import SalvavidasView

urlpatterns = [
    path(
        "escuadrones/<int:escuadron_id>/salvavidas/",
        SalvavidasView.as_view(),
        name="usar-salvavidas",
    ),
]
