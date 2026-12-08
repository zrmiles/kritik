from django.db import IntegrityError, transaction
from rest_framework import serializers, status
from rest_framework.exceptions import APIException

from games.models import Game

from .models import Review


class DuplicateReviewError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "duplicate_review"
    default_detail = {
        "game_id": ["Вы уже оставили рецензию на эту игру."],
        "code": default_code,
    }


class ReviewSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="author.public_name", read_only=True)
    is_owner = serializers.SerializerMethodField()
    game_id = serializers.PrimaryKeyRelatedField(
        source="game",
        queryset=Game.objects.all(),
        write_only=True,
    )

    class Meta:
        model = Review
        fields = (
            "id",
            "game_id",
            "author",
            "is_owner",
            "score",
            "text",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("created_at", "updated_at")

    def get_is_owner(self, review):
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated and review.author_id == request.user.id)

    def validate(self, attrs):
        if self.instance is None:
            request = self.context["request"]
            if Review.objects.filter(author=request.user, game=attrs["game"]).exists():
                raise DuplicateReviewError()
        elif "game" in attrs and attrs["game"] != self.instance.game:
            raise serializers.ValidationError({"game_id": "Игру существующей рецензии изменить нельзя."})
        return attrs

    def create(self, validated_data):
        # US-5, FR-4: проверка в validate() не спасает от двух одновременных запросов,
        # поэтому нарушение уникальности (author, game) в БД тоже отдаётся как 400, а не 500.
        author = self.context["request"].user
        try:
            with transaction.atomic():
                return Review.objects.create(author=author, **validated_data)
        except IntegrityError as exc:
            if not Review.objects.filter(author=author, game=validated_data["game"]).exists():
                raise
            raise DuplicateReviewError() from exc


class GameReviewSerializer(ReviewSerializer):
    helpful_count = serializers.IntegerField(read_only=True)
    is_helpful = serializers.BooleanField(read_only=True)

    class Meta(ReviewSerializer.Meta):
        fields = (*ReviewSerializer.Meta.fields, "helpful_count", "is_helpful")


class ReviewGameSerializer(serializers.ModelSerializer):
    class Meta:
        model = Game
        fields = ("id", "title", "cover_url", "poster_theme", "release_date")


class MyReviewSerializer(ReviewSerializer):
    game = ReviewGameSerializer(read_only=True)

    class Meta(ReviewSerializer.Meta):
        fields = (*ReviewSerializer.Meta.fields, "game")
