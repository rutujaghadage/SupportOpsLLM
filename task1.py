import tiktoken
enc = tiktoken.encoding_for_model("gpt-4o-mini")
import tiktoken
import os, time
from dotenv import load_dotenv
from openai import OpenAI
from pathlib import Path
from textwrap import dedent

enc = tiktoken.encoding_for_model("gpt-4o-mini")
INPUT_PRICE_PER_MILLION = 0.15

def show(label, text):
    tokens = enc.encode(text)
    count = len(tokens)
    cost = float(count * INPUT_PRICE_PER_MILLION / 1_000_000)
    words = len(text.split())
    print(f"{label}: {count} tokens, {words} words, ${cost:.6f}")


load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def call_llm(prompt, temperature=0.0, max_tokens=500):
    for attempt in range(3):
        try:
            start = time.time()
            resp = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are SupportOps, answer only from the provided context."},
                    {"role": "user", "content": prompt},
                ],
                temperature=temperature,
                max_tokens=max_tokens,
            )
            latency = time.time() - start
            usage = resp.usage
            cost = (usage.prompt_tokens * 0.15 + usage.completion_tokens * 0.60) / 1_000_000
            print(f"temp={temperature} tokens={usage.total_tokens} latency={latency:.2f}s cost=${cost:.6f}")
            return resp.choices[0].message.content
        except Exception as e:
            print(f"attempt {attempt+1} failed: {e}")
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


paragraph = {
    "Draft a reply to: My password reset link expired. Be polite, give 3 steps, and do not invent a link"
}


def write_version():
    prompt_content = """---
        name: support_draft
        version: v1
        model: gpt-4o-mini
        temperature: 0.3
        ---

        System prompt:
        You are SupportOps, answer only from the provided context. Do not invent links. Cite sources.

        User template:
        Ticket: {ticket}
        Retrieved docs: {docs}

        Expected output:
        Polite draft reply, 3 steps max, with citations.
        """
    output_path = Path("prompts/v1_support_draft.md")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(prompt_content, encoding="utf-8")
    print("Versioned prompt saved")

for t in paragraph:
    show(t, t)
    resp = call_llm(prompt = t, temperature = 0.0)
    print(resp)
    resp1 = call_llm(prompt = t, temperature = 0.7)
    print(resp1)
    resp2 = call_llm(prompt = t, temperature = 1.2)
    print(resp2)
    write_version()
    