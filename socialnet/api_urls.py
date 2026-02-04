from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from accounts import api_views as accounts_api
from normal_feed import api_views as social_api
from business_feed import api_views as business_api
from learn_feed import api_views as learn_api
# from entertainment_feed import api_views as ent_api  # DISABLED - saves Cloudinary quota
from search_app import api_views as search_api
from connection import api_views as chat_api
from moderation import api_views as moderation_api
from interactions import api_views as interactions_api

urlpatterns = [
    # Auth
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('login/', accounts_api.LoginAPIView.as_view(), name='api_login'),
    
    # Registration (Multi-step)
    path('register/step-1/', accounts_api.RegisterStep1APIView.as_view(), name='api_register_step1'),
    path('register/step-2/', accounts_api.RegisterStep2APIView.as_view(), name='api_register_step2'),
    path('check-username/', accounts_api.CheckUsernameAPIView.as_view(), name='api_check_username'),

    # Profile
    path('profile/', accounts_api.UserProfileAPIView.as_view(), name='api_profile'),
    path('profile/<str:username>/', accounts_api.PublicProfileAPIView.as_view(), name='api_public_profile'),
    path('profile/picture/', accounts_api.ProfilePictureUploadAPIView.as_view(), name='api_profile_picture'),
    path('profile/cover/', accounts_api.CoverPhotoUploadAPIView.as_view(), name='api_cover_photo'),
    path('users/search/', accounts_api.UserSearchAPIView.as_view(), name='api_user_search'),
    
    # Password
    path('password/change/', accounts_api.PasswordChangeAPIView.as_view(), name='api_password_change'),
    
    # Connections
    path('connections/', accounts_api.ConnectionsListAPIView.as_view(), name='api_connections'),
    path('connections/requests/', accounts_api.PendingRequestsAPIView.as_view(), name='api_pending_requests'),
    path('connections/<str:username>/request/', accounts_api.ConnectionRequestAPIView.as_view(), name='api_connection_request'),
    path('connections/<str:username>/<str:action>/', accounts_api.ConnectionResponseAPIView.as_view(), name='api_connection_response'),
    
    # Contact Discovery
    path('contacts/discover/', accounts_api.ContactDiscoveryAPIView.as_view(), name='api_contact_discovery'),
    path('phone/verify/', accounts_api.VerifyPhoneAPIView.as_view(), name='api_verify_phone'),
    path('phone/send-verification/', accounts_api.SendPhoneVerificationAPIView.as_view(), name='api_send_phone_verification'),

    # Normal Feed
    path('social/', social_api.NormalPostListCreateAPIView.as_view(), name='api_social_list'),
    path('social/<int:pk>/', social_api.NormalPostDetailAPIView.as_view(), name='api_social_detail'),
    path('social/<int:pk>/like/', social_api.ToggleLikeAPIView.as_view(), name='api_social_like'),
    path('social/<int:pk>/share/', social_api.SharePostAPIView.as_view(), name='api_social_share'),
    path('social/<int:post_id>/comments/', social_api.CommentListAPIView.as_view(), name='api_social_comments_list'),
    path('social/<int:post_id>/comment/', social_api.CommentCreateAPIView.as_view(), name='api_social_comment'),
    path('social/comment/<int:pk>/', social_api.CommentDeleteAPIView.as_view(), name='api_social_comment_delete'),
    path('social/comment/<int:comment_id>/like/', social_api.ToggleCommentLikeAPIView.as_view(), name='api_social_comment_like'),

    # Business Feed
    path('business/', business_api.BusinessPostListCreateAPIView.as_view(), name='api_business_list'),
    path('business/<int:pk>/', business_api.BusinessPostDetailAPIView.as_view(), name='api_business_detail'),
    path('business/<int:pk>/save/', business_api.ToggleSaveBusinessPostAPIView.as_view(), name='api_business_save'),
    path('business/<int:pk>/collab/', business_api.RequestCollaborationAPIView.as_view(), name='api_business_collab'),
    path('business/<int:pk>/apply/', business_api.ApplyToOpportunityAPIView.as_view(), name='api_business_apply'),
    path('business/applications/', business_api.MyApplicationsAPIView.as_view(), name='api_business_applications'),
    path('business/company/', business_api.CompanyProfileAPIView.as_view(), name='api_business_company'),

    # Learn Feed
    path('learn/', learn_api.KnowledgePostListCreateAPIView.as_view(), name='api_learn_list'),
    path('learn/<int:question_id>/answer/', learn_api.AnswerCreateAPIView.as_view(), name='api_learn_answer'),
    path('learn/<int:pk>/upvote/', learn_api.ToggleUpvoteAPIView.as_view(), name='api_learn_upvote'),
    path('learn/<int:pk>/solve/', learn_api.SolveQuestionAPIView.as_view(), name='api_learn_solve'),

    # Entertainment Feed - DISABLED to save Cloudinary quota
    # path('entertainment/', ent_api.MediaFeedAPIView.as_view(), name='api_entertainment_list'),
    # path('entertainment/<int:pk>/like/', ent_api.ToggleMediaLikeAPIView.as_view(), name='api_entertainment_like'),
    # path('entertainment/<int:pk>/view/', ent_api.IncrementViewAPIView.as_view(), name='api_entertainment_view'),
    # path('entertainment/<int:pk>/comment/', ent_api.MediaCommentCreateAPIView.as_view(), name='api_entertainment_comment'),
    
    # Live Feed
    path('live/', include('live_feed.api_urls')),

    # Chat
    path('chat/partners/', chat_api.ChatPartnersAPIView.as_view(), name='api_chat_partners'),
    path('chat/<str:username>/', chat_api.ChatListCreateAPIView.as_view(), name='api_chat_detail'),

    # Discovery
    path('explore/', search_api.DiscoveryAPIView.as_view(), name='api_discovery'),
    
    # Notifications
    path('notifications/', include('notifications.api_urls')),
    
    # Moderation
    path('report/', moderation_api.ReportContentAPIView.as_view(), name='api_report'),
    
    # Interactions (Hashtags)
    path('hashtags/search/', interactions_api.HashtagSearchAPIView.as_view(), name='api_hashtag_search'),
    path('hashtags/trending/', interactions_api.TrendingHashtagsAPIView.as_view(), name='api_hashtag_trending'),
]
