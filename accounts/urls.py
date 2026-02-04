from django.urls import path
from . import views 



app_name = "accounts"
urlpatterns =[
    
    path("register/", views.register_step1_view, name="register-view"),
    path("register/step-1/", views.register_step1_view, name="register-step1"),
    path("register/step-2/", views.register_step2_view, name="register-step2"),
    path("check-username/", views.check_username_availability, name="check-username"),
    path("terms/", views.terms_of_service_view, name="terms-of-service"),
    path("privacy/", views.privacy_policy_view, name="privacy-policy"),
    path("login/",views.login_view, name= "login-view"),
    path("logout/",views.logout_view, name= "logout-view"),
    path("profile/",views.profile_view, name= "my-profile"),
    path('profile/<str:username>/', views.profile_view, name='profile-view'),
    path("edit/", views.edit_profile_view, name="edit-profile-view"), 
    path("load-friends/<str:username>/", views.load_linked_friends, name="load_linked_friends"),
    path("load-suggestions/", views.load_people_you_may_know, name="load_people_you_may_know"),
    # path("what/",views.sample_view,),
] 




