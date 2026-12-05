from rest_framework import serializers


class HistoryItemSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=["user", "assistant"])
    content = serializers.CharField(max_length=6000)


class AskSerializer(serializers.Serializer):
    message = serializers.CharField(max_length=1000)
    question_id = serializers.UUIDField(required=False)
    history = HistoryItemSerializer(many=True, required=False, max_length=8)
