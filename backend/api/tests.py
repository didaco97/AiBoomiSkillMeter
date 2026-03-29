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
    Booking,
    Chapter,
    Concept,
    Course,
    MentorProfile,
    Roadmap,
    UserProgress,
)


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
