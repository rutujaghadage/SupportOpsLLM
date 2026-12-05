Architecture Diagram below

\task1.py,\cli.py(Client layer) -> tools.py(orchestration layer) -> prompts\v1_support_draft.md,prompts\v2_support_draft.md,prompts\v3_support_draft.md,prompts\v4_support_draft.md (prompt layer) ->  llm_client.py(LLM client layer) -> lookup_invoice, search_kb, \tickets.json ( Tools + Data  layer)

Observability is logging for example " prompt_version=v1 temp=0.3 tokens=175 latency=2.45s cost=$0.000061"
Guardrail : through System prompt like " You are SupportOps, answer only from the provided context. Do not invent links. Cite sources"