from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from .models import KnowledgePost, Answer
from django.http import JsonResponse
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count
from interactions.services import InteractionService

def learn_feed_view(request):
    """Learn feed - PUBLIC ACCESS"""
    questions = KnowledgePost.objects.all().annotate(
        answer_count=Count('answers'),
        upvote_count=Count('upvoted_by')
    )
    
    # Topic filter
    topic = request.GET.get('topic')
    if topic:
        questions = questions.filter(topic=topic)
    
    # Status filter
    status = request.GET.get('status')
    if status == 'solved':
        questions = questions.filter(is_solved=True)
    elif status == 'open':
        questions = questions.filter(is_solved=False)
    elif status == 'unanswered':
        questions = questions.filter(answer_count=0)
    
    # Sorting
    sort = request.GET.get('sort', 'newest')
    if sort == 'oldest':
        questions = questions.order_by('created_at')
    elif sort == 'most_upvotes':
        questions = questions.order_by('-upvote_count', '-created_at')
    elif sort == 'most_answers':
        questions = questions.order_by('-answer_count', '-created_at')
    else:  # newest (default)
        questions = questions.order_by('-created_at')
    
    # Get unique topics for filter dropdown
    all_topics = KnowledgePost.objects.values_list('topic', flat=True).distinct().order_by('topic')
    
    # Pagination
    paginator = Paginator(questions, 15)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'learn_feed/feed.html', {
        'questions': page_obj,
        'page_obj': page_obj,
        'all_topics': all_topics,
        'current_topic': topic,
        'current_status': status,
        'current_sort': sort,
    })

def question_detail_view(request, question_uuid):
    """Question detail - PUBLIC ACCESS"""
    question = get_object_or_404(KnowledgePost, uuid=question_uuid)
    answers = question.answers.all().order_by('-is_correct', '-created_at')
    return render(request, 'learn_feed/question_detail.html', {
        'question': question, 
        'answers': answers
    })

@login_required
def knowledge_dashboard_view(request):
    my_questions = KnowledgePost.objects.filter(author=request.user).order_by('-created_at')
    my_answers = Answer.objects.filter(author=request.user).order_by('-created_at')
    
    # Calculate stats
    solved_count = my_questions.filter(is_solved=True).count()
    accepted_answers = my_answers.filter(is_correct=True).count()
    
    return render(request, 'learn_feed/dashboard.html', {
        'my_questions': my_questions,
        'my_answers': my_answers,
        'solved_count': solved_count,
        'accepted_answers': accepted_answers,
    })

@login_required
def delete_question(request, question_uuid):
    question = get_object_or_404(KnowledgePost, uuid=question_uuid)
    if request.user == question.author:
        question.delete()
        messages.success(request, "Question deleted.")
    return redirect('learn_feed:feed')

@login_required
def edit_question(request, question_uuid):
    question = get_object_or_404(KnowledgePost, uuid=question_uuid)
    if request.user != question.author:
        return redirect('learn_feed:question_detail', question_uuid=question.uuid)
        
    if request.method == 'POST':
        question.question = request.POST.get('question', question.question)
        question.context_details = request.POST.get('context_details', question.context_details)
        question.topic = request.POST.get('topic', question.topic)
        question.save()
        messages.success(request, "Question updated.")
        return redirect('learn_feed:question_detail', question_uuid=question.uuid)
            
    return render(request, 'learn_feed/edit_question.html', {'question': question})

@login_required
def create_question_view(request):
    if request.method == 'POST':
        question = request.POST.get('question')
        context_details = request.POST.get('context_details')
        topic = request.POST.get('topic', 'General')
        
        if question:
            new_q = KnowledgePost.objects.create(
                author=request.user,
                question=question,
                context_details=context_details,
                topic=topic
            )
            # Process interactions in context
            InteractionService.process_content(context_details, request.user, new_q)
            
            messages.success(request, "Question posted successfully!")
            return redirect('learn_feed:question_detail', question_uuid=new_q.uuid)
        else:
            messages.warning(request, "Please enter a question.")
            
    return redirect('learn_feed:feed')

from notifications.services import NotificationService

@login_required
def answer_question_view(request, question_uuid):
    if request.method == 'POST':
        question = get_object_or_404(KnowledgePost, uuid=question_uuid)
        content = request.POST.get('content')
        if content:
            answer = Answer.objects.create(
                post=question,
                author=request.user,
                content=content
            )
            # Process interactions
            InteractionService.process_content(content, request.user, answer)
            
            # Trigger Notification
            NotificationService.create_notification(request.user, question.author, 'answer', question)
            
            messages.success(request, "Answer posted!")
    return redirect('learn_feed:question_detail', question_uuid=question_uuid)

@login_required
def toggle_upvote(request, question_uuid):
    question = get_object_or_404(KnowledgePost, uuid=question_uuid)
    if request.user in question.upvoted_by.all():
        question.upvoted_by.remove(request.user)
        upvoted = False
    else:
        question.upvoted_by.add(request.user)
        upvoted = True
        
        # Trigger Notification
        NotificationService.create_notification(request.user, question.author, 'like', question) # Reusing 'like' icon/logic
    
    return JsonResponse({
        'upvoted': upvoted,
        'count': question.upvotes
    })

@login_required
def solve_question(request, question_uuid):
    """Toggle solved status of a question (only by author)"""
    question = get_object_or_404(KnowledgePost, uuid=question_uuid)
    
    if request.user != question.author:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    question.is_solved = not question.is_solved
    question.save()
    
    return JsonResponse({
        'status': 'success',
        'is_solved': question.is_solved
    })

@login_required
def mark_answer_correct(request, answer_uuid):
    """Mark/unmark an answer as correct (only by question author)"""
    answer = get_object_or_404(Answer, uuid=answer_uuid)
    question = answer.post
    
    if request.user != question.author:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    # Toggle the correct status
    if answer.is_correct:
        answer.is_correct = False
        answer.save()
    else:
        # Unmark any previously correct answer
        question.answers.filter(is_correct=True).update(is_correct=False)
        answer.is_correct = True
        answer.save()
        
        # Also mark question as solved if marking an answer correct
        if not question.is_solved:
            question.is_solved = True
            question.save()
        
        # Notify the answer author
        if answer.author != request.user:
            NotificationService.create_notification(
                request.user, answer.author, 'like', question
            )
    
    return JsonResponse({
        'status': 'success',
        'is_correct': answer.is_correct,
        'question_solved': question.is_solved
    })

@login_required
def delete_answer(request, answer_uuid):
    """Delete an answer (only by answer author or question author)"""
    answer = get_object_or_404(Answer, uuid=answer_uuid)
    question = answer.post
    
    if request.user not in [answer.author, question.author]:
        messages.error(request, "You cannot delete this answer.")
        return redirect('learn_feed:question_detail', question_uuid=question.uuid)
    
    answer.delete()
    messages.success(request, "Answer deleted.")
    return redirect('learn_feed:question_detail', question_uuid=question.uuid)

@login_required
def edit_answer(request, answer_uuid):
    """Edit an answer (only by answer author)"""
    answer = get_object_or_404(Answer, uuid=answer_uuid)
    
    if request.user != answer.author:
        return JsonResponse({'error': 'Unauthorized'}, status=403)
    
    if request.method == 'POST':
        content = request.POST.get('content')
        if content:
            answer.content = content
            answer.save()
            messages.success(request, "Answer updated.")
        return redirect('learn_feed:question_detail', question_uuid=answer.post.uuid)
    
    return JsonResponse({
        'uuid': answer.uuid,
        'content': answer.content
    })