"""Pin both the shared envelope and the concrete broker contracts."""

import json
from pathlib import Path

from app.events.models import ClickEvent
from app.events.models import DeadLetter
from app.events.models import Event
from app.events.models import URLCreatedEvent


def test_event_schemas_match_master():
    models = (Event, ClickEvent, URLCreatedEvent, DeadLetter)
    schemas = {model.__name__: model.model_json_schema() for model in models}
    expected = Path(__file__).parent / "fixtures/event-schemas.json"
    assert (
        json.dumps(schemas, indent=2) + "\n"
    ).encode() == expected.read_bytes()
