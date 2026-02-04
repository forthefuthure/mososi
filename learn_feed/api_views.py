from rest_framework import generics, permissions, status
from rest_framework.response import Response
from .models import KnowledgePost, Answer
from .serializers import KnowledgePostSerializer, AnswerSerializer

class KnowledgePostListCreateAPIView(generics.ListCreateAPIView):
    serializer_class = KnowledgePostSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def get_queryset(self):
        topic = self.request.query_params.get('topic')
        if topic:
            return KnowledgePost.objects.filter(topic=topic).order_by('-created_at')
        return KnowledgePost.objects.all().order_by('-created_at')

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

class AnswerCreateAPIView(generics.CreateAPIView):
    serializer_class = AnswerSerializer
    permission_classes = (permissions.IsAuthenticated,)

    def perform_create(self, serializer):
        question = KnowledgePost.objects.get(pk=self.kwargs['question_id'])
        serializer.save(author=self.request.user, post=question)

class ToggleUpvoteAPIView(generics.GenericAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        try:
            post = KnowledgePost.objects.get(pk=pk)
            if request.user in post.upvoted_by.all():
                post.upvoted_by.remove(request.user)
                return Response({"upvoted": False})
            else:
                post.upvoted_by.add(request.user)
                return Response({"upvoted": True})
        except KnowledgePost.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)

class SolveQuestionAPIView(generics.GenericAPIView):
    permission_classes = (permissions.IsAuthenticated,)

    def post(self, request, pk):
        try:
            post = KnowledgePost.objects.get(pk=pk)
            if post.author != request.user:
                return Response(status=status.HTTP_403_FORBIDDEN)
            
            post.is_solved = True
            post.save()
            return Response({"status": "solved"})
        except KnowledgePost.DoesNotExist:
            return Response(status=status.HTTP_404_NOT_FOUND)
