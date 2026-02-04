from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import Thought
from posts.models import Post

@login_required
def add_thought_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.method == "POST":
        content = request.POST.get("thought-content")
        if content:
            Thought.objects.create(post=post, user=request.user, content=content)
    return redirect("posts:post-display-view", post_id=post.id)


@login_required
def view_all_thoughts_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    thoughts = post.thoughts.all()  # Query only thoughts for this post
    return render(request, "thoughts/all_thoughts.html", {
        "post": post,
        "thoughts": thoughts
    })


@login_required
def delete_thought_view(request, thought_id):
    thought = get_object_or_404(Thought, id=thought_id)
    post_id = thought.post.id
    if request.user == thought.user or request.user == thought.post.user:
        thought.delete()
    return redirect("posts:post-display-view", post_id=post_id)

from django.core.paginator import Paginator

@login_required
def view_all_thoughts_view(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    thoughts_list = post.thoughts.all()
    
    paginator = Paginator(thoughts_list, 5)  # 5 thoughts per page
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, "thoughts/all_thoughts.html", {
        "post": post,
        "page_obj": page_obj
    })



