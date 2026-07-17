import pytest

from app.llm import normalize_llm_response
from app.parser import parse_markdown_tree


def test_parse_markdown_tree_disambiguates_duplicate_sibling_headings():
    markdown = "# Parent\n## Notes\nBody one\n## Notes\nBody two\n"

    root = parse_markdown_tree(markdown)
    children = [child for child in root.children if child.heading != "_preamble"]

    assert len(children) == 1
    assert children[0].heading == "Parent"
    assert [child.heading for child in children[0].children] == ["Notes", "Notes"]
    assert children[0].children[0].logical_key.endswith("#2") is False
    assert children[0].children[1].logical_key.endswith("#2") is True


def test_normalize_llm_response_accepts_valid_structured_payload():
    payload = {
        "test_cases": [
            {
                "title": "Verify alarm threshold",
                "steps": "1. Open the alarm screen\n2. Confirm threshold is shown",
                "expected_result": "The threshold is displayed",
            },
            {
                "title": "Verify alarm reset",
                "steps": "1. Trigger the alarm\n2. Reset it",
                "expected_result": "The alarm is cleared",
            },
            {
                "title": "Verify alarm persistence",
                "steps": "1. Reopen the device\n2. Look for the alarm",
                "expected_result": "The alarm remains visible",
            },
        ]
    }

    result = normalize_llm_response(payload)

    assert len(result) == 3
    assert result[0]["title"] == "Verify alarm threshold"


def test_normalize_llm_response_rejects_blank_required_fields():
    payload = {
        "test_cases": [
            {
                "title": "   ",
                "steps": "1. Do the action",
                "expected_result": "Outcome",
            }
        ]
    }

    with pytest.raises(ValueError):
        normalize_llm_response(payload)
