from django.urls import path
from . import views

app_name = 'learn_feed'
urlpatterns = [
    path('', views.learn_feed_view, name='feed'),
    path('dashboard/', views.knowledge_dashboard_view, name='dashboard'),
    path('create/', views.create_question_view, name='create_post'),
    path('edit/<int:question_id>/', views.edit_question, name='edit_question'),
    path('delete/<int:question_id>/', views.delete_question, name='delete_question'),
    path('question/<int:question_id>/', views.question_detail_view, name='question_detail'),
    path('answer/<int:question_id>/', views.answer_question_view, name='answer_question'),
    path('upvote/<int:question_id>/', views.toggle_upvote, name='toggle_upvote'),
    path('solve/<int:question_id>/', views.solve_question, name='solve_question'),
    # New answer management routes
    path('answer/mark-correct/<int:answer_id>/', views.mark_answer_correct, name='mark_answer_correct'),
    path('answer/delete/<int:answer_id>/', views.delete_answer, name='delete_answer'),
    path('answer/edit/<int:answer_id>/', views.edit_answer, name='edit_answer'),
]
