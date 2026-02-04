from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import permissions, status
from django.contrib.contenttypes.models import ContentType
from .models import Report

class ReportContentAPIView(APIView):
    """Report content (post, comment, etc.)"""
    permission_classes = (permissions.IsAuthenticated,)
    
    def post(self, request):
        content_type_str = request.data.get('content_type')  # format: "app_label.model"
        object_id = request.data.get('object_id')
        reason = request.data.get('reason')
        description = request.data.get('description', '')
        
        if not (content_type_str and object_id and reason):
            return Response({
                'success': False,
                'message': 'Missing required fields: content_type, object_id, reason'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        # Validate reason
        valid_reasons = [choice[0] for choice in Report.REASONS]
        if reason not in valid_reasons:
            return Response({
                'success': False,
                'message': f'Invalid reason. Must be one of: {", ".join(valid_reasons)}'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            app_label, model = content_type_str.split('.')
            ct = ContentType.objects.get(app_label=app_label, model=model.lower())
            
            Report.objects.create(
                reporter=request.user,
                content_type=ct,
                object_id=object_id,
                reason=reason,
                description=description
            )
            return Response({
                'success': True,
                'message': 'Report submitted successfully. Thank you for keeping Mososi safe.'
            }, status=status.HTTP_201_CREATED)
        except ValueError:
            return Response({
                'success': False,
                'message': 'Invalid content_type format. Use "app_label.model"'
            }, status=status.HTTP_400_BAD_REQUEST)
        except ContentType.DoesNotExist:
            return Response({
                'success': False,
                'message': 'Content type not found'
            }, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                'success': False,
                'message': f'Error submitting report: {str(e)}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
