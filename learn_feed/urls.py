from django.urls import path
from . import views

app_name = 'learn_feed'
urlpatterns = [
    path('', views.learn_feed_view, name='feed'),
    path('dashboard/', views.knowledge_dashboard_view, name='dashboard'),
    path('create/', views.create_question_view, name='create_post'),
    path('edit/<uuid:question_uuid>/', views.edit_question, name='edit_question'),
    path('delete/<uuid:question_uuid>/', views.delete_question, name='delete_question'),
    path('question/<uuid:question_uuid>/', views.question_detail_view, name='question_detail'),
    path('answer/<uuid:question_uuid>/', views.answer_question_view, name='answer_question'),
    path('upvote/<uuid:question_uuid>/', views.toggle_upvote, name='toggle_upvote'),
    path('solve/<uuid:question_uuid>/', views.solve_question, name='solve_question'),
    # New answer management routes
    path('answer/mark-correct/<uuid:answer_uuid>/', views.mark_answer_correct, name='mark_answer_correct'),
    path('answer/delete/<uuid:answer_uuid>/', views.delete_answer, name='delete_answer'),
    path('answer/edit/<uuid:answer_uuid>/', views.edit_answer, name='edit_answer'),
]
