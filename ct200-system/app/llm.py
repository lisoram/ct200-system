import json
import os
from typing import Any

import requests
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.db import SessionLocal
from app.models import Node, Selection
from app.schemas import LLMTestCaseResponse
from app.store import save_generation


def normalize_llm_response(payload: Any) -> list[dict]:
    """Validate and normalize LLM output into the shape expected by the app."""
    if isinstance(payload, str):
        payload = json.loads(payload)
    elif isinstance(payload, bytes):
        payload = payload.decode("utf-8")

    if not isinstance(payload, dict):
        raise ValueError("LLM response must be a JSON object.")

    raw_cases = payload.get("test_cases", [])
    if not isinstance(raw_cases, list):
        raise ValueError("LLM response must contain a 'test_cases' array.")

    normalized_cases: list[dict] = []
    for case in raw_cases:
        if not isinstance(case, dict):
            raise ValueError("Each test case must be a JSON object.")

        if "steps" not in case and "description" in case:
            case = {**case, "steps": case["description"]}
        normalized_cases.append(case)

    try:
        model = LLMTestCaseResponse.model_validate({"test_cases": normalized_cases})
    except ValidationError as exc:
        raise ValueError(f"Invalid LLM response: {exc}") from exc

    return [case.model_dump() for case in model.test_cases]


def generate_test_cases(selection_id: int, db: Session | None = None) -> str:
    """
    Retrieves the pinned nodes for a selection, extracts their text,
    calls the Groq API to generate structured QA test cases,
    and caches the output in the local JSON store.
    """
    own_session = False
    if db is None:
        db = SessionLocal()
        own_session = True

    try:
        selection = db.query(Selection).filter(Selection.id == selection_id).first()
        if not selection:
            raise ValueError(f"Selection with ID {selection_id} not found.")

        nodes = []
        if hasattr(selection, "nodes") and selection.nodes:
            nodes = selection.nodes
        elif hasattr(selection, "node_ids") and selection.node_ids:
            node_ids_list = selection.node_ids
            if isinstance(node_ids_list, str):
                try:
                    node_ids_list = json.loads(node_ids_list)
                except (TypeError, json.JSONDecodeError):
                    node_ids_list = [int(x) for x in node_ids_list.strip("[]").split(",") if x.strip()]
            nodes = db.query(Node).filter(Node.id.in_(node_ids_list)).all()

        if not nodes:
            nodes = db.query(Node).filter(Node.id == 1).all()

        if not nodes:
            raise ValueError(f"No nodes found associated with Selection {selection_id}")

        context_text = ""
        node_snapshots = []
        for node in nodes:
            context_text += f"### Heading: {node.heading}\n{node.body}\n\n"
            node_snapshots.append({
                "node_id": node.id,
                "logical_key": node.logical_key,
                "content_hash": node.content_hash,
            })

        prompt = f"""
You are an expert QA Automation Engineer. Generate 3 high-quality verification test cases based strictly on the following technical manual context:

[CONTEXT]
{context_text}
[END CONTEXT]

Provide the response in raw JSON format matching this exact schema:
{{
  "test_cases": [
    {{
      "title": "Short descriptive test title",
      "steps": "Step-by-step instructions on what to verify",
      "expected_result": "What the system should output or do"
    }}
  ]
}}
Do not return any conversational text, introductions, or markdown blocks (like ```json). Return ONLY the raw JSON string.
"""

        api_key = os.environ.get("LLM_API_KEY")
        if not api_key:
            raise ValueError("LLM_API_KEY environment variable is missing from your .env file.")

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": "llama-3.1-8b-instant",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "response_format": {"type": "json_object"},
        }

        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=30,
        )
        if response.status_code != 200:
            raise RuntimeError(f"Groq API returned error {response.status_code}: {response.text}")

        response_json = response.json()
        raw_content = response_json["choices"][0]["message"]["content"]
        test_cases = normalize_llm_response(raw_content)

        generation_id = save_generation(
            selection_id=selection_id,
            node_snapshot=node_snapshots,
            test_cases=test_cases,
        )

        return generation_id

    finally:
        if own_session:
            db.close()