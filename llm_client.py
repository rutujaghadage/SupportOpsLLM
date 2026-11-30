
import os
from pathlib import Path
from openai import OpenAI
import tiktoken
from dotenv import load_dotenv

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