#!/usr/bin/env bash
set -euo pipefail

BASE="http://localhost:8000"

echo "Creating ticket..."
TICKET=$(curl -s -X POST "$BASE/tickets" \
  -H "Content-Type: application/json" \
  -d '{"request_type":"create_server","instance_type":"t3.micro"}' | jq -r '.ticket_id')

echo "Approving $TICKET..."
curl -s -X POST "$BASE/tickets/$TICKET/approve" >/dev/null

echo "Final ticket:"
curl -s "$BASE/tickets/$TICKET" | jq
