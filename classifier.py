import time

from llm_client import load_prompt_version, client, enc
import json
from pathlib import Path

tickets = Path("tickets.json").read_text(encoding="utf-8")

def classify(ticket_text, temperature = 0):
    response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[
        {"role": "system", "content": "Classify the support ticket. Return only JSON matching the schema."},
        {"role": "user", "content": ticket_text},
    ],
    response_format={
        "type": "json_schema",
        "json_schema": {
            "name": "ticket_classification",
            "schema": {
                "type": "object",
                "properties": {
                    "category": {"type": "string", "enum": ["billing", "account", "technical", "feature_request", "other"]},
                    "severity": {"type": "string", "enum": ["low", "medium", "high", "urgent"]},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "summary": {"type": "string", "maxLength": 140}
                },
                "required": ["category", "severity", "confidence", "summary"],
                "additionalProperties": False
            }
        }
    },
    temperature=0,
    )
    result = json.loads(response.choices[0].message.content)
    usage = response.usage
    cost = (usage.prompt_tokens * 0.15 + usage.completion_tokens * 0.60) / 1_000_000
    print(f"prompt_version=v4 temp=0 tokens={usage.total_tokens} cost=${cost:.6f}")
    return result

if __name__ == "__main__":
    for ticket_id, ticket_text in json.loads(tickets).items():
        start = time.time()
        classification = classify(ticket_text)
        
        end = time.time()
        print(f"{ticket_id}: {classification} (Time: {end - start:.2f}s)")
