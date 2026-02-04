from django.urls import path
from . import views

app_name = "thoughts"

urlpatterns = [
    path("add/<int:post_id>/", views.add_thought_view, name="add-thought"),
    path("delete/<int:thought_id>/", views.delete_thought_view, name="delete-thought"),
    path("all/<int:post_id>/", views.view_all_thoughts_view, name="view-all-thoughts"),
    
]

