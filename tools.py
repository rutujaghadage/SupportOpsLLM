import time

from llm_client import load_prompt_version, client, enc
from pathlib import Path
import json

tickets = json.loads(Path("tickets.json").read_text(encoding="utf-8"))


INVOICES = {
    "INV-2026-1142": {"amount": 49.99, "date": "Nov 25, 2026", "times": ["9:14 AM", "9:15 AM"], "status": "charged twice"}
}
DOCS = {
        "password reset": ["Reset link expires in 2 hours. Request a new link.", "Check spam folder, then request a new link."],
        "2fa": ["SMS codes can take 2 minutes. Request only once, then wait."],
    }

def lookup_invoice(invoice_id):
    return INVOICES.get(invoice_id, {"error": "invoice not found"})

def search_kb(query):
    
    return DOCS.get(query.lower(), ["No docs found."])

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
        latency = time.time() - start
        print(f"version = {cfg['version']} latency={latency:.2f}s tokens={resp.usage.total_tokens} cost=${(resp.usage.prompt_tokens * 0.15 + resp.usage.completion_tokens * 0.60) / 1_000_000:.6f}")
        return msg.content

    # Tool call found, run it yourself
    for i in range(len(msg.tool_calls)):
        tool_call = msg.tool_calls[i]
        name = tool_call.function.name
        args = json.loads(tool_call.function.arguments)
        print(f"TOOL CALL: {name} {args}")

    if name == "lookup_invoice":
        if args["invoice_id"].startswith("INV-"):
            result = lookup_invoice(args["invoice_id"])
        else:
            result = {"error": "invalid invoice ID"}
    elif name == "search_kb":
        result = search_kb(args["query"])
        if result == ["No docs found."]:
            result = {"error": "No docs found."}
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

def run_ticket_stream(ticket_text):
    start = time.time()
    messages = [
        {"role": "system", "content": cfg['system_prompt']},
        {"role": "user", "content": ticket_text},
    ]

    stream = client.chat.completions.create(
        model=cfg["model"],
        messages=messages,
        tools=tools,
        tool_choice="auto",
        temperature=0,
        stream=True,
        stream_options={"include_usage": True},
    )

    full_text = ""
    tool_calls = {}
    finish_reason = None
    usage = None
    ttft = None

    for chunk in stream:
        if chunk.choices:
            delta = chunk.choices[0].delta
            if ttft is None and (delta.content or delta.tool_calls):
                ttft = time.time() - start
            if delta.content:
                print(delta.content, end="", flush=True)
                full_text += delta.content
            if delta.tool_calls:
                for tc in delta.tool_calls:
                    idx = tc.index
                    if idx not in tool_calls:
                        tool_calls[idx] = {"id": "", "name": "", "arguments": ""}
                    if tc.id:
                        tool_calls[idx]["id"] = tc.id
                    if tc.function.name:
                        tool_calls[idx]["name"] = tc.function.name
                    if tc.function.arguments:
                        tool_calls[idx]["arguments"] += tc.function.arguments
            if chunk.choices[0].finish_reason:
                finish_reason = chunk.choices[0].finish_reason
        if chunk.usage:
            usage = chunk.usage

    latency = time.time() - start

    if not tool_calls:
        if usage:
            cost = (usage.prompt_tokens * 0.15 + usage.completion_tokens * 0.60) / 1_000_000
            print(f"\nprompt_version={cfg['version']} ttft={ttft:.2f}s tokens={usage.total_tokens} latency={latency:.2f}s cost=${cost:.6f}")
        return full_text

    tc = tool_calls[0]
    name = tc["name"]
    args = json.loads(tc["arguments"])
    print(f"\nTOOL CALL: {name} {args}")

    if name == "lookup_invoice":
        result = lookup_invoice(args["invoice_id"]) if args["invoice_id"].startswith("INV-") else {"error": "invalid invoice ID"}
    elif name == "search_kb":
        result = search_kb(args["query"])
    else:
        result = {"error": "unknown tool"}

    messages.append({"role": "assistant", "content": full_text or None, "tool_calls": [{"id": tc["id"], "type": "function", "function": {"name": name, "arguments": tc["arguments"]}}]})
    messages.append({"role": "tool", "tool_call_id": tc["id"], "content": json.dumps(result)})

    stream2 = client.chat.completions.create(
        model=cfg["model"],
        messages=messages,
        temperature=0.4,
        stream=True,
        stream_options={"include_usage": True},
    )
    full_text2 = ""
    usage2 = None
    for chunk in stream2:
        if chunk.choices and chunk.choices[0].delta.content:
            print(chunk.choices[0].delta.content, end="", flush=True)
            full_text2 += chunk.choices[0].delta.content
        if chunk.usage:
            usage2 = chunk.usage

    latency = time.time() - start
    print()
    if usage2:
        cost = (usage2.prompt_tokens * 0.15 + usage2.completion_tokens * 0.60) / 1_000_000
        print(f"prompt_version={cfg['version']} ttft={ttft:.2f}s tokens={usage2.total_tokens} latency={latency:.2f}s cost=${cost:.6f}")
    return full_text2


for ticket_id, ticket_text in tickets.items():
    print(f"\n--- {ticket_id} ---")
    run_ticket_stream(ticket_text)
