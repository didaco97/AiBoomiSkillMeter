from __future__ import annotations

import uuid
from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import (
    AIInterviewSession,
    AIPerformanceReport,
    Assessment,
    AssessmentResult,
    Booking,
    Chapter,
    CognitiveBehaviorLog,
    CognitiveProfile,
    Concept,
    ConceptProgress,
    ConceptCognitiveScore,
    Course,
    DailyTask,
    MentorProfile,
    RecallSession,
    Roadmap,
    StudySession,
    UserProgress,
)
from .cognitive_services import CognitiveScoringService, RecallSchedulingService
from .query_helpers import build_leaderboard_entries, get_user_rank
from .services import YouTubeService


class FakeTavusClient:
    def __init__(self, *, transcript_payload=None, callback_secret="") -> None:
        self.config = SimpleNamespace(
            callback_url="https://example.com/tavus-callback",
            callback_secret=callback_secret,
            persona_id="",
            test_mode=False,
            require_auth=False,
            replica_id="replica_123",
        )
        self.transcript_payload = transcript_payload or {
            "status": "ended",
            "updated_at": "2026-03-28T05:55:00Z",
            "transcript": [
                {"role": "assistant", "content": "Welcome to the interview. Tell me about your backend experience."},
                {"role": "user", "content": "I build Django APIs and usually start with schema design, caching, and profiling."},
                {"role": "assistant", "content": "How would you make that API scale under heavier traffic?"},
                {"role": "user", "content": "I would first profile the bottleneck, then add caching, pagination, and database indexing because that removes obvious pressure points."},
            ],
        }
        self.ended_conversations = []
        self.get_conversation_calls = []

    def create_persona(self, **kwargs):
        return {"persona_id": "persona_123"}

    def create_conversation(self, **kwargs):
        return {
            "conversation_id": "conversation_123",
            "conversation_url": "https://tavus.daily.co/conversation_123",
            "status": "active",
            "meeting_token": "",
        }

    def end_conversation(self, conversation_id):
        self.ended_conversations.append(conversation_id)
        return {}

    def get_conversation(self, conversation_id, *, verbose=False):
        self.get_conversation_calls.append(
            {"conversation_id": conversation_id, "verbose": verbose}
        )
        return self.transcript_payload


class InterviewFlowTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="learner",
            password="secret123",
            email="learner@example.com",
        )
        self.other_user = User.objects.create_user(
            username="other",
            password="secret123",
            email="other@example.com",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    @patch("api.interview_routes.get_tavus_client")
    def test_start_interview_creates_authenticated_session(self, mock_get_tavus_client):
        mock_get_tavus_client.return_value = FakeTavusClient()

        response = self.client.post(
            reverse("interview_start"),
            {"skill_topic": "Python Backend", "level": "intermediate"},
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], "ready")

        session = AIInterviewSession.objects.get(session_id=response.data["session_id"])
        self.assertEqual(session.user, self.user)
        self.assertEqual(session.skill_topic, "Python Backend")
        self.assertEqual(session.tavus_persona_id, "persona_123")
        self.assertEqual(session.tavus_conversation_id, "conversation_123")

    @patch("api.interview_routes.get_tavus_client")
    def test_end_interview_persists_transcript_and_report(self, mock_get_tavus_client):
        fake_client = FakeTavusClient()
        mock_get_tavus_client.return_value = fake_client

        session = AIInterviewSession.objects.create(
            session_id=uuid.uuid4(),
            user=self.user,
            skill_topic="Python Backend",
            level="intermediate",
            system_prompt="System prompt",
            tavus_persona_id="persona_123",
            tavus_conversation_id="conversation_123",
            conversation_url="https://tavus.daily.co/conversation_123",
            status="in_progress",
            provider_metadata={"callback_url": "https://example.com/tavus-callback"},
        )

        response = self.client.post(reverse("interview_end", args=[session.session_id]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        session.refresh_from_db()
        self.assertEqual(session.status, "completed")
        self.assertTrue(session.duration_seconds >= 0)
        self.assertEqual(session.transcript_entries.count(), 4)
        self.assertTrue(AIPerformanceReport.objects.filter(session=session).exists())
        self.assertEqual(fake_client.ended_conversations, ["conversation_123"])
        self.assertEqual(
            fake_client.get_conversation_calls,
            [{"conversation_id": "conversation_123", "verbose": True}],
        )

    @patch("api.interview_routes.get_tavus_client")
    def test_fast_exit_ends_tavus_without_waiting_for_report(self, mock_get_tavus_client):
        fake_client = FakeTavusClient()
        mock_get_tavus_client.return_value = fake_client

        session = AIInterviewSession.objects.create(
            session_id=uuid.uuid4(),
            user=self.user,
            skill_topic="Python Backend",
            level="intermediate",
            system_prompt="System prompt",
            tavus_persona_id="persona_123",
            tavus_conversation_id="conversation_123",
            conversation_url="https://tavus.daily.co/conversation_123",
            status="in_progress",
            provider_metadata={"callback_url": "https://example.com/tavus-callback"},
        )

        response = self.client.post(
            reverse("interview_end", args=[session.session_id]),
            {"await_report": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_202_ACCEPTED)
        session.refresh_from_db()
        self.assertEqual(session.status, "processing")
        self.assertTrue(session.duration_seconds >= 0)
        self.assertEqual(session.transcript_entries.count(), 0)
        self.assertFalse(AIPerformanceReport.objects.filter(session=session).exists())
        self.assertEqual(fake_client.ended_conversations, ["conversation_123"])
        self.assertEqual(fake_client.get_conversation_calls, [])

    @patch("api.interview_routes.get_tavus_client")
    def test_fast_exit_without_callback_falls_back_to_sync_report_generation(self, mock_get_tavus_client):
        fake_client = FakeTavusClient()
        mock_get_tavus_client.return_value = fake_client

        session = AIInterviewSession.objects.create(
            session_id=uuid.uuid4(),
            user=self.user,
            skill_topic="Python Backend",
            level="intermediate",
            system_prompt="System prompt",
            tavus_persona_id="persona_123",
            tavus_conversation_id="conversation_123",
            conversation_url="https://tavus.daily.co/conversation_123",
            status="in_progress",
            provider_metadata={},
        )

        response = self.client.post(
            reverse("interview_end", args=[session.session_id]),
            {"await_report": False},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        session.refresh_from_db()
        self.assertEqual(session.status, "completed")
        self.assertEqual(session.transcript_entries.count(), 4)
        self.assertTrue(AIPerformanceReport.objects.filter(session=session).exists())
        self.assertEqual(fake_client.ended_conversations, ["conversation_123"])
        self.assertEqual(
            fake_client.get_conversation_calls,
            [{"conversation_id": "conversation_123", "verbose": True}],
        )

    @patch("api.interview_routes.get_tavus_client")
    def test_status_endpoint_is_scoped_to_owner(self, mock_get_tavus_client):
        mock_get_tavus_client.return_value = FakeTavusClient()
        session = AIInterviewSession.objects.create(
            session_id=uuid.uuid4(),
            user=self.user,
            skill_topic="React",
            level="intermediate",
            system_prompt="System prompt",
            tavus_persona_id="persona_123",
            tavus_conversation_id="conversation_123",
            conversation_url="https://tavus.daily.co/conversation_123",
            status="ready",
        )

        self.client.force_authenticate(user=self.other_user)
        response = self.client.get(reverse("interview_status", args=[session.session_id]))

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    @patch("api.interview_routes.get_tavus_client")
    def test_tavus_callback_syncs_transcript_when_secret_matches(self, mock_get_tavus_client):
        mock_get_tavus_client.return_value = FakeTavusClient(callback_secret="secret-token")
        session = AIInterviewSession.objects.create(
            session_id=uuid.uuid4(),
            user=self.user,
            skill_topic="System Design",
            level="advanced",
            system_prompt="System prompt",
            tavus_persona_id="persona_123",
            tavus_conversation_id="conversation_123",
            conversation_url="https://tavus.daily.co/conversation_123",
            status="processing",
        )

        payload = {
            "conversation_id": "conversation_123",
            "event_type": "application.transcription_ready",
            "timestamp": "2026-03-28T05:55:00Z",
            "properties": {
                "transcript": [
                    {"role": "assistant", "content": "Can you design a scalable queue system?"},
                    {"role": "user", "content": "I would start with clear throughput targets, then choose durable storage and a retry strategy."},
                ]
            },
        }

        callback_client = APIClient()
        response = callback_client.post(
            f"{reverse('interview_tavus_callback')}?token=secret-token",
            payload,
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        session.refresh_from_db()
        self.assertEqual(session.transcript_entries.count(), 2)
        self.assertTrue(AIPerformanceReport.objects.filter(session=session).exists())


class MentorMeetingLinkTests(APITestCase):
    def setUp(self):
        self.mentor_user = User.objects.create_user(
            username="mentor",
            password="secret123",
            email="mentor@example.com",
        )
        self.learner_user = User.objects.create_user(
            username="learner2",
            password="secret123",
            email="learner2@example.com",
        )
        self.mentor_profile = MentorProfile.objects.create(
            user=self.mentor_user,
            title="Mentor",
            company="SkillMeter",
            hourly_rate=10,
        )
        self.booking = Booking.objects.create(
            learner=self.learner_user,
            mentor=self.mentor_profile,
            topic="Mock Interview",
            amount_paid=25,
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.mentor_user)

    def test_accept_booking_generates_room_link_that_matches_meeting_room_page(self):
        response = self.client.post(
            reverse("booking_update_status", args=[self.booking.id]),
            {"action": "accept"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.meeting_link, f"https://meet.jit.si/SkillMeter-{self.booking.id}")


class MentorBookingSchedulingTests(APITestCase):
    def setUp(self):
        self.mentor_user = User.objects.create_user(
            username="mentor_schedule",
            password="secret123",
            email="mentor.schedule@example.com",
        )
        self.learner_user = User.objects.create_user(
            username="learner_schedule",
            password="secret123",
            email="learner.schedule@example.com",
        )
        self.mentor_profile = MentorProfile.objects.create(
            user=self.mentor_user,
            title="Senior Mentor",
            company="SkillMeter",
            hourly_rate=10,
            availability={},
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.learner_user)

    def test_booking_request_creates_scheduled_slot_and_returns_times(self):
        requested_start = (timezone.now() + timedelta(days=2)).replace(
            hour=10,
            minute=0,
            second=0,
            microsecond=0,
        )

        response = self.client.post(
            reverse("booking_request"),
            {
                "mentor": self.mentor_profile.id,
                "topic": "Mock Interview",
                "amountPaid": "350.00",
                "requestedStartTime": requested_start.isoformat(),
                "durationMinutes": 30,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        booking = Booking.objects.get()
        self.assertEqual(booking.topic, "Mock Interview")
        self.assertIsNotNone(booking.slot)
        self.assertTrue(booking.slot.is_booked)
        self.assertEqual(booking.slot.start_time, requested_start)
        self.assertEqual(booking.slot.end_time, requested_start + timedelta(minutes=30))
        self.assertIsNotNone(response.data["scheduledStart"])
        self.assertIsNotNone(response.data["scheduledEnd"])

    def test_declining_booking_releases_reserved_slot(self):
        requested_start = (timezone.now() + timedelta(days=3)).replace(
            hour=14,
            minute=0,
            second=0,
            microsecond=0,
        )
        booking = Booking.objects.create(
            learner=self.learner_user,
            mentor=self.mentor_profile,
            topic="Resume Review",
            amount_paid=250,
            slot=self.mentor_profile.slots.create(
                start_time=requested_start,
                end_time=requested_start + timedelta(minutes=30),
                is_booked=True,
            ),
        )

        mentor_client = APIClient()
        mentor_client.force_authenticate(user=self.mentor_user)
        response = mentor_client.post(
            reverse("booking_update_status", args=[booking.id]),
            {"action": "decline"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        booking.refresh_from_db()
        booking.slot.refresh_from_db()
        self.assertEqual(booking.status, "CANCELLED")
        self.assertFalse(booking.slot.is_booked)


class RoadmapPersistenceTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="roadmap_user",
            password="secret123",
            email="roadmap@example.com",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.course = Course.objects.create(
            title="Django Foundations",
            description="Backend course",
            difficulty="beginner",
            estimated_hours=12,
            tags=["django"],
        )
        self.chapter_one = Chapter.objects.create(course=self.course, title="Chapter 1", order=0)
        self.chapter_two = Chapter.objects.create(course=self.course, title="Chapter 2", order=1)
        self.concept_intro = Concept.objects.create(chapter=self.chapter_one, title="Intro", order=0)
        self.concept_views = Concept.objects.create(chapter=self.chapter_one, title="Views", order=1)
        self.concept_api = Concept.objects.create(chapter=self.chapter_two, title="APIs", order=0)
        self.roadmap = Roadmap.objects.create(user=self.user, course=self.course)

    def test_patch_persists_current_chapter_and_concept(self):
        response = self.client.patch(
            reverse("roadmap_detail", args=[self.roadmap.id]),
            {"currentChapter": 1, "currentConcept": 0},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.roadmap.refresh_from_db()
        self.assertEqual(self.roadmap.current_chapter, 1)
        self.assertEqual(self.roadmap.current_concept, 0)

    def test_patch_rejects_invalid_concept_index(self):
        response = self.client.patch(
            reverse("roadmap_detail", args=[self.roadmap.id]),
            {"currentChapter": 0, "currentConcept": 4},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("currentConcept", response.data)

    def test_list_returns_most_recently_accessed_roadmap_first(self):
        second_course = Course.objects.create(
            title="React Foundations",
            description="Frontend course",
            difficulty="beginner",
            estimated_hours=8,
            tags=["react"],
        )
        Chapter.objects.create(course=second_course, title="Components", order=0)
        newer_roadmap = Roadmap.objects.create(user=self.user, course=second_course)

        old_timestamp = timezone.now() - timedelta(days=3)
        new_timestamp = timezone.now() - timedelta(hours=2)
        Roadmap.objects.filter(pk=self.roadmap.pk).update(last_accessed_at=old_timestamp)
        Roadmap.objects.filter(pk=newer_roadmap.pk).update(last_accessed_at=new_timestamp)

        response = self.client.get(reverse("roadmap_list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]["id"], newer_roadmap.id)

    def test_mark_concept_complete_updates_streak_without_timedelta_errors(self):
        UserProgress.objects.create(
            user=self.user,
            current_streak=1,
            longest_streak=1,
            last_activity_date=timezone.now().date() - timedelta(days=1),
        )

        response = self.client.post(reverse("concept_complete", args=[self.concept_intro.id]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        user_progress = UserProgress.objects.get(user=self.user)
        self.assertEqual(user_progress.current_streak, 2)
        self.assertEqual(user_progress.longest_streak, 2)


class YouTubeServiceTests(APITestCase):
    def test_fallback_url_skips_remote_placeholder_thumbnail(self):
        fallback = YouTubeService._create_fallback_url("violin shifting practice")

        self.assertEqual(
            fallback["video_url"],
            "https://www.youtube.com/results?search_query=violin%20shifting%20practice",
        )
        self.assertEqual(fallback["thumbnail"], "")


class LeaderboardConsistencyTests(APITestCase):
    def setUp(self):
        self.alex = User.objects.create_user(
            username="alex",
            password="secret123",
            first_name="Alex",
        )
        self.ben = User.objects.create_user(
            username="ben",
            password="secret123",
            first_name="Ben",
        )
        self.cara = User.objects.create_user(
            username="cara",
            password="secret123",
            first_name="Cara",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.cara)

        self.course = Course.objects.create(
            title="Ranking Course",
            description="Ranking course",
            difficulty="beginner",
            estimated_hours=6,
            tags=["ranking"],
        )
        self.chapter = Chapter.objects.create(course=self.course, title="Basics", order=0)
        self.concept_one = Concept.objects.create(chapter=self.chapter, title="One", order=0)
        self.concept_two = Concept.objects.create(chapter=self.chapter, title="Two", order=1)

        for user in [self.alex, self.ben, self.cara]:
            Roadmap.objects.create(user=user, course=self.course)

        ConceptProgress.objects.create(user=self.alex, concept=self.concept_one, completed=True)
        ConceptProgress.objects.create(user=self.ben, concept=self.concept_two, completed=True)

    def test_build_leaderboard_entries_sorts_ties_by_username(self):
        entries = build_leaderboard_entries(limit=5)

        self.assertEqual([entry["username"] for entry in entries[:2]], ["alex", "ben"])
        self.assertEqual(entries[0]["badge"], "#1")
        self.assertEqual(entries[1]["badge"], "#2")

    def test_get_user_rank_includes_current_user_without_completed_concepts(self):
        self.assertEqual(get_user_rank(self.cara), 3)

    def test_leaderboard_endpoint_matches_helper_sort_order(self):
        response = self.client.get(reverse("leaderboard"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            [entry["username"] for entry in response.data],
            [entry["username"] for entry in build_leaderboard_entries(limit=5)],
        )


class CognitiveSignalFlowTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="cognitive_user",
            password="secret123",
            email="cognitive@example.com",
        )
        self.other_user = User.objects.create_user(
            username="not_enrolled",
            password="secret123",
            email="other@example.com",
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

        self.course = Course.objects.create(
            title="Cognitive Course",
            description="Backend course",
            difficulty="beginner",
            estimated_hours=6,
            tags=["cognitive"],
        )
        self.chapter = Chapter.objects.create(course=self.course, title="Signals", order=0)
        self.concept = Concept.objects.create(chapter=self.chapter, title="Signal Basics", order=0, duration=20)
        self.assessment = Assessment.objects.create(
            concept=self.concept,
            questions=[
                {
                    "question": "What is a signal?",
                    "options": ["Noise", "A measurable event"],
                    "correctAnswer": "A measurable event",
                    "explanation": "Signals are measurable indicators.",
                }
            ],
            time_limit=10,
        )
        Roadmap.objects.create(user=self.user, course=self.course)

    def test_signal_batch_logging_persists_events_for_enrolled_concept(self):
        response = self.client.post(
            reverse("cognitive_signal_log"),
            {
                "conceptId": self.concept.id,
                "events": [
                    {
                        "eventType": "VIDEO_PAUSE",
                        "metadata": {"timestamp_seconds": 35, "duration_ms": 1200},
                        "timestamp": timezone.now().isoformat(),
                    },
                    {
                        "eventType": "NOTES_SCROLL",
                        "metadata": {"velocity_px_per_sec": 180},
                        "timestamp": timezone.now().isoformat(),
                    },
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["created"], 2)
        self.assertEqual(
            CognitiveBehaviorLog.objects.filter(user=self.user, concept=self.concept).count(),
            2,
        )

    def test_signal_batch_logging_rejects_unenrolled_concept(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post(
            reverse("cognitive_signal_log"),
            {
                "conceptId": self.concept.id,
                "events": [
                    {
                        "eventType": "VIDEO_PAUSE",
                        "metadata": {"duration_ms": 1000},
                        "timestamp": timezone.now().isoformat(),
                    }
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(CognitiveBehaviorLog.objects.count(), 0)

    def test_signal_batch_logging_rejects_invalid_event_type(self):
        response = self.client.post(
            reverse("cognitive_signal_log"),
            {
                "conceptId": self.concept.id,
                "events": [
                    {
                        "eventType": "INVALID_EVENT",
                        "metadata": {"duration_ms": 1000},
                        "timestamp": timezone.now().isoformat(),
                    }
                ],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(CognitiveBehaviorLog.objects.count(), 0)

    def test_assessment_submission_updates_user_progress_stats(self):
        response = self.client.post(
            reverse("assessment_submit", args=[self.assessment.id]),
            {
                "score": 80,
                "answers": [{"question": 1, "answer": "A measurable event"}],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(
            AssessmentResult.objects.filter(user=self.user, assessment=self.assessment, score=80).exists()
        )
        self.assertTrue(
            ConceptCognitiveScore.objects.filter(user=self.user, concept=self.concept).exists()
        )
        progress = UserProgress.objects.get(user=self.user)
        self.assertEqual(progress.total_assessments_taken, 1)
        self.assertEqual(progress.average_score, 80)

    @patch("api.views.start_concept_scoring_job")
    @patch("api.views.CognitiveScoringService.score_concept")
    def test_assessment_submission_bootstraps_cognitive_score_and_queues_refresh(
        self,
        mock_score_concept,
        mock_start_job,
    ):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                reverse("assessment_submit", args=[self.assessment.id]),
                {
                    "score": 80,
                    "answers": [{"question": 1, "answer": "A measurable event"}],
                },
                format="json",
            )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        mock_score_concept.assert_called_once_with(self.user, self.concept, use_ai=False)
        mock_start_job.assert_called_once_with(self.user.id, self.concept.id)

    def test_assessment_submission_rejects_unenrolled_assessment(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post(
            reverse("assessment_submit", args=[self.assessment.id]),
            {
                "score": 80,
                "answers": [{"question": 1, "answer": "A measurable event"}],
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(AssessmentResult.objects.count(), 0)

    def test_generate_notes_requires_enrolled_concept(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post(reverse("concept_generate_notes", args=[self.concept.id]))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_generate_quiz_requires_enrolled_concept(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post(reverse("concept_generate_quiz", args=[self.concept.id]))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_study_session_requires_enrolled_concept_when_concept_id_is_supplied(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post(
            reverse("study_sessions"),
            {
                "conceptId": self.concept.id,
                "startedAt": timezone.now().isoformat(),
                "totalDuration": 120,
                "focusDuration": 100,
                "distractionCount": 1,
                "focusPercentage": 83.3,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(StudySession.objects.count(), 0)

    def test_study_session_accepts_enrolled_concept_link(self):
        response = self.client.post(
            reverse("study_sessions"),
            {
                "conceptId": self.concept.id,
                "startedAt": timezone.now().isoformat(),
                "totalDuration": 180,
                "focusDuration": 150,
                "distractionCount": 1,
                "focusPercentage": 83.3,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        session = StudySession.objects.get(user=self.user)
        self.assertEqual(session.concept, self.concept)

    def test_mark_concept_complete_rejects_unenrolled_concept(self):
        self.client.force_authenticate(user=self.other_user)
        response = self.client.post(reverse("concept_complete", args=[self.concept.id]))

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(
            ConceptCognitiveScore.objects.filter(user=self.other_user, concept=self.concept).exists()
        )

    @patch("api.views.start_concept_scoring_job")
    def test_mark_concept_complete_schedules_background_scoring(self, mock_start_job):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(reverse("concept_complete", args=[self.concept.id]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        mock_start_job.assert_called_once_with(self.user.id, self.concept.id)

    @patch(
        "api.cognitive_services.CognitiveScoringService.request_ai_score",
        return_value={
            "comprehension_speed": "fast",
            "retention_strength": 120,
            "reasoning_depth_score": -10,
            "attention_consistency": "unknown",
            "confidence_stability": None,
            "retention_risk": "critical",
            "reasoning_depth": "expert",
            "lag_type": "mystery",
            "lag_severity": "urgent",
            "recommended_action": "",
            "ai_explanation": "",
        },
    )
    def test_scoring_service_handles_malformed_ai_payload(self, _mock_request_ai_score):
        AssessmentResult.objects.create(user=self.user, assessment=self.assessment, score=72)
        StudySession.objects.create(
            user=self.user,
            concept=self.concept,
            started_at=timezone.now() - timedelta(minutes=20),
            total_duration=1200,
            focus_duration=960,
            distraction_count=2,
            focus_percentage=80,
        )
        CognitiveBehaviorLog.objects.create(
            user=self.user,
            concept=self.concept,
            event_type="VIDEO_REPLAY",
            metadata={"from_seconds": 40, "to_seconds": 15},
            timestamp=timezone.now(),
        )
        CognitiveBehaviorLog.objects.create(
            user=self.user,
            concept=self.concept,
            event_type="QUIZ_CHANGE",
            metadata={"question_id": "q1", "time_ms": 2100},
            timestamp=timezone.now(),
        )

        score = CognitiveScoringService().score_concept(self.user, self.concept)

        self.assertTrue(ConceptCognitiveScore.objects.filter(user=self.user, concept=self.concept).exists())
        self.assertGreaterEqual(score.comprehension_speed, 0)
        self.assertLessEqual(score.comprehension_speed, 100)
        self.assertEqual(score.retention_risk, "medium")
        self.assertIn(score.reasoning_depth, {"surface", "conceptual", "transferable"})
        self.assertIn(score.lag_type, {"working_memory", "abstract_reasoning", "retention", "attention", "transfer", "none"})
        self.assertIn(score.lag_severity, {"none", "low", "medium", "high"})
        self.assertTrue(score.ai_explanation)

    @patch(
        "api.cognitive_services.ExplanationEvaluationService.request_ai_evaluation",
        return_value={
            "depth_score": 8,
            "accuracy_score": 9,
            "transfer_score": 7,
            "feedback": "Clear explanation with a useful example.",
            "missing_gaps": ["Add one more detail about the underlying mechanism."],
            "reasoning_level": "conceptual",
        },
    )
    @patch("api.cognitive_services.CognitiveScoringService.request_ai_score", return_value=None)
    def test_explanation_evaluation_logs_event_and_refreshes_score(self, _mock_request_ai_score, _mock_request_ai):
        ConceptCognitiveScore.objects.create(
            user=self.user,
            concept=self.concept,
            comprehension_speed=60,
            retention_strength=58,
            reasoning_depth_score=42,
            attention_consistency=74,
            confidence_stability=63,
            retention_risk="medium",
            reasoning_depth="surface",
            lag_type="abstract_reasoning",
            lag_severity="medium",
            recommended_action="Review the idea again.",
            ai_explanation="Initial score",
        )

        response = self.client.post(
            reverse("concept_evaluate_explanation", args=[self.concept.id]),
            {
                "explanation": "Signals are measurable events. They help us understand learner behavior through specific observable actions and one example is how replay behavior reveals uncertainty.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            CognitiveBehaviorLog.objects.filter(
                user=self.user,
                concept=self.concept,
                event_type="EXPLANATION_EVALUATION",
            ).count(),
            1,
        )

        score = ConceptCognitiveScore.objects.get(user=self.user, concept=self.concept)
        self.assertEqual(score.reasoning_depth_score, 80)
        self.assertEqual(score.reasoning_depth, "transferable")
        self.assertEqual(score.explanation_evaluation["accuracy_score"], 9)
        self.assertTrue(CognitiveProfile.objects.filter(user=self.user).exists())

    @patch(
        "api.cognitive_services.ExplanationEvaluationService.request_ai_evaluation",
        return_value={
            "depth_score": 8,
            "accuracy_score": 9,
            "transfer_score": 7,
            "feedback": "Clear explanation with a useful example.",
            "missing_gaps": ["Add one more detail about the underlying mechanism."],
            "reasoning_level": "conceptual",
        },
    )
    @patch("api.cognitive_services.CognitiveScoringService.request_ai_score", return_value=None)
    def test_explanation_evaluation_bootstraps_first_score_when_quiz_exists(
        self,
        _mock_request_ai_score,
        _mock_request_ai,
    ):
        AssessmentResult.objects.create(user=self.user, assessment=self.assessment, score=86)

        response = self.client.post(
            reverse("concept_evaluate_explanation", args=[self.concept.id]),
            {
                "explanation": "Signals are measurable events that reveal learner behavior. For example, replaying a segment can show uncertainty while a fast accurate answer can show growing confidence.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        score = ConceptCognitiveScore.objects.get(user=self.user, concept=self.concept)
        self.assertEqual(score.raw_signals["assessment_score"], 86)
        self.assertEqual(score.reasoning_depth_score, 80)
        self.assertEqual(score.explanation_evaluation["transfer_score"], 7)

    @patch(
        "api.cognitive_services.ExplanationEvaluationService.request_ai_evaluation",
        return_value={
            "depth_score": 6,
            "accuracy_score": 7,
            "transfer_score": 5,
            "feedback": "Good start.",
            "missing_gaps": ["Add one concrete example."],
            "reasoning_level": "conceptual",
        },
    )
    def test_explanation_evaluation_without_quiz_does_not_create_first_score(self, _mock_request_ai):
        response = self.client.post(
            reverse("concept_evaluate_explanation", args=[self.concept.id]),
            {
                "explanation": "Signals help us understand how learning behavior changes over time.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(
            ConceptCognitiveScore.objects.filter(user=self.user, concept=self.concept).exists()
        )

    def test_cognitive_profile_lag_and_velocity_endpoints_return_scored_data(self):
        second_concept = Concept.objects.create(
            chapter=self.chapter,
            title="Signal Patterns",
            order=1,
            duration=15,
        )
        ConceptCognitiveScore.objects.create(
            user=self.user,
            concept=self.concept,
            comprehension_speed=62,
            retention_strength=68,
            reasoning_depth_score=58,
            attention_consistency=71,
            confidence_stability=66,
            retention_risk="medium",
            reasoning_depth="conceptual",
            lag_type="attention",
            lag_severity="medium",
            recommended_action="Reduce distractions.",
            ai_explanation="Score one",
        )
        second_score = ConceptCognitiveScore.objects.create(
            user=self.user,
            concept=second_concept,
            comprehension_speed=78,
            retention_strength=82,
            reasoning_depth_score=76,
            attention_consistency=84,
            confidence_stability=80,
            retention_risk="low",
            reasoning_depth="transferable",
            lag_type="none",
            lag_severity="none",
            recommended_action="Keep going.",
            ai_explanation="Score two",
        )
        earlier = timezone.now() - timedelta(days=1)
        ConceptCognitiveScore.objects.filter(user=self.user, concept=self.concept).update(assessed_at=earlier)
        ConceptCognitiveScore.objects.filter(pk=second_score.pk).update(assessed_at=timezone.now())

        profile_response = self.client.get(reverse("cognitive_profile"))
        lag_response = self.client.get(reverse("cognitive_lag_zones"))
        velocity_response = self.client.get(reverse("cognitive_velocity"))

        self.assertEqual(profile_response.status_code, status.HTTP_200_OK)
        self.assertEqual(profile_response.data["total_concepts_scored"], 2)
        self.assertEqual(profile_response.data["dominant_lag_type"], "attention")

        self.assertEqual(lag_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(lag_response.data), 1)
        self.assertEqual(lag_response.data[0]["lag_type"], "attention")

        self.assertEqual(velocity_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(velocity_response.data), 2)
        self.assertIn("comprehension_speed", velocity_response.data[0])

    @patch("api.cognitive_services.CognitiveScoringService.request_ai_score", return_value=None)
    def test_scoring_service_creates_initial_recall_session_idempotently(self, _mock_request_ai_score):
        CognitiveScoringService().score_concept(self.user, self.concept)
        CognitiveScoringService().score_concept(self.user, self.concept)

        sessions = RecallSession.objects.filter(user=self.user, concept=self.concept)
        self.assertEqual(sessions.count(), 1)
        self.assertEqual(sessions.first().repetition_number, 1)
        self.assertFalse(sessions.first().completed)

    def test_due_recall_sessions_are_included_in_daily_tasks(self):
        RecallSession.objects.create(
            user=self.user,
            concept=self.concept,
            scheduled_date=timezone.localdate(),
            repetition_number=1,
            interval_days=1,
            easiness_factor=2.2,
        )

        response = self.client.get(reverse("task_list"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(any(task["taskType"] == "recall" for task in response.data))

    def test_due_recall_task_sync_reuses_single_task_for_overdue_session(self):
        RecallSession.objects.create(
            user=self.user,
            concept=self.concept,
            scheduled_date=timezone.localdate() - timedelta(days=1),
            repetition_number=1,
            interval_days=1,
            easiness_factor=2.2,
        )
        DailyTask.objects.create(
            user=self.user,
            concept=self.concept,
            task_type="recall",
            title=f"Recall: {self.concept.title}",
            scheduled_date=timezone.localdate() - timedelta(days=1),
            completed=False,
        )

        synced_tasks = RecallSchedulingService().sync_due_recall_tasks(
            self.user,
            date=timezone.localdate(),
        )

        self.assertEqual(len(synced_tasks), 1)
        self.assertEqual(
            DailyTask.objects.filter(
                user=self.user,
                concept=self.concept,
                task_type="recall",
                completed=False,
            ).count(),
            1,
        )
        task = DailyTask.objects.get(
            user=self.user,
            concept=self.concept,
            task_type="recall",
            completed=False,
        )
        self.assertEqual(task.scheduled_date, timezone.localdate())
        self.assertEqual(task.title, f"Recall: {self.concept.title}")

    def test_recall_schedule_endpoint_returns_pending_sessions(self):
        RecallSession.objects.create(
            user=self.user,
            concept=self.concept,
            scheduled_date=timezone.localdate() + timedelta(days=2),
            repetition_number=1,
            interval_days=2,
            easiness_factor=2.2,
        )

        response = self.client.get(reverse("cognitive_recall_schedule"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["concept"], self.concept.id)

    def test_recall_completion_updates_profile_and_schedules_next_session(self):
        score = ConceptCognitiveScore.objects.create(
            user=self.user,
            concept=self.concept,
            comprehension_speed=60,
            retention_strength=50,
            reasoning_depth_score=58,
            attention_consistency=71,
            confidence_stability=66,
            retention_risk="medium",
            reasoning_depth="conceptual",
            lag_type="retention",
            lag_severity="medium",
            recommended_action="Review tomorrow.",
            ai_explanation="Baseline score",
        )
        recall_session = RecallSession.objects.create(
            user=self.user,
            concept=self.concept,
            scheduled_date=timezone.localdate(),
            repetition_number=1,
            interval_days=1,
            easiness_factor=2.2,
        )
        self.client.get(reverse("task_list"))

        response = self.client.post(
            reverse("cognitive_recall_complete", args=[recall_session.id]),
            {"score": 90},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        recall_session.refresh_from_db()
        score.refresh_from_db()

        next_session = RecallSession.objects.get(
            user=self.user,
            concept=self.concept,
            repetition_number=2,
        )

        self.assertTrue(recall_session.completed)
        self.assertEqual(recall_session.score, 90)
        self.assertEqual(next_session.interval_days, 6)
        self.assertEqual(score.retention_risk, "medium")
        self.assertGreater(score.retention_strength, 50)
        self.assertFalse(
            DailyTask.objects.filter(
                user=self.user,
                concept=self.concept,
                task_type="recall",
                completed=False,
                scheduled_date=timezone.localdate(),
            ).exists()
        )
        self.assertTrue(CognitiveProfile.objects.filter(user=self.user).exists())

    def test_cognitive_dashboard_returns_empty_state(self):
        response = self.client.get(reverse("cognitive_dashboard"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["scoredConcepts"], 0)
        self.assertEqual(response.data["heatmap"], [])
        self.assertEqual(response.data["velocity"], [])
        self.assertEqual(response.data["recallSchedule"], [])

    def test_cognitive_dashboard_returns_populated_aggregates(self):
        ConceptCognitiveScore.objects.create(
            user=self.user,
            concept=self.concept,
            comprehension_speed=74,
            retention_strength=69,
            reasoning_depth_score=71,
            attention_consistency=78,
            confidence_stability=73,
            retention_risk="medium",
            reasoning_depth="conceptual",
            lag_type="attention",
            lag_severity="medium",
            recommended_action="Shorter focus blocks.",
            ai_explanation="Good momentum",
        )
        RecallSession.objects.create(
            user=self.user,
            concept=self.concept,
            scheduled_date=timezone.localdate() + timedelta(days=1),
            repetition_number=1,
            interval_days=1,
            easiness_factor=2.2,
        )

        response = self.client.get(reverse("cognitive_dashboard"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["summary"]["scoredConcepts"], 1)
        self.assertEqual(response.data["summary"]["pendingRecallCount"], 1)
        self.assertEqual(len(response.data["heatmap"]), 1)
        self.assertEqual(len(response.data["radar"]), 5)
        self.assertEqual(len(response.data["lagZones"]), 1)
        self.assertEqual(len(response.data["recallSchedule"]), 1)
        self.assertEqual(len(response.data["retentionDecay"]), 7)

    @patch("api.cognitive_services.WeeklyBriefService.request_ai_brief", return_value=None)
    def test_weekly_brief_endpoint_returns_fallback_payload(self, _mock_request_ai_brief):
        response = self.client.get(reverse("cognitive_weekly_brief"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("headline", response.data)
        self.assertIn("summary", response.data)
        self.assertIsInstance(response.data["focusAreas"], list)
        self.assertIsInstance(response.data["recommendedActions"], list)

    @patch(
        "api.cognitive_services.WeeklyBriefService.request_ai_brief",
        return_value={
            "headline": "Brain Map Score is improving",
            "summary": "Your brain score looks stronger this week.",
            "focusAreas": ["Brain map focus should stay on retention."],
            "recommendedActions": ["Use this brain score trend to plan recall."],
        },
    )
    def test_weekly_brief_endpoint_sanitizes_unsafe_copy(self, _mock_request_ai_brief):
        ConceptCognitiveScore.objects.create(
            user=self.user,
            concept=self.concept,
            comprehension_speed=74,
            retention_strength=69,
            reasoning_depth_score=71,
            attention_consistency=78,
            confidence_stability=73,
            retention_risk="medium",
            reasoning_depth="conceptual",
            lag_type="retention",
            lag_severity="medium",
            recommended_action="Schedule a recall check tomorrow.",
            ai_explanation="Good momentum",
        )

        response = self.client.get(reverse("cognitive_weekly_brief"))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertNotIn("brain", response.data["headline"].lower())
        self.assertNotIn("brain", response.data["summary"].lower())
        self.assertTrue(all("brain" not in item.lower() for item in response.data["focusAreas"]))
        self.assertTrue(all("brain" not in item.lower() for item in response.data["recommendedActions"]))
