from collections import defaultdict
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .cognitive_serializers import (
    CognitiveProfileSerializer,
    CognitiveSignalBatchSerializer,
    ConceptCognitiveScoreSerializer,
    ExplanationEvaluationRequestSerializer,
    RecallCompletionSerializer,
    RecallSessionSerializer,
)
from .cognitive_services import (
    CognitiveScoringService,
    ExplanationEvaluationService,
    RecallSchedulingService,
    WeeklyBriefService,
)
from .models import CognitiveBehaviorLog, CognitiveProfile, Concept, ConceptCognitiveScore, RecallSession
from .query_helpers import user_has_roadmap_for_concept


def calculate_concept_index(score):
    return round(
        (score.comprehension_speed * 0.25)
        + (score.retention_strength * 0.30)
        + (score.reasoning_depth_score * 0.20)
        + (score.attention_consistency * 0.15)
        + (score.confidence_stability * 0.10)
    )


def build_velocity_series(scores):
    points = [
        {
            'date': timezone.localtime(score.assessed_at).date().isoformat(),
            'comprehension_speed': score.comprehension_speed,
        }
        for score in scores
    ]

    per_day = defaultdict(list)
    for point in points:
        per_day[point['date']].append(point['comprehension_speed'])

    return [
        {
            'date': date,
            'comprehension_speed': round(sum(values) / len(values), 2),
        }
        for date, values in sorted(per_day.items())
    ]


def build_retention_decay_series(scores, horizon_days=7):
    today = timezone.localdate()
    decay_per_day = {
        'low': 3,
        'medium': 5,
        'high': 8,
    }
    series = []

    for offset in range(horizon_days):
        target_date = today + timedelta(days=offset)
        projected = []
        for score in scores:
            assessed_date = timezone.localtime(score.assessed_at).date()
            days_since_assessed = max(0, (target_date - assessed_date).days)
            projected.append(
                max(
                    0,
                    score.retention_strength - (decay_per_day[score.retention_risk] * days_since_assessed),
                )
            )

        series.append(
            {
                'date': target_date.isoformat(),
                'retention_strength': round(sum(projected) / len(projected), 2) if projected else 0,
            }
        )

    return series


def build_radar_data(profile):
    return [
        {'metric': 'Comprehension', 'value': profile.comprehension_speed},
        {'metric': 'Retention', 'value': profile.retention_strength},
        {'metric': 'Reasoning', 'value': profile.reasoning_depth_score},
        {'metric': 'Attention', 'value': profile.attention_consistency},
        {'metric': 'Confidence', 'value': profile.confidence_stability},
    ]


def build_heatmap_data(scores):
    return [
        {
            'conceptId': score.concept_id,
            'conceptTitle': score.concept.title,
            'chapterTitle': score.concept.chapter.title,
            'courseTitle': score.concept.chapter.course.title,
            'cognitive_index': calculate_concept_index(score),
            'retention_risk': score.retention_risk,
            'lag_type': score.lag_type,
            'lag_severity': score.lag_severity,
            'assessed_at': score.assessed_at,
        }
        for score in scores
    ]


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def log_cognitive_signals(request):
    serializer = CognitiveSignalBatchSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    concept = serializer.validated_data['concept']
    if not user_has_roadmap_for_concept(request.user, concept):
        return Response(
            {'error': 'You can only log cognitive signals for concepts in your enrolled roadmaps.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    events = serializer.validated_data.get('events', [])
    if not events:
        return Response({'status': 'ok', 'created': 0})

    logs = [
        CognitiveBehaviorLog(
            user=request.user,
            concept=concept,
            event_type=event['event_type'],
            metadata=event.get('metadata') or {},
            timestamp=event['timestamp'],
        )
        for event in events
    ]

    with transaction.atomic():
        CognitiveBehaviorLog.objects.bulk_create(logs)

    return Response({'status': 'ok', 'created': len(logs)}, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def evaluate_concept_explanation(request, concept_id):
    try:
        concept = Concept.objects.get(id=concept_id)
    except Concept.DoesNotExist:
        return Response({'error': 'Concept not found'}, status=status.HTTP_404_NOT_FOUND)

    if not user_has_roadmap_for_concept(request.user, concept):
        return Response({'error': 'Concept is not part of your enrolled roadmaps.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = ExplanationEvaluationRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    evaluation = ExplanationEvaluationService().evaluate(
        request.user,
        concept,
        serializer.validated_data['explanation'],
    )

    return Response(evaluation, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cognitive_profile_view(request):
    if ConceptCognitiveScore.objects.filter(user=request.user).exists():
        profile = CognitiveScoringService().update_profile(request.user)
    else:
        profile, _ = CognitiveProfile.objects.get_or_create(user=request.user)

    serializer = CognitiveProfileSerializer(profile)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cognitive_lag_zones_view(request):
    scores = ConceptCognitiveScore.objects.filter(user=request.user).exclude(lag_type='none')
    serializer = ConceptCognitiveScoreSerializer(scores, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cognitive_velocity_view(request):
    scores = ConceptCognitiveScore.objects.filter(user=request.user).order_by('assessed_at')
    return Response(build_velocity_series(scores))


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def recall_schedule_view(request):
    RecallSchedulingService().sync_due_recall_tasks(request.user)
    sessions = RecallSession.objects.filter(
        user=request.user,
        completed=False,
    ).select_related('concept', 'concept__chapter').order_by('scheduled_date', 'repetition_number')
    serializer = RecallSessionSerializer(sessions, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def complete_recall_session_view(request, recall_id):
    try:
        session = RecallSession.objects.select_related('concept').get(
            id=recall_id,
            user=request.user,
        )
    except RecallSession.DoesNotExist:
        return Response({'error': 'Recall session not found'}, status=status.HTTP_404_NOT_FOUND)

    if session.completed:
        return Response({'error': 'Recall session already completed'}, status=status.HTTP_400_BAD_REQUEST)

    serializer = RecallCompletionSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    completed_session, next_session = RecallSchedulingService().complete_session(
        session,
        serializer.validated_data['score'],
    )

    return Response(
        {
            'completedSession': RecallSessionSerializer(completed_session).data,
            'nextSession': RecallSessionSerializer(next_session).data if next_session else None,
        },
        status=status.HTTP_200_OK,
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def cognitive_dashboard_view(request):
    scores = list(
        ConceptCognitiveScore.objects.filter(user=request.user)
        .select_related('concept', 'concept__chapter', 'concept__chapter__course')
        .order_by('-assessed_at')
    )

    if scores:
        profile = CognitiveScoringService().update_profile(request.user)
    else:
        profile, _ = CognitiveProfile.objects.get_or_create(user=request.user)

    lag_scores = [score for score in scores if score.lag_type != 'none']
    pending_recall_qs = RecallSession.objects.filter(
        user=request.user,
        completed=False,
    ).select_related('concept', 'concept__chapter').order_by('scheduled_date', 'repetition_number')
    pending_recall_count = pending_recall_qs.count()
    recall_sessions = pending_recall_qs[:10]

    payload = {
        'profile': CognitiveProfileSerializer(profile).data,
        'summary': {
            'scoredConcepts': len(scores),
            'laggedConcepts': len(lag_scores),
            'pendingRecallCount': pending_recall_count,
            'highRiskConcepts': sum(1 for score in scores if score.retention_risk == 'high'),
        },
        'heatmap': build_heatmap_data(scores),
        'radar': build_radar_data(profile),
        'lagZones': ConceptCognitiveScoreSerializer(lag_scores, many=True).data,
        'velocity': build_velocity_series(list(reversed(scores))),
        'retentionDecay': build_retention_decay_series(scores),
        'recallSchedule': RecallSessionSerializer(recall_sessions, many=True).data,
        'weeklyBrief': None,
    }
    return Response(payload)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def weekly_brief_view(request):
    brief = WeeklyBriefService().generate(request.user)
    return Response(brief, status=status.HTTP_200_OK)
