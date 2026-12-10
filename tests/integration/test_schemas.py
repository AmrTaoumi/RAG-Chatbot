"""The JSON Schemas match the examples in the docs they were written from.

These tests don't need the stack. If a doc example changes, its schema must change too.
"""

import json
import re

import pytest
from jsonschema import Draft202012Validator

from helpers import ROOT, SCHEMAS, check_event, check_response

CATALOGUE = (ROOT / "docs" / "events" / "event-catalogue.md").read_text()
CONTRACTS = (ROOT / "docs" / "architecture" / "contracts.md").read_text()
JSON_BLOCK = re.compile(r"```json\n(.*?)```", re.S)
EVENT_TYPES = [
    "DocumentDiscovered",
    "DocumentFetched",
    "DocumentExtracted",
    "ChunksIndexed",
    "RetrievalCompleted",
    "AnswerGenerated",
    "UserLoggedIn",
    "UserLoggedOut",
]


def example_after(text, *markers):
    # the first JSON block after the markers, found in order
    position = 0
    for marker in markers:
        position = text.index(marker, position)
    return json.loads(JSON_BLOCK.search(text, position).group(1))


@pytest.mark.parametrize("path", sorted(p.relative_to(SCHEMAS).as_posix() for p in SCHEMAS.rglob("*.json")))
def test_schema_is_valid(path):
    Draft202012Validator.check_schema(json.loads((SCHEMAS / path).read_text()))


@pytest.mark.parametrize("event_type", EVENT_TYPES)
def test_catalogue_example_matches_schema(event_type):
    event = example_after(CATALOGUE, f"\n## {event_type}\n")
    assert event["eventType"] == event_type
    check_event(event)


@pytest.mark.parametrize(
    "name, markers",
    [
        ("documents", ["**GET /documents**", "Response `200 OK`:"]),
        ("search", ["**GET /search**", "Response `200 OK`:"]),
        ("chat", ["**POST /chat**", "Response `200 OK`:"]),
        ("chat", ["**POST /chat**", "Fallback (no source found):"]),
        ("discover", ["**POST /discover**", "Response `200 OK`:"]),
        ("conversations", ["**GET /conversations**", "Response `200 OK`:"]),
        ("messages", ["**GET /conversations/{id}/messages**", "Response `200 OK`:"]),
        ("auth-user", ["**POST /auth/register**", "Response `201 Created`:"]),
        ("auth-token", ["**POST /auth/login**", "Response `200 OK`:"]),
        ("auth-user", ["**GET /auth/me**", "Response `200 OK`:"]),
    ],
)
def test_contracts_example_matches_schema(name, markers):
    check_response(name, example_after(CONTRACTS, *markers))
