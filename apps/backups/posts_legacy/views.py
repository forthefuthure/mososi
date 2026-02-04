# posts/views
from django.shortcuts import render, redirect, get_object_or_404
from django.shortcuts import render,redirect
from . import models
from django.contrib.auth.decorators import login_required


from django.db.models import Q
from connection.models import Link

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Post
from connection.models import Link

def home(request):
    creator_info = CreatorInfo.objects.all()
    return render(request, 'home.html', {'creator_info': creator_info})



from posts.models import Post
from thoughts.models import Thought


from django.core.paginator import Paginator
from django.http import JsonResponse
from django.template.loader import render_to_string

@login_required(login_url="accounts:login-view")
def list_posts_view(request):
    # Get linked users (friends)
    linked = Link.objects.filter(
        Q(sender=request.user) | Q(receiver=request.user),
        status='accepted'
    )
    linked_users = [
        link.receiver if link.sender == request.user else link.sender
        for link in linked
    ]

    # Get posts from friends or self
    posts = Post.objects.filter(user__in=linked_users + [request.user]).order_by('-created_at')

    # Fallback: if user has no connections, show global latest posts
    if not posts.exists():
        posts = Post.objects.all().order_by('-created_at')

    paginator = Paginator(posts, 5)  # 5 posts per load
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    # Handle AJAX infinite scroll requests
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        html = render_to_string('posts/post_list_partial.html', {'posts': page_obj}, request=request)
        return JsonResponse({
            'html': html,
            'has_next': page_obj.has_next()
        })

    return render(request, "posts/posts.html", {
        "posts": page_obj,
    })



@login_required(login_url="accounts:login-view")
def create_post_view(request):
    if request.method == "POST":
        title = request.POST.get("post-title")
        content = request.POST.get("post-content", "")
        image = request.FILES.get("post-image")

        if title and (content or image):
            models.Post.objects.create(
                user=request.user,
                title=title,
                content=content,
                image=image
            )
        return redirect("posts:list-posts-view")
    return redirect("posts:list-posts-view")

from django.core.paginator import Paginator

@login_required(login_url="accounts:login-view")
def post_display_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)

    thoughts_list = post.thoughts.order_by('-created_at')
    paginator = Paginator(thoughts_list, 5)  # 5 thoughts per page

    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, "posts/view_post.html", {
        "post_to_be_displayed": post,
        "page_obj": page_obj
    })



@login_required(login_url="accounts:login-view")
def delete_post_view (request,post_id):
    if models.Post.objects.filter(id=post_id).exists():
        post_to_be_deleted= models.Post.objects.get(id=post_id)
        models.Post.delete(post_to_be_deleted)
        return redirect("posts:list-posts-view")
    else:
        return redirect("posts:list-posts-view")


def edit_post_view (request,post_id):
    if models.Post.objects.filter(id=post_id).exists():
        post_to_be_edited = models.Post.objects.get(id=post_id)
        return render(request,"posts/edit_post.html",{"post_to_be_edited":post_to_be_edited})

# def edit_post_view_save (request,post_id):
#     if request.method == "POST":
#         title = request.POST.get("post-edited-title")
#         print(title)
#         content = request.POST.get("post-edited-content")
#         print(content)
#         id= int(request.POST.get("post-edited-id"))
#         print(id)
#         user= request.POST.get("post-edited-user")
#         print(user)
#         print("request methos is post")
#         if title and content and id :
#             if models.Post.objects.filter(id=id, user = user).exists():
#                 post_to_be_edited = models.Post.objects.get(id=post_id,user=user)
#                 post_to_be_edited.title = title
#                 post_to_be_edited.content = content
#                 post_to_be_edited.save()
#                 print("saved")
#                 return redirect ("posts:post-display-view",post_id)
#             else:
#                 print("not saved")
#                 return redirect("posts:edit-post-view",post_id)
#         else:
#             print("the code for here runs")
#             if models.Post.objects.filter(id=post_id).exists():
#                 post_to_be_edited = models.Post.objects.get(id=post_id)
#                 print("right here")
#                 return redirect("posts:edit-post-view",post_id)
#             else:
#                 return redirect("posts:list-posts-view")
            
#     else:
#         if models.Post.objects.filter(id=post_id).exists():
            
#             post_to_be_edited = models.Post.objects.get(id=post_id)
            
#             return render(request,"posts/edit_post.html",{"post_to_be_edited":post_to_be_edited})
#         else:
#             return redirect("posts:list-posts-view")
    




 



def edit_post_view_save(request, post_id):
    # GET request – show the form
    if request.method == "GET":
        post_to_be_edited = get_object_or_404(models.Post, id=post_id)
        return render(request, "posts/edit_post.html", {"post_to_be_edited": post_to_be_edited})

    # POST request – save the edits
    elif request.method == "POST":
        title = request.POST.get("post-edited-title")
        content = request.POST.get("post-edited-content")

        # Print for debugging (optional)
        print("Title:", title)
        print("Content:", content)
        print("Post ID:", post_id)

        # Ensure all fields are filled
        if not (title and content):
            print("Missing title or content")
            return redirect("posts:edit-post-view", post_id)

        # Fetch the post that belongs to the current user
        post_to_be_edited = get_object_or_404(models.Post, id=post_id, user=request.user)

        # Update fields
        post_to_be_edited.title = title
        post_to_be_edited.content = content
        post_to_be_edited.save()
        print("Saved successfully")

        return redirect("posts:post-display-view", post_id)


       
# Create your views here.
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.decorators import login_required
from .models import Post

@login_required
@require_POST
def toggle_like_view(request, post_id):
    post = Post.objects.get(id=post_id)
    user = request.user

    if user in post.likes.all():
        post.likes.remove(user)
        liked = False
    else:
        post.likes.add(user)
        liked = True

    return JsonResponse({
        'liked': liked,
        'total_likes': post.total_likes()
    })