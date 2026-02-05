from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.decorators import api_view, permission_classes
from rest_framework.pagination import PageNumberPagination
from django.shortcuts import get_object_or_404
from django.db.models import Q
from django.utils import timezone
from .models import BusinessPost, CompanyProfile, BusinessApplication, SavedSearch
from .serializers import BusinessPostSerializer, CompanyProfileSerializer, BusinessApplicationSerializer, SavedSearchSerializer
from connection.models import Link


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class BusinessPostListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = BusinessPostSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination

    def get_queryset(self):
        queryset = BusinessPost.objects.select_related('author', 'author__profile', 'company').prefetch_related('saved_by', 'applications')
        
        # Advanced filtering
        opportunity_type = self.request.query_params.get('type')
        industry = self.request.query_params.get('industry')
        work_type = self.request.query_params.get('work_type')
        location = self.request.query_params.get('location')
        budget_min = self.request.query_params.get('budget_min')
        budget_max = self.request.query_params.get('budget_max')
        currency = self.request.query_params.get('currency', 'USD')
        sort_by = self.request.query_params.get('sort', 'newest')
        
        if opportunity_type:
            queryset = queryset.filter(opportunity_type=opportunity_type)
        if industry:
            queryset = queryset.filter(industry__icontains=industry)
        if work_type:
            queryset = queryset.filter(work_type=work_type)
        if location:
            queryset = queryset.filter(location__icontains=location)
        if budget_min:
            try:
                queryset = queryset.filter(budget_max__gte=float(budget_min), currency=currency)
            except ValueError:
                pass
        if budget_max:
            try:
                queryset = queryset.filter(budget_min__lte=float(budget_max), currency=currency)
            except ValueError:
                pass
        
        # Exclude expired by default
        if not self.request.query_params.get('include_expired'):
            queryset = queryset.filter(
                Q(application_deadline__isnull=True) | Q(application_deadline__gte=timezone.now())
            )
        
        # Sorting
        if sort_by == 'budget_high':
            queryset = queryset.order_by('-budget_max', '-created_at')
        elif sort_by == 'deadline':
            queryset = queryset.order_by('application_deadline', '-created_at')
        elif sort_by == 'popular':
            queryset = queryset.order_by('-views_count', '-applications_count', '-created_at')
        else:
            queryset = queryset.order_by('-is_featured', '-created_at')
        
        return queryset

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class ToggleSaveBusinessPostAPIView(generics.GenericAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        try:
            post = BusinessPost.objects.get(pk=pk)
            if request.user in post.saved_by.all():
                post.saved_by.remove(request.user)
                return Response({"saved": False})
            else:
                post.saved_by.add(request.user)
                return Response({"saved": True})
        except BusinessPost.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

class BusinessPostDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = BusinessPostSerializer
    permission_classes = (permissions.IsAuthenticated,)
    
    def get_queryset(self):
        return BusinessPost.objects.select_related('author', 'author__profile', 'company')
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    def retrieve(self, request, *args, **kwargs):
        instance = self.get_object()
        instance.increment_views()
        return super().retrieve(request, *args, **kwargs)

class RequestCollaborationAPIView(generics.GenericAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        try:
            post = BusinessPost.objects.get(pk=pk)
            target = post.author
            if target == request.user:
                return Response({"status": "error", "message": "Cannot collaborate with yourself"}, status=400)
            
            link, created = Link.objects.get_or_create(sender=request.user, receiver=target)
            status_msg = "sent" if created else ("connected" if link.status == 'accepted' else "pending")
            
            return Response({"status": status_msg})
        except BusinessPost.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

class ApplyToOpportunityAPIView(generics.CreateAPIView):
    serializer_class = BusinessApplicationSerializer
    permission_classes = (permissions.IsAuthenticated,)
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    def perform_create(self, serializer):
        post_id = self.request.data.get('post_id')
        post = get_object_or_404(BusinessPost, id=post_id)
        
        # Check if already applied
        if BusinessApplication.objects.filter(post=post, applicant=self.request.user).exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError("You have already applied to this opportunity")
        
        # Check if expired
        if post.is_expired():
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Application deadline has passed")
        
        application = serializer.save(
            post=post,
            applicant=self.request.user,
            status='pending'
        )
        
        # Increment application count
        post.applications_count += 1
        post.save(update_fields=['applications_count'])

class MyApplicationsAPIView(generics.ListAPIView):
    serializer_class = BusinessApplicationSerializer
    permission_classes = (permissions.IsAuthenticated,)
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        queryset = BusinessApplication.objects.filter(applicant=self.request.user).select_related('post', 'post__author', 'post__company')
        status_filter = self.request.query_params.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        return queryset.order_by('-created_at')
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

class CompanyProfileAPIView(generics.RetrieveUpdateAPIView):
    serializer_class = CompanyProfileSerializer
    permission_classes = (permissions.IsAuthenticated,)
    
    def get_object(self):
        company, created = CompanyProfile.objects.get_or_create(owner=self.request.user)
        return company
    
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
