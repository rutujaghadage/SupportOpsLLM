import os
from pathlib import Path
from random import random
import time
from openai import APIStatusError, OpenAI, APIConnectionError, Timeout
from dotenv import load_dotenv
import tiktoken

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
enc = tiktoken.encoding_for_model("gpt-4o-mini")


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


def call_llm(messages, model = "gpt-4o-mini", temperature = 0, max_attempt = 3):
    start = time.time()
    for attempt in range(1, max_attempt + 1 ):
        try:
            kwargs = {
                "model": model,
                "messages": messages,
                "temperature": temperature,}
            response = client.chat.completions.create(**kwargs)
            latency = time.time() - start
            usage = response.usage
            cost = (usage.prompt_tokens * 0.15 + usage.completion_tokens * 0.60) / 1_000_000
            print(f"model={model} temp={temperature} tokens={usage.total_tokens} latency={latency:.2f}s cost=${cost:.6f}")
            return response
        except (Timeout, APIConnectionError) as e:
            print(f"Attempt {attempt} transient error: {e}")
            if attempt == max_attempt:
                raise
        except APIStatusError as e:
            print(f"Attempt {attempt} status {e.status_code} error: {e}")
            if e.status_code in [400,401,403,404,422]:
                raise
            if attempt == max_attempt:
                raise
        wait_time = (2 ** (attempt - 1)) + random.uniform(0, 0.5)
        print(f"retrying in {wait_time:.2f} seconds...")
        time.sleep(wait_time)
            
