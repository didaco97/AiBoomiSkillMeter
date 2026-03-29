"""
Standalone integration check script.

This file is intentionally safe to import during Django's unittest discovery.
Run it directly when you want to probe a live local backend.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import requests


BASE_URL = os.getenv("SKILLMETER_BASE_URL", "http://127.0.0.1:8001/api")


def record_result(results: list[tuple[str, bool, str]], name: str, passed: bool, details: str = "") -> None:
    label = "[PASS]" if passed else "[FAIL]"
    results.append((name, passed, details))
    print(f"{label} {name}")
    if details:
        print(f"  Details: {details}")


def main() -> int:
    results: list[tuple[str, bool, str]] = []

    print("=" * 60)
    print("COMPREHENSIVE INTEGRATION TEST")
    print("=" * 60)

    try:
        response = requests.get(f"{BASE_URL}/hello/", timeout=5)
        message = response.json().get("message", "") if response.headers.get("content-type", "").startswith("application/json") else ""
        record_result(results, "Backend Server Running", response.status_code == 200, message)
    except Exception as exc:  # pragma: no cover - script path
        record_result(results, "Backend Server Running", False, str(exc))

    try:
        login_response = requests.post(
            f"{BASE_URL}/auth/login/",
            json={"username": "testuser", "password": "password123"},
            timeout=5,
        )
        login_data = login_response.json()
        has_token = "access" in login_data
        record_result(
            results,
            "Authentication System",
            login_response.status_code == 200 and has_token,
            f"Token received: {has_token}",
        )

        if has_token:
            access_token = login_data["access"]
            headers = {"Authorization": f"Bearer {access_token}"}
            temp_resume = Path("test_resume.pdf")
            temp_resume.write_bytes(b"%PDF-1.4 test content")

            with temp_resume.open("rb") as resume_file:
                upload_response = requests.post(
                    f"{BASE_URL}/upload-resume/",
                    headers=headers,
                    files={"resume": resume_file},
                    timeout=10,
                )

            temp_resume.unlink(missing_ok=True)

            upload_message = (
                upload_response.json().get("message", "")
                if upload_response.headers.get("content-type", "").startswith("application/json")
                else ""
            )
            record_result(
                results,
                "Resume Upload (Authenticated)",
                upload_response.status_code == 201,
                upload_message,
            )

            profile_response = requests.get(
                f"{BASE_URL}/auth/user/",
                headers=headers,
                timeout=5,
            )
            profile_name = (
                profile_response.json().get("username", "N/A")
                if profile_response.headers.get("content-type", "").startswith("application/json")
                else "N/A"
            )
            record_result(
                results,
                "User Profile Access",
                profile_response.status_code == 200,
                f"User: {profile_name}",
            )
    except Exception as exc:  # pragma: no cover - script path
        record_result(results, "Authentication Flow", False, str(exc))

    try:
        mentors_response = requests.get(f"{BASE_URL}/mentors/", timeout=5)
        mentor_count = len(mentors_response.json()) if mentors_response.status_code == 200 else 0
        record_result(results, "Mentor List Endpoint", mentors_response.status_code == 200, f"Count: {mentor_count}")
    except Exception as exc:  # pragma: no cover - script path
        record_result(results, "Mentor List Endpoint", False, str(exc))

    try:
        temp_resume = Path("unauth_test.pdf")
        temp_resume.write_bytes(b"%PDF-1.4 unauth")

        with temp_resume.open("rb") as resume_file:
            unauth_response = requests.post(
                f"{BASE_URL}/upload-resume/",
                files={"resume": resume_file},
                timeout=5,
            )

        temp_resume.unlink(missing_ok=True)

        record_result(
            results,
            "Upload Security (Blocks Unauthenticated)",
            unauth_response.status_code == 401,
            "Correctly rejected unauthorized request",
        )
    except Exception as exc:  # pragma: no cover - script path
        record_result(results, "Upload Security Check", False, str(exc))

    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    passed = sum(1 for _, ok, _ in results if ok)
    failed = len(results) - passed

    print(f"Passed: {passed}/{len(results)}")
    print(f"Failed: {failed}/{len(results)}")

    if failed > 0:
        print("\nFailed Tests:")
        for name, ok, details in results:
            if not ok:
                print(f"  - {name}: {details}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
