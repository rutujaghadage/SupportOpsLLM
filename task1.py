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

def load_prompt_version(version):
    path = Path(f"prompts/{version}_support_draft.md")
    text = path.read_text(encoding="utf-8")

    # Split frontmatter, between the two --- lines, from the body
    parts = text.split("---")
    # parts[1] is frontmatter, parts[2] is body
    front = parts[1].strip()
    body = parts[2].strip()

    cfg = {}
    for line in front.splitlines():
        if ":" in line:
            key, val = line.split(":", 1)
            cfg[key.strip()] = val.strip()

    # Body sections, split on the headings
    system = body.split("System prompt:")[1].split("User template:")[0].strip()
    user_template = body.split("User template:")[1].split("Expected output:")[0].strip()

    return {
        "version": cfg["version"],
        "model": cfg["model"],
        "temperature": float(cfg["temperature"]),
        "system_prompt": system,
        "user_template": user_template,
    }

cfg = load_prompt_version("v4")
def call_llm(prompt, temperature=cfg['temperature'], max_tokens=500):
    for attempt in range(3):
        try:                        
            stream = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": cfg['system_prompt']},
                    {"role": "user", "content": prompt},
                ],
                temperature=cfg['temperature'],
                max_tokens=500,
                stream = True,
                stream_options = {"include_usage": True}
            )
            
            # cost = (usage.prompt_tokens * 0.15 + usage.completion_tokens * 0.60) / 1_000_000
            # print(f"prompt_version={cfg['version']} temp={cfg['temperature']} tokens={stream1.usage.total_tokens} latency={latency:.2f}s cost=${cost:.6f}")
            
            return stream
        except Exception as e:
            print(f"attempt {attempt+1} failed: {e}")
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


paragraph = {
    "Ticket 1": "My password reset link expired. I clicked it 2 hours after I got the email. Please help me reset my password.",
    "Ticket 2": "While accessing the application, transaction records take significantly longer than usual to load, and some records appear missing or not updated immediately after submission. I have logged out and back in and cleared the cache, the problem continues.",
    "Ticket 3": "I cannot log in. I requested a 2FA code by SMS 3 times in the last 10 minutes and did not receive any code. My phone number is correct and I have network signal.",
    "Ticket 4": "I was charged twice for the same invoice, INV-2026-1142, $49.99 on Nov 25, 2026, once at 9:14 AM and once at 9:15 AM. Please refund the duplicate charge and confirm..",
    "Ticket 5": "File upload fails with error 500 when I try to upload a 12 MB PDF invoice. Smaller files under 5 MB work fine. This started yesterday, Nov 25.",
}

# for t,val in paragraph.items():
#     resp = call_llm(prompt = val)
#     print(resp)
full_text = ""
start = time.time()
stream = call_llm(prompt = paragraph["Ticket 4"]) 
usage = None
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
        delta = chunk.choices[0].delta.content
        print(delta, end="", flush=True)
        full_text += delta
    if chunk.usage:
        usage = chunk.usage
    
latency = time.time() - start
cost = (usage.prompt_tokens * 0.15 + usage.completion_tokens * 0.60) / 1_000_000
print()
print(f"\nprompt_version={cfg['version']} temp={cfg['temperature']} tokens={usage.total_tokens} latency={latency:.2f}s cost=${cost:.6f}")
