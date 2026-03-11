import requests

BASE = "http://localhost:8000"


def main() -> None:
    for idx in range(3):
        payload = {"request_type": "create_server", "instance_type": "t3.micro"}
        response = requests.post(f"{BASE}/tickets", json=payload, timeout=5)
        response.raise_for_status()
        print(f"created[{idx}] -> {response.json()['ticket_id']}")


if __name__ == "__main__":
    main()
