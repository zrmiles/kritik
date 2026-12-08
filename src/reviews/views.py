from django.db.models import BooleanField, Count, Exists, OuterRef, Value
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import ValidationError
from rest_framework.generics import CreateAPIView, ListAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.renderers import JSONRenderer
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Review, ReviewVote
from .serializers import GameReviewSerializer, MyReviewSerializer, ReviewSerializer


class GameReviewListView(ListAPIView):
    serializer_class = GameReviewSerializer
    permission_classes = (AllowAny,)
    pagination_class = None

    def get_queryset(self):
        user = self.request.user
        vote = Value(False, output_field=BooleanField())
        if user.is_authenticated:
            vote = Exists(ReviewVote.objects.filter(review_id=OuterRef("pk"), user=user))
        return (
            Review.objects.filter(game_id=self.kwargs["game_id"])
            .select_related("author")
            .annotate(helpful_count=Count("votes"), is_helpful=vote)
            .order_by("-created_at", "-pk")
        )


class ReviewHelpfulView(APIView):
    permission_classes = (IsAuthenticated,)

    def put(self, request, pk):
        review = self.get_review(pk, request.user)
        review.votes.get_or_create(user=request.user)
        return Response({"helpful_count": review.votes.count(), "is_helpful": True})

    def delete(self, request, pk):
        review = self.get_review(pk, request.user)
        review.votes.filter(user=request.user).delete()
        return Response({"helpful_count": review.votes.count(), "is_helpful": False})

    @staticmethod
    def get_review(pk, user):
        review = get_object_or_404(Review, pk=pk)
        if review.author_id == user.id:
            raise ValidationError({"detail": "Нельзя отметить свою рецензию как полезную."})
        return review


class ReviewCreateView(CreateAPIView):
    serializer_class = ReviewSerializer
    permission_classes = (IsAuthenticated,)
    renderer_classes = (JSONRenderer,)


class ReviewDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = ReviewSerializer
    permission_classes = (IsAuthenticated,)
    http_method_names = ("get", "patch", "delete", "options")

    def get_queryset(self):
        return Review.objects.filter(author=self.request.user).select_related("author", "game")


class MyReviewListView(ListAPIView):
    serializer_class = MyReviewSerializer
    permission_classes = (IsAuthenticated,)
    pagination_class = None

    def get_queryset(self):
        return Review.objects.filter(author=self.request.user).select_related("author", "game")
