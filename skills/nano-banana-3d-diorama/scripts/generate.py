"""Generate or transform an image with Gemini Nano Banana 3.

Examples:
  python generate.py --prompt-file prompts/1-image.md --out color.png --dry-run
  python generate.py --mode depth --ref color.png --prompt-file prompts/2-depth.md --out depth.png

Set GEMINI_API_KEY in the environment. Requests are billed by Google. This
script does not retry failed requests and never prints the API key or image data.
"""

import argparse
import base64
import json
import mimetypes
import os
import re
import urllib.error
import urllib.request
from pathlib import Path


BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
DEFAULT_MODEL = "gemini-nano-banana-3"
MODES = ("generate", "depth", "normals", "layers")
SIZES = ("1K", "2K", "4K", "8K")


def read_prompt(args):
    if args.prompt is not None:
        return args.prompt.strip()
    if args.prompt_file:
        content = Path(args.prompt_file).read_text(encoding="utf-8")
        match = re.search(r"```(?:text)?\s*\n(.*?)\n```", content, re.DOTALL)
        return (match.group(1) if match else content).strip()
    return ""


def image_part(path):
    image_path = Path(path)
    mime_type = mimetypes.guess_type(image_path.name)[0] or "image/png"
    data = base64.b64encode(image_path.read_bytes()).decode("ascii")
    return {"mime_type": mime_type, "data": data}


def build_interaction(args, prompt):
    parts = []
    for path in args.ref:
        item = {"type": "image", **image_part(path)}
        parts.append(item)
    parts.append({"type": "text", "text": prompt})
    return {
        "model": args.model,
        "input": parts,
        "generation_config": {
            "thinking_level": "high",
        },
        "response_format": {
            "type": "image",
            "mime_type": "image/png",
            "image_size": args.size,
            "aspect_ratio": args.aspect,
        },
    }


def build_generate_content(args, prompt):
    parts = [{"text": prompt}]
    for path in args.ref:
        item = image_part(path)
        parts.append({"inline_data": item})
    return {
        "contents": [{"parts": parts}],
        "generationConfig": {
            "responseModalities": ["IMAGE"],
            "imageConfig": {
                "aspectRatio": args.aspect,
                "imageSize": args.size,
            },
        },
    }


def request_json(url, key, body, extra_headers=None):
    headers = {
        "x-goog-api-key": key,
        "Content-Type": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", "replace")[:600]
        raise SystemExit(f"HTTP {error.code}: {detail}") from None
    except urllib.error.URLError as error:
        raise SystemExit(f"request failed: {error.reason}") from None


def response_images(result, mode):
    if mode == "generate":
        for candidate in result.get("candidates", []):
            for part in candidate.get("content", {}).get("parts", []):
                data = part.get("inlineData") or part.get("inline_data")
                if data and data.get("data") and not part.get("thought"):
                    yield data["data"]
        return

    for step in result.get("steps", []):
        if step.get("type") != "model_output":
            continue
        for content in step.get("content", []):
            if content.get("type") == "image" and content.get("data"):
                yield content["data"]


def image_extension(raw):
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if raw.startswith(b"\xff\xd8"):
        return ".jpg"
    raise SystemExit("API returned an image with an unsupported file format")


def save_images(images, out_path, mode):
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    for index, encoded in enumerate(images):
        raw = base64.b64decode(encoded, validate=True)
        suffix = image_extension(raw)
        if mode == "layers":
            target = out_path.with_name(f"{out_path.stem}_layer_{index}{suffix}")
        else:
            target = out_path.with_suffix(suffix)
        target.write_bytes(raw)
        count += 1
        print(f"saved image {index + 1}: {target} ({len(raw)} bytes)")
    if count == 0:
        raise SystemExit("no image returned; no output file was written")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=MODES, default="generate")
    prompt_group = parser.add_mutually_exclusive_group()
    prompt_group.add_argument("--prompt")
    prompt_group.add_argument("--prompt-file")
    parser.add_argument("--ref", action="append", default=[], help="reference image; repeatable")
    parser.add_argument("--out", required=True, help="output image path or layer filename base")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--aspect", default="16:9")
    parser.add_argument("--size", choices=SIZES, default="2K")
    parser.add_argument("--dry-run", action="store_true", help="validate and summarize without sending")
    args = parser.parse_args()

    prompt = read_prompt(args)
    if not prompt:
        parser.error("--prompt or --prompt-file must contain a prompt")
    if args.mode in ("depth", "normals", "layers") and len(args.ref) != 1:
        parser.error(f"--mode {args.mode} needs exactly one --ref")
    for path in args.ref:
        if not Path(path).is_file():
            parser.error(f"reference image not found: {path}")

    key = os.environ.get("GEMINI_API_KEY", "")
    if args.dry_run:
        route = "generateContent" if args.mode == "generate" else "interactions"
        print(
            f"mode={args.mode} model={args.model} route={route} size={args.size} "
            f"aspect={args.aspect} refs={len(args.ref)} prompt_chars={len(prompt)} "
            f"key={'present' if key else 'missing'} (nothing sent)"
        )
        return
    if not key:
        raise SystemExit("GEMINI_API_KEY is not set")

    if args.mode == "generate":
        result = request_json(
            f"{BASE_URL}/models/{args.model}:generateContent",
            key,
            build_generate_content(args, prompt),
        )
    else:
        result = request_json(
            f"{BASE_URL}/interactions",
            key,
            build_interaction(args, prompt),
            {"Api-Revision": "2026-05-20"},
        )
    save_images(response_images(result, args.mode), args.out, args.mode)


if __name__ == "__main__":
    main()
