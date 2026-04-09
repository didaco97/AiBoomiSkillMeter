import json
import re
from collections import Counter, defaultdict
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.models import User
from django.db import close_old_connections
from django.db.models import Avg
from django.utils import timezone

from .models import (
    AssessmentResult,
    CognitiveBehaviorLog,
    CognitiveProfile,
    Concept,
    ConceptCognitiveScore,
    DailyTask,
    RecallSession,
    StudySession,
)

RETENTION_STRENGTH_MAP = {
    'low': 85,
    'medium': 65,
    'high': 45,
}

REASONING_DEPTH_SCORE_MAP = {
    'surface': 40,
    'conceptual': 70,
    'transferable': 90,
}

LAG_ACTIONS = {
    'working_memory': 'Break this concept into smaller steps and revisit one step at a time before retaking the quiz.',
    'abstract_reasoning': 'Use a real-world analogy and rewrite the concept in your own words before practicing again.',
    'retention': 'Schedule a fast recall session tomorrow and test the idea from memory before rereading the notes.',
    'attention': 'Use a shorter focus block in Study Room and remove distractions before your next attempt.',
    'transfer': 'Solve one unfamiliar practice problem that uses this concept in a new situation.',
    'none': 'Keep your current rhythm and do one light recall check to lock this concept in.',
}

SAFE_COPY_REPLACEMENTS = {
    'brain score': 'learning profile',
    'brain map score': 'learning profile',
    'brain map': 'learning profile',
}


def get_generative_model(model_name='gemini-3-flash-preview'):
    if not settings.GEMINI_API_KEY:
        return None

    try:
        import google.generativeai as genai

        genai.configure(api_key=settings.GEMINI_API_KEY)
        return genai.GenerativeModel(model_name)
    except Exception:
        return None


def parse_json_response(response_text):
    if not response_text:
        return None

    try:
        return json.loads(response_text)
    except json.JSONDecodeError:
        start = response_text.find('{')
        end = response_text.rfind('}')
        if start == -1 or end == -1 or end <= start:
            return None
        try:
            return json.loads(response_text[start:end + 1])
        except json.JSONDecodeError:
            return None


def clamp_score(value, default=0):
    try:
        return max(0, min(100, int(round(float(value)))))
    except (TypeError, ValueError):
        return default


def clamp_scale(value, minimum=0, maximum=100, default=0):
    try:
        return max(minimum, min(maximum, int(round(float(value)))))
    except (TypeError, ValueError):
        return default


def safe_float(value, default=0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def recall_quality_from_score(score):
    if score >= 90:
        return 5
    if score >= 80:
        return 4
    if score >= 70:
        return 3
    if score >= 60:
        return 2
    if score >= 40:
        return 1
    return 0


def average_from_logs(logs, event_type, key):
    values = [
        safe_float(log.metadata.get(key), None)
        for log in logs
        if log.event_type == event_type and log.metadata.get(key) is not None
    ]
    values = [value for value in values if value is not None]
    if not values:
        return 0
    return round(sum(values) / len(values), 2)


def sanitize_copy(text):
    if not text:
        return ''

    cleaned = ' '.join(str(text).split())
    for source, target in SAFE_COPY_REPLACEMENTS.items():
        cleaned = re.sub(re.escape(source), target, cleaned, flags=re.IGNORECASE)
    return cleaned


class CognitiveScoringService:
    def score_concept(self, user, concept, *, use_ai=True):
        logs = list(
            CognitiveBehaviorLog.objects.filter(user=user, concept=concept).order_by('timestamp')
        )
        latest_assessment = AssessmentResult.objects.filter(
            user=user,
            assessment__concept=concept,
        ).order_by('-completed_at').first()
        latest_focus_session = StudySession.objects.filter(
            user=user,
            concept=concept,
        ).order_by('-ended_at').first()

        signals = self.aggregate_signals(logs, latest_assessment, latest_focus_session)
        ai_payload = self.request_ai_score(concept, signals) if use_ai else None
        normalized = self.normalize_score_payload(ai_payload, signals)

        score, _ = ConceptCognitiveScore.objects.update_or_create(
            user=user,
            concept=concept,
            defaults={
                'comprehension_speed': normalized['comprehension_speed'],
                'retention_strength': normalized['retention_strength'],
                'reasoning_depth_score': normalized['reasoning_depth_score'],
                'attention_consistency': normalized['attention_consistency'],
                'confidence_stability': normalized['confidence_stability'],
                'retention_risk': normalized['retention_risk'],
                'reasoning_depth': normalized['reasoning_depth'],
                'lag_type': normalized['lag_type'],
                'lag_severity': normalized['lag_severity'],
                'recommended_action': normalized['recommended_action'],
                'ai_explanation': normalized['ai_explanation'],
                'explanation_evaluation': signals.get('explanation_evaluation') or {},
                'raw_signals': signals,
            },
        )

        RecallSchedulingService().schedule_after_scoring(user, concept, score)
        self.update_profile(user)
        return score

    def aggregate_signals(self, logs, latest_assessment, latest_focus_session):
        latest_quiz_submit = next(
            (log for log in reversed(logs) if log.event_type == 'QUIZ_SUBMIT'),
            None,
        )
        latest_explanation = next(
            (log for log in reversed(logs) if log.event_type == 'EXPLANATION_EVALUATION'),
            None,
        )

        replay_count = sum(1 for log in logs if log.event_type == 'VIDEO_REPLAY')
        pause_count = sum(1 for log in logs if log.event_type == 'VIDEO_PAUSE')
        answer_changes = sum(1 for log in logs if log.event_type == 'QUIZ_CHANGE')

        max_watch_percentage = 0
        for log in logs:
            if log.event_type in {'VIDEO_PROGRESS', 'VIDEO_ABANDON'}:
                max_watch_percentage = max(
                    max_watch_percentage,
                    clamp_score(log.metadata.get('watch_percentage')),
                )

        assessment_score = latest_assessment.score if latest_assessment else clamp_score(
            latest_quiz_submit.metadata.get('score') if latest_quiz_submit else 0
        )
        notes_dwell_ms = average_from_logs(logs, 'NOTES_DWELL', 'dwell_ms')
        notes_scroll_velocity = average_from_logs(logs, 'NOTES_SCROLL', 'velocity_px_per_sec')
        avg_quiz_time_ms = average_from_logs(logs, 'QUIZ_ANSWER', 'time_ms')
        focus_pct = round(latest_focus_session.focus_percentage, 2) if latest_focus_session else None
        explanation_evaluation = latest_explanation.metadata if latest_explanation else {}

        attention_consistency = clamp_score(
            focus_pct if focus_pct is not None else max_watch_percentage * 0.8
        )
        comprehension_speed = clamp_score(
            88
            - (replay_count * 8)
            - (pause_count * 4)
            - (avg_quiz_time_ms / 2500)
            + (assessment_score / 8)
        )
        confidence_stability = clamp_score(
            92
            - (answer_changes * 14)
            - (avg_quiz_time_ms / 3500)
            + (assessment_score / 10)
        )

        if explanation_evaluation:
            reasoning_depth_score = clamp_score(
                (
                    explanation_evaluation.get('depth_score', 0)
                    + explanation_evaluation.get('accuracy_score', 0)
                    + explanation_evaluation.get('transfer_score', 0)
                ) / 3 * 10,
                default=55,
            )
        else:
            reasoning_depth_score = clamp_score((assessment_score * 0.6) + (comprehension_speed * 0.4))

        if reasoning_depth_score >= 80:
            reasoning_depth = 'transferable'
        elif reasoning_depth_score >= 55:
            reasoning_depth = 'conceptual'
        else:
            reasoning_depth = 'surface'

        if assessment_score >= 80 and confidence_stability >= 65:
            retention_risk = 'low'
        elif assessment_score >= 60:
            retention_risk = 'medium'
        else:
            retention_risk = 'high'

        retention_strength = clamp_score(
            RETENTION_STRENGTH_MAP[retention_risk] + (assessment_score * 0.15)
        )

        lag_type = 'none'
        severity_driver = 0

        if attention_consistency < 55:
            lag_type = 'attention'
            severity_driver = 55 - attention_consistency
        elif assessment_score < 55 and replay_count >= 3:
            lag_type = 'working_memory'
            severity_driver = 60 - assessment_score + replay_count * 3
        elif reasoning_depth == 'surface' and assessment_score < 70:
            lag_type = 'abstract_reasoning'
            severity_driver = 70 - max(reasoning_depth_score, assessment_score)
        elif reasoning_depth_score >= 70 and assessment_score < 60:
            lag_type = 'transfer'
            severity_driver = 65 - assessment_score
        elif retention_risk == 'high':
            lag_type = 'retention'
            severity_driver = 60 - assessment_score

        if lag_type == 'none':
            lag_severity = 'none'
        elif severity_driver >= 25:
            lag_severity = 'high'
        elif severity_driver >= 12:
            lag_severity = 'medium'
        else:
            lag_severity = 'low'

        return {
            'replay_count': replay_count,
            'pause_count': pause_count,
            'notes_dwell_ms': notes_dwell_ms,
            'notes_scroll_velocity': notes_scroll_velocity,
            'avg_quiz_time_ms': avg_quiz_time_ms,
            'answer_changes': answer_changes,
            'assessment_score': assessment_score,
            'focus_pct': focus_pct,
            'watch_percentage': max_watch_percentage,
            'explanation_evaluation': explanation_evaluation,
            'comprehension_speed': comprehension_speed,
            'retention_strength': retention_strength,
            'reasoning_depth_score': reasoning_depth_score,
            'attention_consistency': attention_consistency,
            'confidence_stability': confidence_stability,
            'retention_risk': retention_risk,
            'reasoning_depth': reasoning_depth,
            'lag_type': lag_type,
            'lag_severity': lag_severity,
        }

    def request_ai_score(self, concept, signals):
        model = get_generative_model()
        if model is None:
            return None

        prompt = f"""
You are a learning analytics specialist. Review the following concept study signals.

Concept title: {concept.title}
Concept description: {concept.description}
Replay count: {signals['replay_count']}
Pause count: {signals['pause_count']}
Notes dwell ms: {signals['notes_dwell_ms']}
Average quiz response ms: {signals['avg_quiz_time_ms']}
Answer changes: {signals['answer_changes']}
Assessment score: {signals['assessment_score']}
Focus percentage: {signals['focus_pct']}
Watch percentage: {signals['watch_percentage']}
Explanation evaluation: {json.dumps(signals.get('explanation_evaluation') or {}, ensure_ascii=True)}

Return only valid JSON using this exact schema:
{{
  "comprehension_speed": 0,
  "retention_strength": 0,
  "reasoning_depth_score": 0,
  "attention_consistency": 0,
  "confidence_stability": 0,
  "retention_risk": "low|medium|high",
  "reasoning_depth": "surface|conceptual|transferable",
  "lag_type": "working_memory|abstract_reasoning|retention|attention|transfer|none",
  "lag_severity": "none|low|medium|high",
  "recommended_action": "one or two sentences",
  "ai_explanation": "two short sentences"
}}
"""

        try:
            response = model.generate_content(
                prompt,
                generation_config={'response_mime_type': 'application/json'},
                request_options={'timeout': 45},
            )
            return parse_json_response(response.text)
        except Exception:
            return None

    def normalize_score_payload(self, payload, signals):
        base = {
            'comprehension_speed': signals['comprehension_speed'],
            'retention_strength': signals['retention_strength'],
            'reasoning_depth_score': signals['reasoning_depth_score'],
            'attention_consistency': signals['attention_consistency'],
            'confidence_stability': signals['confidence_stability'],
            'retention_risk': signals['retention_risk'],
            'reasoning_depth': signals['reasoning_depth'],
            'lag_type': signals['lag_type'],
            'lag_severity': signals['lag_severity'],
            'recommended_action': LAG_ACTIONS[signals['lag_type']],
            'ai_explanation': self.build_fallback_explanation(signals),
        }

        if not payload:
            return base

        retention_risk = payload.get('retention_risk', base['retention_risk'])
        if retention_risk not in RETENTION_STRENGTH_MAP:
            retention_risk = base['retention_risk']

        reasoning_depth = payload.get('reasoning_depth', base['reasoning_depth'])
        if reasoning_depth not in REASONING_DEPTH_SCORE_MAP:
            reasoning_depth = base['reasoning_depth']

        lag_type = payload.get('lag_type', base['lag_type'])
        if lag_type not in LAG_ACTIONS:
            lag_type = base['lag_type']

        lag_severity = payload.get('lag_severity', base['lag_severity'])
        if lag_severity not in {'none', 'low', 'medium', 'high'}:
            lag_severity = base['lag_severity']

        return {
            'comprehension_speed': clamp_score(payload.get('comprehension_speed'), base['comprehension_speed']),
            'retention_strength': clamp_score(payload.get('retention_strength'), base['retention_strength']),
            'reasoning_depth_score': clamp_score(payload.get('reasoning_depth_score'), base['reasoning_depth_score']),
            'attention_consistency': clamp_score(payload.get('attention_consistency'), base['attention_consistency']),
            'confidence_stability': clamp_score(payload.get('confidence_stability'), base['confidence_stability']),
            'retention_risk': retention_risk,
            'reasoning_depth': reasoning_depth,
            'lag_type': lag_type,
            'lag_severity': lag_severity,
            'recommended_action': payload.get('recommended_action') or LAG_ACTIONS[lag_type],
            'ai_explanation': payload.get('ai_explanation') or base['ai_explanation'],
        }

    def build_fallback_explanation(self, signals):
        focus_part = (
            f"Focus stayed near {round(signals['focus_pct'])}%."
            if signals['focus_pct'] is not None
            else "No concept-linked focus session was available."
        )
        score_part = (
            f"Quiz performance landed at {signals['assessment_score']}% with {signals['answer_changes']} answer changes."
        )
        return f"{score_part} {focus_part}"

    def update_profile(self, user):
        scores = ConceptCognitiveScore.objects.filter(user=user)
        if not scores.exists():
            return None

        lag_counter = Counter(
            lag for lag in scores.values_list('lag_type', flat=True) if lag != 'none'
        )
        best_focus_window = self.detect_best_focus_window(user)

        profile, _ = CognitiveProfile.objects.get_or_create(user=user)
        profile.comprehension_speed = round(scores.aggregate(avg=Avg('comprehension_speed'))['avg'] or 0, 2)
        profile.retention_strength = round(scores.aggregate(avg=Avg('retention_strength'))['avg'] or 0, 2)
        profile.reasoning_depth_score = round(scores.aggregate(avg=Avg('reasoning_depth_score'))['avg'] or 0, 2)
        profile.attention_consistency = round(scores.aggregate(avg=Avg('attention_consistency'))['avg'] or 0, 2)
        profile.confidence_stability = round(scores.aggregate(avg=Avg('confidence_stability'))['avg'] or 0, 2)
        profile.dominant_lag_type = lag_counter.most_common(1)[0][0] if lag_counter else 'none'
        profile.best_focus_window = best_focus_window
        profile.total_concepts_scored = scores.count()
        profile.save()
        return profile

    def detect_best_focus_window(self, user):
        sessions = StudySession.objects.filter(user=user).exclude(focus_percentage__isnull=True)
        if not sessions.exists():
            return ''

        buckets = defaultdict(list)
        for session in sessions:
            hour = session.started_at.hour
            buckets[hour].append(session.focus_percentage)

        if not buckets:
            return ''

        best_hour = max(
            buckets.items(),
            key=lambda item: sum(item[1]) / len(item[1]),
        )[0]
        end_hour = (best_hour + 2) % 24
        return f"{best_hour:02d}:00-{end_hour:02d}:00"


class RecallSchedulingService:
    def schedule_after_scoring(self, user, concept, cognitive_score):
        existing_open_session = RecallSession.objects.filter(
            user=user,
            concept=concept,
            completed=False,
        ).order_by('repetition_number').first()
        if existing_open_session:
            return existing_open_session

        if RecallSession.objects.filter(user=user, concept=concept).exists():
            return None

        interval_days = self.get_initial_interval(cognitive_score)
        easiness_factor = self.get_initial_easiness(cognitive_score)
        session = RecallSession.objects.create(
            user=user,
            concept=concept,
            scheduled_date=timezone.localdate() + timedelta(days=interval_days),
            repetition_number=1,
            interval_days=interval_days,
            easiness_factor=easiness_factor,
        )
        self.ensure_recall_task(session, target_date=timezone.localdate())
        return session

    def get_initial_interval(self, cognitive_score):
        if cognitive_score.lag_severity == 'high' or cognitive_score.retention_risk == 'high':
            return 1
        if cognitive_score.lag_type in {'retention', 'working_memory'} or cognitive_score.lag_severity == 'medium':
            return 2
        return 3

    def get_initial_easiness(self, cognitive_score):
        if cognitive_score.lag_severity == 'high':
            return 1.9
        if cognitive_score.lag_severity == 'medium':
            return 2.2
        if cognitive_score.lag_type == 'retention':
            return 2.1
        return 2.5

    def sync_due_recall_tasks(self, user, date=None):
        target_date = date or timezone.localdate()
        due_sessions = RecallSession.objects.filter(
            user=user,
            completed=False,
            scheduled_date__lte=target_date,
        ).select_related('concept')

        tasks = []
        for session in due_sessions:
            task = self.ensure_recall_task(session, target_date=target_date)
            if task:
                tasks.append(task)
        return tasks

    def ensure_recall_task(self, session, target_date=None):
        if session.completed:
            return None

        task_date = target_date or session.scheduled_date
        if session.scheduled_date > task_date:
            return None

        task_title = f"Recall: {session.concept.title}"
        existing_task = DailyTask.objects.filter(
            user=session.user,
            concept=session.concept,
            task_type='recall',
            completed=False,
        ).order_by('scheduled_date', 'id').first()

        if existing_task:
            update_fields = []
            if existing_task.scheduled_date != task_date:
                existing_task.scheduled_date = task_date
                update_fields.append('scheduled_date')
            if existing_task.title != task_title:
                existing_task.title = task_title
                update_fields.append('title')
            if update_fields:
                existing_task.save(update_fields=update_fields)
            return existing_task

        return DailyTask.objects.create(
            user=session.user,
            concept=session.concept,
            task_type='recall',
            scheduled_date=task_date,
            title=task_title,
            completed=False,
        )

    def complete_session(self, session, score):
        if session.completed:
            return session, None

        score_value = clamp_score(score)
        quality = recall_quality_from_score(score_value)
        easiness_factor = max(
            1.3,
            round(
                session.easiness_factor
                + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02)),
                2,
            ),
        )

        if quality < 3:
            next_interval = 1
        elif session.repetition_number == 1:
            next_interval = 6
        else:
            next_interval = max(1, round(session.interval_days * easiness_factor))

        concept_score = ConceptCognitiveScore.objects.filter(
            user=session.user,
            concept=session.concept,
        ).first()
        previous_retention_strength = concept_score.retention_strength if concept_score else 0

        session.score = score_value
        session.retention_delta = round(score_value - previous_retention_strength, 2)
        session.completed = True
        session.completed_at = timezone.now()
        session.easiness_factor = easiness_factor
        session.save(update_fields=[
            'score',
            'retention_delta',
            'completed',
            'completed_at',
            'easiness_factor',
        ])

        next_session, _ = RecallSession.objects.get_or_create(
            user=session.user,
            concept=session.concept,
            repetition_number=session.repetition_number + 1,
            defaults={
                'scheduled_date': timezone.localdate() + timedelta(days=next_interval),
                'interval_days': next_interval,
                'easiness_factor': easiness_factor,
            },
        )
        if not next_session.completed:
            next_session.interval_days = next_interval
            next_session.easiness_factor = easiness_factor
            next_session.scheduled_date = timezone.localdate() + timedelta(days=next_interval)
            next_session.save(update_fields=['interval_days', 'easiness_factor', 'scheduled_date'])

        DailyTask.objects.filter(
            user=session.user,
            concept=session.concept,
            task_type='recall',
            completed=False,
            scheduled_date__lte=timezone.localdate(),
        ).update(completed=True)

        if concept_score:
            updated_retention_strength = clamp_score(
                (concept_score.retention_strength * 0.6) + (score_value * 0.4),
                default=score_value,
            )
            concept_score.retention_strength = updated_retention_strength
            if updated_retention_strength >= 80:
                concept_score.retention_risk = 'low'
            elif updated_retention_strength >= 60:
                concept_score.retention_risk = 'medium'
            else:
                concept_score.retention_risk = 'high'

            if score_value < 60:
                concept_score.lag_type = 'retention'
                concept_score.lag_severity = 'high' if score_value < 40 else 'medium'
                concept_score.recommended_action = LAG_ACTIONS['retention']
            elif concept_score.lag_type == 'retention':
                concept_score.lag_type = 'none'
                concept_score.lag_severity = 'none'
                concept_score.recommended_action = LAG_ACTIONS['none']

            raw_signals = dict(concept_score.raw_signals or {})
            raw_signals['last_recall_score'] = score_value
            raw_signals['last_recall_completed_at'] = session.completed_at.isoformat()
            raw_signals['last_recall_delta'] = session.retention_delta
            concept_score.raw_signals = raw_signals
            concept_score.save(update_fields=[
                'retention_strength',
                'retention_risk',
                'lag_type',
                'lag_severity',
                'recommended_action',
                'raw_signals',
                'assessed_at',
            ])
            CognitiveScoringService().update_profile(session.user)

        self.ensure_recall_task(next_session, target_date=timezone.localdate())
        return session, next_session


class WeeklyBriefService:
    def generate(self, user):
        scores = list(
            ConceptCognitiveScore.objects.filter(user=user)
            .select_related('concept', 'concept__chapter', 'concept__chapter__course')
            .order_by('-assessed_at')
        )
        if scores:
            profile = CognitiveScoringService().update_profile(user)
        else:
            profile, _ = CognitiveProfile.objects.get_or_create(user=user)

        lag_scores = [score for score in scores if score.lag_type != 'none'][:3]
        pending_recall_count = RecallSession.objects.filter(user=user, completed=False).count()

        payload = self.request_ai_brief(profile, lag_scores, pending_recall_count)
        return self.normalize_brief_payload(payload, profile, lag_scores, pending_recall_count)

    def request_ai_brief(self, profile, lag_scores, pending_recall_count):
        model = get_generative_model()
        if model is None:
            return None

        lag_payload = [
            {
                'concept': score.concept.title,
                'lag_type': score.lag_type,
                'lag_severity': score.lag_severity,
                'retention_risk': score.retention_risk,
                'recommended_action': score.recommended_action,
            }
            for score in lag_scores
        ]

        prompt = f"""
You are writing a concise, supportive weekly learning brief for a learner.
Use scientifically safe wording. Never use terms like "brain score" or medical claims.

Profile:
- Comprehension speed: {profile.comprehension_speed}
- Retention strength: {profile.retention_strength}
- Reasoning depth score: {profile.reasoning_depth_score}
- Attention consistency: {profile.attention_consistency}
- Confidence stability: {profile.confidence_stability}
- Dominant lag type: {profile.dominant_lag_type}
- Best focus window: {profile.best_focus_window}
- Concepts scored: {profile.total_concepts_scored}
- Pending recall count: {pending_recall_count}
- Active lag zones: {json.dumps(lag_payload, ensure_ascii=True)}

Return only valid JSON:
{{
  "headline": "short headline",
  "summary": "two short sentences",
  "focusAreas": ["item"],
  "recommendedActions": ["item"]
}}
"""

        try:
            response = model.generate_content(
                prompt,
                generation_config={'response_mime_type': 'application/json'},
                request_options={'timeout': 45},
            )
            return parse_json_response(response.text)
        except Exception:
            return None

    def normalize_brief_payload(self, payload, profile, lag_scores, pending_recall_count):
        focus_areas = []
        for score in lag_scores:
            focus_areas.append(
                sanitize_copy(
                    f"{score.concept.title}: {score.lag_type.replace('_', ' ')} lag is {score.lag_severity}."
                )
            )

        if not focus_areas:
            if profile.best_focus_window:
                focus_areas.append(f"Your best focus window currently clusters around {profile.best_focus_window}.")
            else:
                focus_areas.append("Your learning profile is steady with no major lag zones right now.")

        recommended_actions = []
        for score in lag_scores:
            action = sanitize_copy(score.recommended_action)
            if action and action not in recommended_actions:
                recommended_actions.append(action)

        if pending_recall_count:
            recommended_actions.append(
                f"Clear {pending_recall_count} recall session{'s' if pending_recall_count != 1 else ''} to protect retention."
            )

        if not recommended_actions:
            recommended_actions.append("Keep your current study rhythm and do one quick recall check after each lesson.")

        defaults = {
            'headline': sanitize_copy(
                "Retention risk needs a quick pass this week."
                if lag_scores
                else "Your learning profile is building steady momentum."
            ),
            'summary': sanitize_copy(
                (
                    f"Your learning profile is strongest around {profile.best_focus_window}. "
                    if profile.best_focus_window
                    else "Your learning profile is still calibrating its best focus window. "
                )
                + (
                    f"There are {len(lag_scores)} active lag zone{'s' if len(lag_scores) != 1 else ''} and {pending_recall_count} recall session{'s' if pending_recall_count != 1 else ''} pending."
                    if lag_scores or pending_recall_count
                    else "There are no active lag zones or pending recall sessions right now."
                )
            ),
            'focusAreas': focus_areas[:3],
            'recommendedActions': recommended_actions[:3],
        }

        if not payload:
            return defaults

        headline = sanitize_copy(payload.get('headline')) or defaults['headline']
        summary = sanitize_copy(payload.get('summary')) or defaults['summary']

        payload_focus_areas = payload.get('focusAreas')
        if not isinstance(payload_focus_areas, list) or not payload_focus_areas:
            payload_focus_areas = defaults['focusAreas']
        else:
            payload_focus_areas = [sanitize_copy(item) for item in payload_focus_areas if sanitize_copy(item)]
            if not payload_focus_areas:
                payload_focus_areas = defaults['focusAreas']

        payload_actions = payload.get('recommendedActions')
        if not isinstance(payload_actions, list) or not payload_actions:
            payload_actions = defaults['recommendedActions']
        else:
            payload_actions = [sanitize_copy(item) for item in payload_actions if sanitize_copy(item)]
            if not payload_actions:
                payload_actions = defaults['recommendedActions']

        return {
            'headline': headline,
            'summary': summary,
            'focusAreas': payload_focus_areas[:3],
            'recommendedActions': payload_actions[:3],
        }


class ExplanationEvaluationService:
    def evaluate(self, user, concept, explanation):
        payload = self.request_ai_evaluation(concept, explanation)
        normalized = self.normalize_evaluation_payload(payload, concept, explanation)

        CognitiveBehaviorLog.objects.create(
            user=user,
            concept=concept,
            event_type='EXPLANATION_EVALUATION',
            metadata={
                **normalized,
                'explanation_text': explanation,
            },
            timestamp=timezone.now(),
        )

        has_existing_score = ConceptCognitiveScore.objects.filter(user=user, concept=concept).exists()
        has_quiz_result = AssessmentResult.objects.filter(
            user=user,
            assessment__concept=concept,
        ).exists()

        if has_existing_score or has_quiz_result:
            try:
                CognitiveScoringService().score_concept(user, concept, use_ai=False)
            except Exception as exc:
                print(f"Failed to refresh cognitive score for concept {concept.id}: {exc}")

        return normalized

    def request_ai_evaluation(self, concept, explanation):
        model = get_generative_model()
        if model is None:
            return None

        prompt = f"""
Evaluate this learner explanation for the concept below.

Concept title: {concept.title}
Concept notes: {concept.notes[:1800]}
Learner explanation: {explanation}

Return only valid JSON:
{{
  "depth_score": 0,
  "accuracy_score": 0,
  "transfer_score": 0,
  "feedback": "two encouraging sentences",
  "missing_gaps": ["gap"],
  "reasoning_level": "surface|conceptual|transferable"
}}
"""

        try:
            response = model.generate_content(
                prompt,
                generation_config={'response_mime_type': 'application/json'},
                request_options={'timeout': 45},
            )
            return parse_json_response(response.text)
        except Exception:
            return None

    def normalize_evaluation_payload(self, payload, concept, explanation):
        explanation_text = explanation or ''
        explanation_words = len(explanation_text.split())
        concept_words = set((concept.title + ' ' + concept.description).lower().split())
        explanation_tokens = set(explanation_text.lower().split())
        overlap = len(concept_words.intersection(explanation_tokens))

        if explanation_words >= 70:
            default_level = 'transferable'
        elif explanation_words >= 30:
            default_level = 'conceptual'
        else:
            default_level = 'surface'

        defaults = {
            'depth_score': min(10, max(2, explanation_words // 8)),
            'accuracy_score': min(10, max(2, overlap + 3)),
            'transfer_score': 7 if any(word in explanation_text.lower() for word in ['like', 'similar', 'example']) else 4,
            'feedback': 'Your explanation shows effort. Tighten the core mechanism and add one concrete example.',
            'missing_gaps': ['Clarify the main mechanism in one sentence.'],
            'reasoning_level': default_level,
        }

        if not payload:
            return defaults

        reasoning_level = payload.get('reasoning_level', defaults['reasoning_level'])
        if reasoning_level not in REASONING_DEPTH_SCORE_MAP:
            reasoning_level = defaults['reasoning_level']

        missing_gaps = payload.get('missing_gaps', defaults['missing_gaps'])
        if not isinstance(missing_gaps, list) or not missing_gaps:
            missing_gaps = defaults['missing_gaps']

        return {
            'depth_score': clamp_scale(payload.get('depth_score'), minimum=1, maximum=10, default=defaults['depth_score']),
            'accuracy_score': clamp_scale(payload.get('accuracy_score'), minimum=1, maximum=10, default=defaults['accuracy_score']),
            'transfer_score': clamp_scale(payload.get('transfer_score'), minimum=1, maximum=10, default=defaults['transfer_score']),
            'feedback': payload.get('feedback') or defaults['feedback'],
            'missing_gaps': missing_gaps,
            'reasoning_level': reasoning_level,
        }


def score_concept_for_ids(user_id, concept_id):
    close_old_connections()
    try:
        user = User.objects.get(id=user_id)
        concept = Concept.objects.select_related('chapter', 'chapter__course').get(id=concept_id)
        return CognitiveScoringService().score_concept(user, concept)
    except (User.DoesNotExist, Concept.DoesNotExist):
        return None
    finally:
        close_old_connections()
