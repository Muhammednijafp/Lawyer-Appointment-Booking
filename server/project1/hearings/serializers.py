from rest_framework import serializers
from .models import Hearing


class HearingSerializer(serializers.ModelSerializer):
    case_title = serializers.CharField(source='case.title', read_only=True)
    client_username = serializers.CharField(source='case.client.username', read_only=True)
    lawyer_username = serializers.CharField(source='case.lawyer.username', read_only=True)
    created_by_username = serializers.CharField(source='created_by.username', read_only=True)

    class Meta:
        model = Hearing
        fields = [
            'id',
            'case',
            'case_title',
            'client_username',
            'lawyer_username',
            'title',
            'court_name',
            'judge_name',
            'hearing_date',
            'status',
            'notes',
            'created_by',
            'created_by_username',
            'created_at',
            'updated_at',
        ]
        read_only_fields = ['created_by', 'created_at', 'updated_at']

