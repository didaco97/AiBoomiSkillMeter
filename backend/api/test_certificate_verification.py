from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import Course, Roadmap


class CertificateVerificationTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="certificate-owner",
            password="secret123",
            first_name="Asha",
            last_name="Patil",
        )
        self.course = Course.objects.create(
            title="Django API Testing",
            description="A course used to verify certificate API behavior.",
        )

    def test_completed_certificate_can_be_verified_without_authentication(self):
        completed_at = timezone.now()
        roadmap = Roadmap.objects.create(
            user=self.user,
            course=self.course,
            progress=100,
            completed_at=completed_at,
            certificate_id="CERT-VALID-001",
        )

        response = self.client.get(
            reverse("certificate_verify", args=[roadmap.certificate_id])
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["valid"])
        self.assertEqual(response.data["certificate_id"], roadmap.certificate_id)
        self.assertEqual(response.data["student_name"], "Asha Patil")
        self.assertEqual(response.data["course_title"], self.course.title)

    def test_unknown_certificate_id_returns_explicit_invalid_result(self):
        response = self.client.get(
            reverse("certificate_verify", args=["CERT-UNKNOWN"])
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertFalse(response.data["valid"])
        self.assertEqual(response.data["error"], "Certificate ID not found")

    def test_incomplete_roadmap_certificate_is_never_reported_as_valid(self):
        roadmap = Roadmap.objects.create(
            user=self.user,
            course=self.course,
            progress=80,
            certificate_id="CERT-INCOMPLETE",
        )

        response = self.client.get(
            reverse("certificate_verify", args=[roadmap.certificate_id])
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(response.data["valid"])
        self.assertEqual(response.data["error"], "Certificate invalid")
