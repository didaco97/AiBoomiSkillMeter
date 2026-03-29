from __future__ import annotations

import os
import sys

from dotenv import load_dotenv


def main() -> int:
    load_dotenv()

    api_key = os.getenv("GEMINI_API_KEY")
    print(f"API Key found: {api_key[:5]}...{api_key[-5:] if api_key else 'None'}")

    if not api_key:
        print("ERROR: GEMINI_API_KEY not found.")
        return 1

    import google.generativeai as genai

    genai.configure(api_key=api_key)

    try:
        print("Listing available models...")
        for model in genai.list_models():
            if "generateContent" in model.supported_generation_methods:
                print(model.name)

        model_name = os.getenv("GENAI_TEST_MODEL", "gemini-2.5-flash")
        print(f"\nTesting {model_name}...")
        model = genai.GenerativeModel(model_name)
        response = model.generate_content("Hello")
        print(f"Success with {model_name}: {response.text}")
        return 0
    except Exception as exc:  # pragma: no cover - script path
        print(f"Error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
