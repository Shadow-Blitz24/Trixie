"""Check the connection to Nemotron and time a text request and a photo request.

Run from the project folder:  python scripts/check_ai.py
It never prints your API key.
"""
import base64
import io
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dotenv import load_dotenv  # noqa: E402

load_dotenv()
from openai import OpenAI  # noqa: E402
from PIL import Image  # noqa: E402

from trixie.services.ai import BASE_URL, MODEL, VISION_MODEL  # noqa: E402

key = os.getenv("NVIDIA_API_KEY", "").strip()
print(f"Model:   {MODEL}\nPhotos:  {VISION_MODEL or 'off (set NVIDIA_VISION_MODEL in .env)'}\nServer:  {BASE_URL}\nKey set: {'yes, starts with ' + key[:6] if key else 'NO, add it to .env'}")
if not key:
    sys.exit(1)

client = OpenAI(api_key=key, base_url=BASE_URL, timeout=60, max_retries=0)
NO_THINK = {"top_k": 1, "chat_template_kwargs": {"enable_thinking": False}}

buf = io.BytesIO()
Image.new("RGB", (320, 400), (31, 42, 68)).save(buf, format="JPEG", quality=80)
img = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

tests = [
    ("Text, thinking off", [{"role": "user", "content": "Reply with the word OK."}], NO_THINK),
    ("Photo, thinking off", [{"role": "user", "content": [
        {"type": "text", "text": "What colour is this image? One word."},
        {"type": "image_url", "image_url": {"url": img}}]}], NO_THINK),
    ("Photo, default settings", [{"role": "user", "content": [
        {"type": "text", "text": "What colour is this image? One word."},
        {"type": "image_url", "image_url": {"url": img}}]}], None),
]
only = sys.argv[1:]  # e.g. "python scripts/check_ai.py stream" runs only the streaming test
for name, messages, extra in tests:
    if only and "all" not in only:
        continue
    start = time.time()
    try:
        r = client.chat.completions.create(model=MODEL, messages=messages, max_tokens=200, temperature=0.2,
                                           **({"extra_body": extra} if extra else {}))
        answer = (r.choices[0].message.content or "").strip().replace("\n", " ")[:80]
        print(f"\n{name}: OK in {time.time() - start:.1f}s -> {answer!r}")
    except Exception as e:
        print(f"\n{name}: FAILED after {time.time() - start:.1f}s -> {type(e).__name__}: {str(e)[:300]}")


# Photo sent as a stream (the answer arrives piece by piece), like NVIDIA's own example.
if not sys.argv[1:] or "stream" in sys.argv[1:] or "all" in sys.argv[1:]:
    start = time.time()
    first = None
    try:
        stream = client.chat.completions.create(
            model=MODEL, max_tokens=200, temperature=0.2, stream=True, extra_body=NO_THINK,
            messages=[{"role": "user", "content": [
                {"type": "text", "text": "What colour is this image? One word."},
                {"type": "image_url", "image_url": {"url": img}}]}])
        parts = []
        for chunk in stream:
            if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                first = first or time.time() - start
                parts.append(chunk.choices[0].delta.content)
        print(f"\nPhoto, streamed: OK in {time.time() - start:.1f}s (first words after {first or 0:.1f}s) -> {''.join(parts).strip()[:80]!r}")
    except Exception as e:
        print(f"\nPhoto, streamed: FAILED after {time.time() - start:.1f}s -> {type(e).__name__}: {str(e)[:300]}")


# The photo model Trixie now uses.
if VISION_MODEL and (not sys.argv[1:] or "vision" in sys.argv[1:] or "all" in sys.argv[1:]):
    for label, extra in [("thinking off", NO_THINK), ("default settings", None)]:
        start = time.time()
        try:
            r = client.chat.completions.create(
                model=VISION_MODEL, max_tokens=200, temperature=0.2, **({"extra_body": extra} if extra else {}),
                messages=[{"role": "user", "content": [
                    {"type": "image_url", "image_url": {"url": img}},
                    {"type": "text", "text": "What colour is this image? One word."}]}])
            answer = (r.choices[0].message.content or "").strip().replace("\n", " ")[:80]
            print(f"\nPhoto model ({label}): OK in {time.time() - start:.1f}s -> {answer!r}")
            break
        except Exception as e:
            print(f"\nPhoto model ({label}): FAILED after {time.time() - start:.1f}s -> {type(e).__name__}: {str(e)[:300]}")
