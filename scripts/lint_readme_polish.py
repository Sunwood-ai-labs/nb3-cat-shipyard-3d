#!/usr/bin/env python3
"""Check the public README layout and local assets before publication."""
import argparse
from dataclasses import dataclass
from html import escape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import sys
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree


@dataclass(frozen=True)
class Image:
    source: str
    alt: str
    link: str | None
    row: int


class Readme(HTMLParser):
    def __init__(self):
        super().__init__()
        self.row = 0
        self.paragraph = None
        self.anchor = None
        self.images = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "p":
            self.paragraph = self.row
        row = self.paragraph if self.paragraph is not None else self.row
        if tag == "a":
            self.anchor = attrs.get("href")
            if self.anchor:
                self.links.append((self.anchor, row))
        if tag == "img" and attrs.get("src"):
            self.images.append(Image(attrs["src"], attrs.get("alt") or "", self.anchor, row))

    def handle_endtag(self, tag):
        if tag == "p":
            self.paragraph = None
        if tag == "a":
            self.anchor = None


def parse_readme(source):
    """Support HTML and inline Markdown used in rendered README sections."""
    source = re.sub(r"<!--.*?-->", "", source, flags=re.S)
    source = re.sub(r"(?ms)^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1[ 	]*(?:\n|$)", "\n", source)
    source = re.sub(r"`+[^`\n]+`+", "", source)
    target = r'<?([^\s<>)]+)>?(?:\s+["\'][^\n]+?["\'])?'
    image = r"!\[([^\]\n]*)\]\(" + target + r"\)"
    source = re.sub(
        r"\[" + image + r"\]\(" + target + r"\)",
        lambda m: f'<a href="{escape(m[3])}"><img src="{escape(m[2])}" alt="{escape(m[1])}"></a>',
        source,
    )
    source = re.sub(image, lambda m: f'<img src="{escape(m[2])}" alt="{escape(m[1])}">', source)
    source = re.sub(
        r"(?<!!)\[([^\]\n]+)\]\(" + target + r"\)",
        lambda m: f'<a href="{escape(m[2])}">{escape(m[1])}</a>',
        source,
    )

    parser = Readme()
    first_section = None
    for row, block in enumerate(re.split(r"\n[ 	]*\n", source)):
        if first_section is None and re.search(r"(?im)^ {0,3}## |<h2\b", block):
            first_section = row
        parser.row = row
        parser.feed(block)
        parser.feed("\n")
    parser.close()
    return parser, first_section if first_section is not None else parser.row + 1


def local_path(root, reference):
    parts = urlsplit(reference)
    if parts.scheme or parts.netloc or parts.query or parts.fragment:
        raise ValueError(f"expected a local repository path: {reference}")
    path = (root / unquote(parts.path)).resolve()
    if path == root or root not in path.parents:
        raise ValueError(f"path escapes the repository: {reference}")
    if not path.is_file():
        raise ValueError(f"missing file: {reference}")
    return path


def check_image(root, reference):
    path = local_path(root, reference)
    with path.open("rb") as stream:
        head = stream.read(24)
    suffix = path.suffix.lower()
    if suffix == ".png":
        valid = len(head) == 24 and head[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" and all(struct.unpack(">II", head[16:24]))
    elif suffix == ".svg":
        try:
            valid = ElementTree.parse(path).getroot().tag.rsplit("}", 1)[-1] == "svg"
        except ElementTree.ParseError:
            valid = False
    else:
        valid = (
            (suffix in {".jpg", ".jpeg"} and head.startswith(b"\xff\xd8\xff"))
            or (suffix == ".gif" and head.startswith((b"GIF87a", b"GIF89a")))
            or (suffix == ".webp" and head[:4] == b"RIFF" and head[8:12] == b"WEBP")
        )
    if not valid:
        raise ValueError(f"invalid or unsupported image: {reference}")


def https_url(value):
    if not isinstance(value, str):
        raise ValueError("expected an HTTPS URL")
    parts = urlsplit(value)
    if parts.scheme != "https" or not parts.hostname or parts.username:
        raise ValueError(f"expected an HTTPS URL: {value}")
    return value


def check_readme(root, name, header, badges, demo, names, demo_urls=()):
    rendered, first_section = parse_readme(local_path(root, name).read_text(encoding="utf-8-sig"))
    errors = []

    def image_for(source):
        images = [img for img in rendered.images if img.source.removeprefix("./") == source.removeprefix("./")]
        if len(images) != 1:
            errors.append(f"expected one visible image for {source}; found {len(images)}")
            return None
        if not images[0].alt.strip():
            errors.append(f"missing alt text for {source}")
        return images[0]

    cover = image_for(header)
    if cover and (cover.row >= first_section or rendered.images[0] != cover):
        errors.append(f"header {header} must be the first image above the first section")

    badge_rows = set()
    for badge in badges:
        img = image_for(badge["image"])
        if img:
            badge_rows.add(img.row)
            if img.link != badge["link"]:
                errors.append(f"badge {badge['image']} must link to {badge['link']}")
    if badge_rows and (len(badge_rows) != 1 or max(badge_rows) >= first_section or (cover and min(badge_rows) <= cover.row)):
        errors.append("badges must share one row after the header and above the first section")

    navigation = [*names] if len(names) > 1 else []
    if demo:
        navigation.append(demo["url"])
    navigation_rows = set()
    for destination in navigation:
        links = [row for link, row in rendered.links
                 if row < first_section and link.removeprefix("./") == destination]
        images = [img for img in rendered.images if img.row < first_section and img.link
                  and img.link.removeprefix("./") == destination]
        if len(links) != 1 or len(images) != 1 or not images[0].alt.strip():
            errors.append(f"expected one linked navigation badge above the first section for {destination}")
            continue
        img = images[0]
        if urlsplit(img.source).scheme:
            https_url(img.source)
        else:
            check_image(root, img.source)
        navigation_rows.add(img.row)

    if navigation_rows and (len(navigation_rows) != 1 or (badge_rows and min(navigation_rows) <= max(badge_rows))):
        errors.append("language and demo badges must share a separate row below the status badges")
    for row in navigation_rows:
        linked_images = [img.link for img in rendered.images if img.row == row and img.link and img.alt.strip()]
        row_links = [link for link, link_row in rendered.links if link_row == row]
        if sorted(linked_images) != sorted(row_links):
            errors.append("every link in the navigation badge row must use a badge image and alt text")

    if demo:
        if demo["url"] not in {link for link, _ in rendered.links}:
            errors.append(f"missing live demo link {demo['url']}")
        desktop = image_for(demo["desktop"])
        mobile = image_for(demo["mobile"])
        if desktop and mobile and (desktop.row >= mobile.row or desktop.row < first_section):
            errors.append("show the desktop screenshot and then the mobile screenshot in the README body")
        for other_url in demo_urls:
            if other_url == demo["url"]:
                continue
            if any(link == other_url and row < first_section for link, row in rendered.links):
                errors.append(f"top navigation must use the {demo['url']} demo link, not {other_url}")
    return [f"{name}: {message}" for message in errors]


def locale_spec(config, name):
    """Resolve one README's optional locale overrides over global defaults."""
    header = config["header"]
    demo = config.get("demo")
    locales = config.get("locales", {})
    override = locales.get(name, {})
    if "header" in override:
        header = override["header"]
    if "demo" in override:
        demo_override = override["demo"]
        if demo_override is None:
            demo = None
        else:
            demo = {**(demo or {}), **demo_override}
    return header, demo


def validate_demo(root, header, demo):
    if not isinstance(demo, dict) or any(key not in demo for key in ("url", "desktop", "mobile")):
        raise ValueError("demo URL and both screenshots are required")
    https_url(demo["url"])
    references = [local_path(root, demo[key]) for key in ("desktop", "mobile")]
    if len({local_path(root, header), *references}) != 3 or references[0].read_bytes() == references[1].read_bytes():
        raise ValueError("header, desktop screenshot, and mobile screenshot must use distinct assets")
    for key in ("desktop", "mobile"):
        check_image(root, demo[key])


def lint(root, require_demo):
    config = json.loads((root / ".readme-polish.json").read_text(encoding="utf-8-sig"))
    names = config.get("readmes", ["README.md", *(["README.ja.md"] if (root / "README.ja.md").is_file() else [])])
    if isinstance(names, str) or not names or "README.md" not in names or len(set(names)) != len(names):
        raise ValueError("readmes must list README.md and each localized README once")
    if (root / "README.ja.md").is_file() and "README.ja.md" not in names:
        raise ValueError("readmes excludes existing README.ja.md")
    locales = config.get("locales", {})
    if not isinstance(locales, dict):
        raise ValueError("locales must be an object keyed by README path")
    unknown_locales = set(locales) - set(names)
    if unknown_locales:
        raise ValueError(f"locales contains unlisted README(s): {', '.join(sorted(unknown_locales))}")
    for name, override in locales.items():
        if not isinstance(override, dict):
            raise ValueError(f"locale override for {name} must be an object")
        unknown_keys = set(override) - {"header", "demo"}
        if unknown_keys:
            raise ValueError(f"locale override for {name} has unsupported key(s): {', '.join(sorted(unknown_keys))}")
        if "demo" in override and override["demo"] is not None and not isinstance(override["demo"], dict):
            raise ValueError(f"locale demo override for {name} must be an object")

    header = config["header"]
    check_image(root, header)
    badges = config["badges"]
    if len(badges) < 2 or len({https_url(b["image"]) for b in badges}) != len(badges):
        raise ValueError("configure at least two distinct HTTPS badge images")
    for badge in badges:
        https_url(badge["link"])

    demo = config.get("demo")
    if require_demo and not demo:
        raise ValueError("demo URL and both screenshots are required (--require-demo)")
    if demo:
        validate_demo(root, header, demo)

    errors = []
    specs = {name: locale_spec(config, name) for name in names}
    demo_urls = [demo["url"] for _, demo in specs.values() if demo]
    used_assets = {}
    if locales and len(set(demo_urls)) != len(demo_urls):
        errors.append("localized READMEs must use distinct live demo URLs")
    for name, (readme_header, readme_demo) in specs.items():
        try:
            check_image(root, readme_header)
            if require_demo and not readme_demo:
                raise ValueError("demo URL and both screenshots are required (--require-demo)")
            if readme_demo:
                validate_demo(root, readme_header, readme_demo)
                if locales:
                    for asset in (readme_header, readme_demo["desktop"], readme_demo["mobile"]):
                        contents = local_path(root, asset).read_bytes()
                        if contents in used_assets:
                            errors.append(f"{name}: {asset} duplicates the locale asset in {used_assets[contents]}")
                        else:
                            used_assets[contents] = name
            errors.extend(check_readme(root, name, readme_header, badges, readme_demo, names, demo_urls))
        except (OSError, ValueError) as error:
            errors.append(f"{name}: {error}")
    return names, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", default=".", type=Path, help="repository root containing .readme-polish.json")
    parser.add_argument("--require-demo", action="store_true", help="require a live demo and desktop/mobile screenshots")
    args = parser.parse_args()
    try:
        names, errors = lint(args.repo.resolve(), args.require_demo)
    except (OSError, KeyError, ValueError, AttributeError, TypeError) as error:
        errors = [f"README polish configuration: {error}"]
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    print(f"README polish checks passed: {', '.join(names)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
