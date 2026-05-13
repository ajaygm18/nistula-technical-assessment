import json
from pathlib import Path

import httpx

# Testing our app using different messages to check the response instead of using postman.
API_URL = "http://localhost:8000/webhook/message"
SAMPLE_DIR = Path(__file__).resolve().parents[1] / "sample_payloads"


def main() -> None:
    for sample_path in sorted(SAMPLE_DIR.glob("*.json")):
        payload = json.loads(sample_path.read_text(encoding="utf-8"))
        print(f"\n== {sample_path.name} ==")
        try:
            response = httpx.post(API_URL, json=payload, timeout=30)
            response.raise_for_status()
        except httpx.ConnectError:
            print("Could not connect to http://localhost:8000. use command 'uvicorn app.main:app --reload'.")
            return
        except httpx.HTTPError as exc:
            print(f"Request failed: {exc}")
            if getattr(exc, "response", None) is not None:
                print(exc.response.text)
            continue

        print(json.dumps(response.json(), indent=2))


if __name__ == "__main__":
    main()
