from django.shortcuts import get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.contrib.contenttypes.models import ContentType
from .models import Report

@login_required
def submit_report(request):
    if request.method == 'POST':
        content_type_str = request.POST.get('content_type') # format: "app_label.model"
        object_id = request.POST.get('object_id')
        reason = request.POST.get('reason')
        description = request.POST.get('description', '')

        if not (content_type_str and object_id and reason):
            return JsonResponse({'status': 'error', 'message': 'Missing fields'}, status=400)

        try:
            app_label, model = content_type_str.split('.')
            ct = ContentType.objects.get(app_label=app_label, model=model)
            
            Report.objects.create(
                reporter=request.user,
                content_type=ct,
                object_id=object_id,
                reason=reason,
                description=description
            )
            return JsonResponse({'status': 'success', 'message': 'Report submitted.'})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=500)
    
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)