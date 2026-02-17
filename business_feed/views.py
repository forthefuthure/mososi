from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import BusinessPost, CompanyProfile, BusinessApplication, SavedSearch
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Q, Count, F, DecimalField, Case, When, IntegerField
from django.db.models.functions import Coalesce
from connection.models import Link
from django.contrib.auth.models import User
from interactions.services import InteractionService
from django.utils import timezone
from django.core.paginator import Paginator
import json
import logging

logger = logging.getLogger(__name__)

def business_feed_view(request):
    """Enhanced business feed with advanced filtering - PUBLIC ACCESS"""
    posts = BusinessPost.objects.select_related('author', 'author__profile', 'company').prefetch_related('saved_by', 'applications')
    
    # Advanced filtering
    opportunity_type = request.GET.get('type')
    industry = request.GET.get('industry')
    work_type = request.GET.get('work_type')
    location_query = request.GET.get('location')
    budget_min = request.GET.get('budget_min')
    budget_max = request.GET.get('budget_max')
    currency = request.GET.get('currency', 'USD')
    sort_by = request.GET.get('sort', 'newest')  # newest, budget_high, deadline, popular
    
    # Apply filters
    if opportunity_type:
        posts = posts.filter(opportunity_type=opportunity_type)
    if industry:
        posts = posts.filter(industry__icontains=industry)
    if work_type:
        posts = posts.filter(work_type=work_type)
    if location_query:
        posts = posts.filter(location__icontains=location_query)
    if budget_min:
        try:
            posts = posts.filter(budget_max__gte=float(budget_min), currency=currency)
        except ValueError:
            pass
    if budget_max:
        try:
            posts = posts.filter(budget_min__lte=float(budget_max), currency=currency)
        except ValueError:
            pass
    
    # Exclude expired posts by default (unless specifically requested)
    if not request.GET.get('include_expired'):
        posts = posts.filter(
            Q(application_deadline__isnull=True) | Q(application_deadline__gte=timezone.now())
        )
    
    # Sorting
    if sort_by == 'budget_high':
        posts = posts.order_by('-budget_max', '-created_at')
    elif sort_by == 'deadline':
        posts = posts.order_by('application_deadline', '-created_at')
    elif sort_by == 'popular':
        posts = posts.annotate(
            popularity=Coalesce('views_count', 0) + Coalesce('applications_count', 0) * 2
        ).order_by('-popularity', '-created_at')
    else:  # newest
        posts = posts.order_by('-is_featured', '-created_at')
    
    # Pagination
    paginator = Paginator(posts, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get filter options for UI
    industries = BusinessPost.objects.values_list('industry', flat=True).distinct().exclude(industry='')
    
    context = {
        'posts': page_obj,
        'industries': industries,
        'current_filters': {
            'type': opportunity_type,
            'industry': industry,
            'work_type': work_type,
            'location': location_query,
            'budget_min': budget_min,
            'budget_max': budget_max,
            'currency': currency,
            'sort': sort_by,
        }
    }
    
    return render(request, 'business_feed/feed.html', context)

@login_required
def collaborations_dashboard_view(request):
    """Dashboard to view accepted, requested, and pending collaborations."""
    # We use the Link model for collaborations as well
    received_requests = Link.objects.filter(receiver=request.user, status='pending')
    sent_requests = Link.objects.filter(sender=request.user, status='pending')
    accepted_collabs = Link.objects.filter(
        (Q(sender=request.user) | Q(receiver=request.user)),
        status='accepted'
    )
    
    saved_posts = request.user.saved_business_posts.all().order_by('-created_at')

    return render(request, 'business_feed/collaborations.html', {
        'received': received_requests,
        'sent': sent_requests,
        'accepted': accepted_collabs,
        'saved_posts': saved_posts
    })

@login_required
def create_business_post_view(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        industry = request.POST.get('industry')
        opportunity_type = request.POST.get('opportunity_type')
        
        # Get company if exists
        company_id = request.POST.get('company_id')
        company = None
        if company_id:
            try:
                company = CompanyProfile.objects.get(id=company_id, owner=request.user)
            except CompanyProfile.DoesNotExist:
                pass
        
        # Enhanced fields
        budget_min = request.POST.get('budget_min')
        budget_max = request.POST.get('budget_max')
        currency = request.POST.get('currency', 'USD')
        work_type = request.POST.get('work_type')
        location = request.POST.get('location')
        timeline = request.POST.get('timeline')
        application_deadline = request.POST.get('application_deadline')
        positions_available = request.POST.get('positions_available', 1)
        benefits = request.POST.get('benefits')
        required_skills_str = request.POST.get('required_skills', '')
        preferred_qualifications = request.POST.get('preferred_qualifications')
        is_featured = request.POST.get('is_featured') == 'on'
        is_premium = request.POST.get('is_premium') == 'on'
        
        # Parse skills (comma-separated)
        required_skills = [s.strip() for s in required_skills_str.split(',') if s.strip()]
        
        if title and description:
            post = BusinessPost.objects.create(
                author=request.user,
                company=company,
                title=title,
                description=description,
                industry=industry,
                opportunity_type=opportunity_type,
                is_collaboration_open=True,
                budget_min=float(budget_min) if budget_min else None,
                budget_max=float(budget_max) if budget_max else None,
                currency=currency,
                work_type=work_type or None,
                location=location or None,
                timeline=timeline or None,
                application_deadline=application_deadline if application_deadline else None,
                positions_available=int(positions_available) if positions_available else 1,
                benefits=benefits or None,
                required_skills=required_skills,
                preferred_qualifications=preferred_qualifications or None,
                is_featured=is_featured,
                is_premium=is_premium,
            )
            
            # Handle image upload to Cloudinary (like normal feed posts)
            if 'image' in request.FILES:
                image = request.FILES['image']
                try:
                    import cloudinary
                    import cloudinary.uploader
                    from media_storage.models import CloudinaryMedia
                    
                    # Upload to Cloudinary
                    upload_result = cloudinary.uploader.upload(
                        image,
                        folder=f'posts/business/{request.user.id}',
                        resource_type='image'
                    )
                    
                    # Create CloudinaryMedia record
                    cloudinary_image = CloudinaryMedia.objects.create(
                        public_id=upload_result['public_id'],
                        secure_url=upload_result['secure_url'],
                        resource_type=upload_result.get('resource_type', 'image'),
                        format=upload_result.get('format', ''),
                        width=upload_result.get('width'),
                        height=upload_result.get('height'),
                        bytes=upload_result.get('bytes'),
                        folder=upload_result.get('folder', ''),
                        version=str(upload_result.get('version', '')),
                        uploaded_by=request.user,
                        purpose='business_post_image'
                    )
                    
                    # Store the Cloudinary URL in the image field
                    post.image = cloudinary_image.secure_url
                    post.save()
                    
                except Exception as e:
                    logger.error(f"Failed to upload business post image to Cloudinary: {e}")
                    # Continue without image if upload fails
            
            # Process interactions in description
            InteractionService.process_content(description, request.user, post)
            
            messages.success(request, "Opportunity posted successfully!")
        else:
            messages.warning(request, "Please fill in all required fields.")
            
    return redirect('business_feed:feed')

@login_required
def delete_post(request, post_uuid):
    post = get_object_or_404(BusinessPost, uuid=post_uuid)
    if request.user == post.author:
        post.delete()
        messages.success(request, "Opportunity removed.")
    return redirect('business_feed:feed')

@login_required
def edit_post(request, post_uuid):
    post = get_object_or_404(BusinessPost, uuid=post_uuid)
    if request.user != post.author:
        return redirect('business_feed:feed')
        
    if request.method == 'POST':
        post.title = request.POST.get('title', post.title)
        post.description = request.POST.get('description', post.description)
        post.industry = request.POST.get('industry', post.industry)
        post.opportunity_type = request.POST.get('opportunity_type', post.opportunity_type)
        post.budget_min = float(request.POST.get('budget_min')) if request.POST.get('budget_min') else None
        post.budget_max = float(request.POST.get('budget_max')) if request.POST.get('budget_max') else None
        post.currency = request.POST.get('currency', post.currency)
        post.work_type = request.POST.get('work_type') or None
        post.location = request.POST.get('location') or None
        post.timeline = request.POST.get('timeline') or None
        post.application_deadline = request.POST.get('application_deadline') if request.POST.get('application_deadline') else None
        post.positions_available = int(request.POST.get('positions_available', post.positions_available))
        post.benefits = request.POST.get('benefits') or None
        post.preferred_qualifications = request.POST.get('preferred_qualifications') or None
        
        # Handle skills
        required_skills_str = request.POST.get('required_skills', '')
        post.required_skills = [s.strip() for s in required_skills_str.split(',') if s.strip()]
        
        # Handle image upload to Cloudinary (like normal feed posts)
        if 'image' in request.FILES:
            image = request.FILES['image']
            try:
                import cloudinary
                import cloudinary.uploader
                from media_storage.models import CloudinaryMedia
                
                # Upload to Cloudinary
                upload_result = cloudinary.uploader.upload(
                    image,
                    folder=f'posts/business/{request.user.id}',
                    resource_type='image'
                )
                
                # Create CloudinaryMedia record
                cloudinary_image = CloudinaryMedia.objects.create(
                    public_id=upload_result['public_id'],
                    secure_url=upload_result['secure_url'],
                    resource_type=upload_result.get('resource_type', 'image'),
                    format=upload_result.get('format', ''),
                    width=upload_result.get('width'),
                    height=upload_result.get('height'),
                    bytes=upload_result.get('bytes'),
                    folder=upload_result.get('folder', ''),
                    version=str(upload_result.get('version', '')),
                    uploaded_by=request.user,
                    purpose='business_post_image'
                )
                
                # Store the Cloudinary URL in the image field
                post.image = cloudinary_image.secure_url
                
            except Exception as e:
                logger.error(f"Failed to upload business post image to Cloudinary: {e}")
                # Continue without updating image if upload fails
        
        post.save()
        messages.success(request, "Opportunity updated.")
        return redirect('business_feed:feed')
            
    return render(request, 'business_feed/edit_post.html', {'post': post})

@login_required
def toggle_save_business_post(request, post_uuid):
    post = get_object_or_404(BusinessPost, uuid=post_uuid)
    if request.user in post.saved_by.all():
        post.saved_by.remove(request.user)
        saved = False
    else:
        post.saved_by.add(request.user)
        saved = True
    return JsonResponse({'saved': saved})

from notifications.services import NotificationService



@login_required

def request_collaboration(request, post_uuid):

    post = get_object_or_404(BusinessPost, uuid=post_uuid)

    target_user = post.author

    

    if target_user == request.user:

        return JsonResponse({'status': 'error', 'message': 'Cannot collaborate with yourself'})



    # Check if link already exists

    link, created = Link.objects.get_or_create(sender=request.user, receiver=target_user)

    

    if not created:

        if link.status == 'accepted':

            return JsonResponse({'status': 'connected', 'message': 'Already connected'})

        return JsonResponse({'status': 'pending', 'message': 'Request already sent'})

    

    # Trigger Notification

    NotificationService.create_notification(request.user, target_user, 'collab', post)

    

    return JsonResponse({'status': 'sent', 'message': 'Collaboration request sent'})


# New views for enhanced features

@login_required
def apply_to_opportunity(request, post_uuid):
    """Apply to a business opportunity"""
    post = get_object_or_404(BusinessPost, uuid=post_uuid)
    
    # Check if already applied
    if BusinessApplication.objects.filter(post=post, applicant=request.user).exists():
        return JsonResponse({'status': 'error', 'message': 'You have already applied to this opportunity'}, status=400)
    
    # Check if expired
    if post.is_expired():
        return JsonResponse({'status': 'error', 'message': 'Application deadline has passed'}, status=400)
    
    if request.method == 'POST':
        cover_letter = request.POST.get('cover_letter', '')
        portfolio_url = request.POST.get('portfolio_url', '')
        notes = request.POST.get('notes', '')
        
        application = BusinessApplication.objects.create(
            post=post,
            applicant=request.user,
            cover_letter=cover_letter,
            portfolio_url=portfolio_url,
            notes=notes,
            status='pending'
        )
        
        # Handle resume upload
        if 'resume' in request.FILES:
            application.resume = request.FILES['resume']
            application.save()
        
        # Increment application count
        post.applications_count += 1
        post.save(update_fields=['applications_count'])
        
        # Send notification to post author
        from notifications.services import NotificationService
        NotificationService.create_notification(
            request.user, post.author, 'application', post, 
            message=f"{request.user.username} applied to your opportunity: {post.title}"
        )
        
        return JsonResponse({'status': 'success', 'message': 'Application submitted successfully'})
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)


@login_required
def my_applications_view(request):
    """View user's applications"""
    applications = BusinessApplication.objects.filter(applicant=request.user).select_related('post', 'post__author', 'post__company').order_by('-created_at')
    
    # Filter by status if provided
    status_filter = request.GET.get('status')
    if status_filter:
        applications = applications.filter(status=status_filter)
    
    context = {
        'applications': applications,
        'status_filter': status_filter,
    }
    return render(request, 'business_feed/my_applications.html', context)


@login_required
def manage_applications_view(request, post_uuid):
    """Manage applications for a post (post author only)"""
    post = get_object_or_404(BusinessPost, uuid=post_uuid)
    
    if post.author != request.user:
        messages.error(request, "You don't have permission to manage this post's applications.")
        return redirect('business_feed:feed')
    
    applications = BusinessApplication.objects.filter(post=post).select_related('applicant', 'applicant__profile').order_by('-created_at')
    
    # Filter by status
    status_filter = request.GET.get('status')
    if status_filter:
        applications = applications.filter(status=status_filter)
    
    context = {
        'post': post,
        'applications': applications,
        'status_filter': status_filter,
    }
    return render(request, 'business_feed/manage_applications.html', context)


@login_required
def update_application_status(request, application_uuid):
    """Update application status (AJAX)"""
    application = get_object_or_404(BusinessApplication, uuid=application_uuid)
    
    # Check permission
    if application.post.author != request.user:
        return JsonResponse({'status': 'error', 'message': 'Permission denied'}, status=403)
    
    if request.method == 'POST':
        new_status = request.POST.get('status')
        admin_notes = request.POST.get('admin_notes', '')
        
        if new_status in dict(BusinessApplication.STATUS_CHOICES):
            application.status = new_status
            if admin_notes:
                application.admin_notes = admin_notes
            application.save()
            
            # Send notification to applicant
            from notifications.services import NotificationService
            NotificationService.create_notification(
                request.user, application.applicant, 'application_update', application.post,
                message=f"Your application status changed to: {new_status}"
            )
            
            return JsonResponse({'status': 'success', 'message': 'Application status updated'})
    
    return JsonResponse({'status': 'error', 'message': 'Invalid request'}, status=400)


@login_required
def view_post(request, post_uuid):
    """View single post with details"""
    post = get_object_or_404(BusinessPost, uuid=post_uuid)
    
    # Increment view count
    post.increment_views()
    
    # Check if user has applied
    has_applied = False
    application = None
    if request.user.is_authenticated:
        try:
            application = BusinessApplication.objects.get(post=post, applicant=request.user)
            has_applied = True
        except BusinessApplication.DoesNotExist:
            pass
    
    context = {
        'post': post,
        'has_applied': has_applied,
        'application': application,
    }
    return render(request, 'business_feed/post_detail.html', context)


@login_required
def create_company_profile(request):
    """Create or update company profile"""
    company, created = CompanyProfile.objects.get_or_create(owner=request.user)
    
    if request.method == 'POST':
        company.company_name = request.POST.get('company_name', company.company_name)
        company.description = request.POST.get('description', company.description)
        company.industry = request.POST.get('industry', company.industry)
        company.company_size = request.POST.get('company_size', company.company_size)
        company.website = request.POST.get('website', company.website)
        company.location = request.POST.get('location', company.location)
        company.country = request.POST.get('country', company.country)
        
        # Handle company logo upload to Cloudinary
        if 'company_logo' in request.FILES:
            logo = request.FILES['company_logo']
            try:
                import cloudinary
                import cloudinary.uploader
                from media_storage.models import CloudinaryMedia
                
                # Upload to Cloudinary
                upload_result = cloudinary.uploader.upload(
                    logo,
                    folder=f'company_logos/{request.user.id}',
                    resource_type='image'
                )
                
                # Create CloudinaryMedia record
                cloudinary_logo = CloudinaryMedia.objects.create(
                    public_id=upload_result['public_id'],
                    secure_url=upload_result['secure_url'],
                    resource_type=upload_result.get('resource_type', 'image'),
                    format=upload_result.get('format', ''),
                    width=upload_result.get('width'),
                    height=upload_result.get('height'),
                    bytes=upload_result.get('bytes'),
                    folder=upload_result.get('folder', ''),
                    version=str(upload_result.get('version', '')),
                    uploaded_by=request.user,
                    purpose='company_logo'
                )
                
                # Store the Cloudinary URL
                company.company_logo = cloudinary_logo.secure_url
                
            except Exception as e:
                logger.error(f"Failed to upload company logo to Cloudinary: {e}")
                # Continue without updating logo if upload fails
        
        company.save()
        
        messages.success(request, f"Company profile {'created' if created else 'updated'} successfully!")
        return redirect('business_feed:company_profile')
    
    return render(request, 'business_feed/company_profile_form.html', {'company': company})


@login_required
def save_search(request):
    """Save a search with alerts"""
    if request.method == 'POST':
        name = request.POST.get('name')
        search_params = json.loads(request.POST.get('search_params', '{}'))
        email_alerts = request.POST.get('email_alerts') == 'true'
        
        if name:
            saved_search = SavedSearch.objects.create(
                user=request.user,
                name=name,
                search_params=search_params,
                email_alerts=email_alerts
            )
            return JsonResponse({'status': 'success', 'id': saved_search.id})
    
    return JsonResponse({'status': 'error'}, status=400)


@login_required
def delete_saved_search(request, search_uuid):
    """Delete a saved search"""
    saved_search = get_object_or_404(SavedSearch, uuid=search_uuid, user=request.user)
    saved_search.delete()
    return JsonResponse({'status': 'success'})


@login_required
def increment_post_views(request, post_uuid):
    """Increment post view count (AJAX)"""
    post = get_object_or_404(BusinessPost, uuid=post_uuid)
    post.increment_views()
    return JsonResponse({'views': post.views_count})