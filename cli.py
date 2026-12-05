import argparse, time
from llm_client import load_prompt_version, client

parser = argparse.ArgumentParser()
parser.add_argument("--ticket", required=True)
parser.add_argument("--version", default="v4")
parser.add_argument("--docs", default="No docs retrieved yet.")
args = parser.parse_args()

cfg = load_prompt_version(args.version)
user_text = cfg["user_template"].format(ticket=args.ticket, docs=args.docs)

start = time.time()
stream = client.chat.completions.create(
    model=cfg["model"],
    messages=[
        {"role": "system", "content": cfg["system_prompt"]},
        {"role": "user", "content": user_text},
    ],
    temperature=cfg["temperature"],
    stream=True,
    stream_options={"include_usage": True},
)

full_text = ""
usage = None
for chunk in stream:
    if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
        delta = chunk.choices[0].delta.content
        print(delta, end="", flush=True)
        full_text += delta
    if chunk.usage:
        usage = chunk.usage
latency = time.time() - start

if usage:
    cost = (usage.prompt_tokens * 0.15 + usage.completion_tokens * 0.60) / 1_000_000
    print(f"prompt_version={cfg['version']} temp={cfg['temperature']} tokens={usage.total_tokens} latency={latency:.2f}s cost=${cost:.6f}")
else:
    print(f"prompt_version={cfg['version']} latency={latency:.2f}s usage missing")