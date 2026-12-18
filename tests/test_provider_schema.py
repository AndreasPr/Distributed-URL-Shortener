"""Keep documentation changes out of the model's structured output request."""

import ast
import json
from pathlib import Path

from app.abuse.schemas import ModelVerdict
from scripts.style_audit import Inventory


def test_model_verdict_schema_matches_master():
    fixture = Path(__file__).parent / "fixtures/llm/model-verdict.json"
    actual = json.dumps(ModelVerdict.model_json_schema(), indent=2) + "\n"
    assert actual.encode() == fixture.read_bytes()


def test_schema_exception_is_top_level_and_path_specific():
    inventory = Inventory()
    inventory.path = "app/abuse/schemas.py"
    inventory.visit(
        ast.parse(
            "class ModelVerdict: pass\n"
            "class Other:\n    class ModelVerdict: pass\n"
        )
    )
    inventory.path = "app/other.py"
    inventory.visit(ast.parse("class ModelVerdict: pass"))
    assert inventory.counts["Provider schema exceptions"] == 1
    assert inventory.counts["Public classes missing docstrings"] == 3
