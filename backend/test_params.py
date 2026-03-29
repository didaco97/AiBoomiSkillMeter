from __future__ import annotations

import json
import os
import sys

import requests
from dotenv import load_dotenv


def main() -> int:
    load_dotenv()

    api_key = os.getenv("TAVUS_API_KEY", "").strip()
    replica_id = os.getenv("TAVUS_REPLICA_ID", "").strip()

    if not api_key or not replica_id:
        print("Set TAVUS_API_KEY and TAVUS_REPLICA_ID before running this script.")
        return 1

    headers = {
        "x-api-key": api_key,
        "Content-Type": "application/json",
    }

    print("=== Test 1: Minimal Persona (No Echo Mode) ===")
    minimal_payload = {
        "persona_name": "Test_Simple",
        "system_prompt": "Test",
        "default_replica_id": replica_id,
    }
    print(f"Payload: {json.dumps(minimal_payload, indent=2)}")
    response = requests.post(
        "https://tavusapi.com/v2/personas",
        headers=headers,
        json=minimal_payload,
        timeout=30,
    )
    print(f"Status: {response.status_code}")
    print(f"Response: {response.text[:500]}\n")

    print("=== Test 2: With Context ===")
    context_payload = {
        "persona_name": "Test_Context",
        "context": "You are a test interviewer.",
        "default_replica_id": replica_id,
    }
    print(f"Payload: {json.dumps(context_payload, indent=2)}")
    response2 = requests.post(
        "https://tavusapi.com/v2/personas",
        headers=headers,
        json=context_payload,
        timeout=30,
    )
    print(f"Status: {response2.status_code}")
    print(f"Response: {response2.text[:500]}\n")

    with open("persona_test_results.txt", "w", encoding="utf-8") as handle:
        handle.write(f"Test 1 (system_prompt): {response.status_code}\n")
        handle.write(f"{response.text}\n\n")
        handle.write(f"Test 2 (context): {response2.status_code}\n")
        handle.write(f"{response2.text}\n")

    return 0


if __name__ == "__main__":
    sys.exit(main())
