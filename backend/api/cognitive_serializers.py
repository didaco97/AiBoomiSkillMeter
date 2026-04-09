from rest_framework import serializers

from .models import (
    CognitiveBehaviorLog,
    CognitiveProfile,
    Concept,
    ConceptCognitiveScore,
    RecallSession,
)


class CognitiveSignalEventSerializer(serializers.Serializer):
    eventType = serializers.ChoiceField(
        source='event_type',
        choices=[choice[0] for choice in CognitiveBehaviorLog.EVENT_TYPES],
    )
    metadata = serializers.JSONField(required=False)
    timestamp = serializers.DateTimeField()


class CognitiveSignalBatchSerializer(serializers.Serializer):
    conceptId = serializers.PrimaryKeyRelatedField(source='concept', queryset=Concept.objects.all())
    events = CognitiveSignalEventSerializer(many=True)


class ExplanationEvaluationRequestSerializer(serializers.Serializer):
    explanation = serializers.CharField(max_length=5000)


class ConceptCognitiveScoreSerializer(serializers.ModelSerializer):
    conceptTitle = serializers.CharField(source='concept.title', read_only=True)
    chapterTitle = serializers.CharField(source='concept.chapter.title', read_only=True)
    courseTitle = serializers.CharField(source='concept.chapter.course.title', read_only=True)

    class Meta:
        model = ConceptCognitiveScore
        fields = (
            'id',
            'concept',
            'conceptTitle',
            'chapterTitle',
            'courseTitle',
            'comprehension_speed',
            'retention_strength',
            'reasoning_depth_score',
            'attention_consistency',
            'confidence_stability',
            'retention_risk',
            'reasoning_depth',
            'lag_type',
            'lag_severity',
            'recommended_action',
            'ai_explanation',
            'explanation_evaluation',
            'raw_signals',
            'assessed_at',
        )


class RecallSessionSerializer(serializers.ModelSerializer):
    conceptTitle = serializers.CharField(source='concept.title', read_only=True)
    chapterTitle = serializers.CharField(source='concept.chapter.title', read_only=True)

    class Meta:
        model = RecallSession
        fields = (
            'id',
            'concept',
            'conceptTitle',
            'chapterTitle',
            'scheduled_date',
            'repetition_number',
            'interval_days',
            'easiness_factor',
            'score',
            'retention_delta',
            'completed',
            'completed_at',
        )


class CognitiveProfileSerializer(serializers.ModelSerializer):
    overallCognitiveIndex = serializers.IntegerField(source='overall_cognitive_index', read_only=True)

    class Meta:
        model = CognitiveProfile
        fields = (
            'id',
            'comprehension_speed',
            'retention_strength',
            'reasoning_depth_score',
            'attention_consistency',
            'confidence_stability',
            'dominant_lag_type',
            'best_focus_window',
            'total_concepts_scored',
            'last_updated',
            'overallCognitiveIndex',
        )


class RecallCompletionSerializer(serializers.Serializer):
    score = serializers.FloatField(min_value=0, max_value=100)
