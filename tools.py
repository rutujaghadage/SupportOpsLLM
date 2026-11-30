import time

from llm_client import load_prompt_version, client, enc
from pathlib import Path
import json

tickets = json.loads(Path("tickets.json").read_text(encoding="utf-8"))


INVOICES = {
    "INV-2026-1142": {"amount": 49.99, "date": "Nov 25, 2026", "times": ["9:14 AM", "9:15 AM"], "status": "charged twice"}
}

def lookup_invoice(invoice_id):
    return INVOICES.get(invoice_id, {"error": "invoice not found"})

def search_kb(query):
    docs = {
        "password reset": ["Reset link expires in 2 hours. Request a new link.", "Check spam folder, then request a new link."],
        "2fa": ["SMS codes can take 2 minutes. Request only once, then wait."],
    }
    return docs.get(query.lower(), ["No docs found."])

tools = [
    {
        "type": "function",
        "function": {
            "name": "lookup_invoice",
            "description": "Look up an invoice by ID. Returns amount, date, and status.",
            "parameters": {
                "type": "object",
                "properties": {
                    "invoice_id": {"type": "string", "description": "Invoice ID, e.g. INV-2026-1142"}
                },
                "required": ["invoice_id"],
                "additionalProperties": False
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "search_kb",
            "description": "Search the support knowledge base. Returns relevant docs.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query, e.g. password reset"}
                },
                "required": ["query"],
                "additionalProperties": False
            }
        }
    }
]


cfg = load_prompt_version("v4")
def run_ticket(ticket_text):
    start = time.time()
    messages = [
        {"role": "system", "content": cfg['system_prompt']},
        {"role": "user", "content": ticket_text},
    ]

    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        tools=tools,
        tool_choice="auto",
        temperature=0,
    )
    msg = resp.choices[0].message

    # No tool call, return the reply directly
    if not msg.tool_calls:
        return msg.content

    # Tool call found, run it yourself
    tool_call = msg.tool_calls[0]
    name = tool_call.function.name
    args = json.loads(tool_call.function.arguments)
    print(f"TOOL CALL: {name} {args}")

    if name == "lookup_invoice":
        result = lookup_invoice(args["invoice_id"])
    elif name == "search_kb":
        result = search_kb(args["query"])
    else:
        result = {"error": "unknown tool"}

    # Send the tool result back to the model
    messages.append(msg)
    messages.append({
        "role": "tool",
        "tool_call_id": tool_call.id,
        "content": json.dumps(result),
    })

    resp2 = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=messages,
        temperature=0.4,
    )
    latency = time.time() - start
    print(f"version = {cfg['version']} latency={latency:.2f}s tokens={resp2.usage.total_tokens} cost=${(resp2.usage.prompt_tokens * 0.15 + resp2.usage.completion_tokens * 0.60) / 1_000_000:.6f}")
    return resp2.choices[0].message.content


for ticket_id, ticket_text in tickets.items():
    print(f"\n--- {ticket_id} ---")
    result = run_ticket(ticket_text)
    print(result)