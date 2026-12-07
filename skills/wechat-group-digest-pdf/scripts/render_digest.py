#!/usr/bin/env python3
import argparse
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit


STYLES = """
@page { size: A4; margin: 17mm 16mm 16mm; }
* { box-sizing: border-box; }
body {
  margin: 0 auto; max-width: 180mm; background: white; color: #21312e;
  font: 11pt/1.65 'Microsoft YaHei', 'PingFang SC', 'Noto Sans CJK SC',
    system-ui, sans-serif;
  overflow-wrap: anywhere;
}
header { padding-bottom: 12pt; border-bottom: 1.5pt solid #13746a; }
h1, h2, h3 { line-height: 1.35; break-after: avoid; }
h1 { margin: 0 0 7pt; font-size: 23pt; }
h2 { margin: 17pt 0 7pt; font-size: 14pt; color: #116658; }
h3 { margin: 10pt 0 2pt; font-size: 11.5pt; }
p { margin: 0; white-space: pre-line; orphans: 2; widows: 2; }
.meta { margin-bottom: 1pt; color: #52615e; font-size: 10pt; }
.overview { margin-top: 13pt; }
.links { margin: 3pt 0 0; padding-left: 1.4em; }
a { color: #0b6054; text-decoration: underline; }
@media screen { body { padding: 22px 18px; } }
"""


def field(record: dict, name: str) -> str:
    value = record.get(name)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"'{name}' must be nonempty text.")
    return value.strip()


def records(value: object, name: str) -> list[dict]:
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError(f"'{name}' must be an array of objects.")
    return value


def render_link(link: dict) -> str:
    url = field(link, "url")
    target = urlsplit(url)
    if target.scheme not in {"http", "https"} or not target.hostname or target.username is not None:
        raise ValueError("Resource links must be HTTP(S) URLs without credentials.")
    return f'<li><a href="{html.escape(url)}">{html.escape(field(link, "label"))}</a></li>'


def render_section(section: dict) -> str:
    heading = html.escape(field(section, "heading"))
    items = []
    for item in records(section.get("items"), "items"):
        title = html.escape(field(item, "title"))
        body = html.escape(field(item, "body"))
        links = "".join(render_link(link) for link in records(item.get("links", []), "links"))
        link_list = f'<ul class="links">{links}</ul>' if links else ""
        items.append(f"<article><h3>{title}</h3><p>{body}</p>{link_list}</article>")
    if not items:
        raise ValueError("Each section must contain at least one item.")
    return f"<section><h2>{heading}</h2>{''.join(items)}</section>"


def render_html(data: object) -> str:
    if not isinstance(data, dict):
        raise ValueError("The digest must be a JSON object.")
    title = html.escape(field(data, "title"))
    group = html.escape(field(data, "group"))
    period = html.escape(field(data, "period"))
    overview = data.get("overview", "")
    if not isinstance(overview, str):
        raise ValueError("'overview' must be text.")
    overview = f'<p class="overview">{html.escape(overview.strip())}</p>' if overview.strip() else ""
    sections = "".join(render_section(section) for section in records(data.get("sections"), "sections"))
    if not overview and not sections:
        raise ValueError("An empty digest needs a short explanation in 'overview'.")
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{title}</title><style>{STYLES}</style></head>
<body><header><h1>{title}</h1><p class="meta">{group}</p><p class="meta">{period}</p></header>
<main>{overview}{sections}</main></body></html>
"""


def find_browser(explicit: str | None) -> str:
    if explicit:
        browser = Path(explicit).expanduser().resolve()
        if browser.is_file():
            return str(browser)
        raise ValueError("The path passed to --browser does not point to a file.")

    for name in ("msedge", "microsoft-edge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        if executable := shutil.which(name):
            return executable

    windows_browsers = (
        "Microsoft/Edge/Application/msedge.exe",
        "Google/Chrome/Application/chrome.exe",
        "Chromium/Application/chrome.exe",
    )
    for root_name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if root := os.environ.get(root_name):
            for relative in windows_browsers:
                candidate = Path(root) / relative
                if candidate.is_file():
                    return str(candidate)

    for root in (Path("/Applications"), Path.home() / "Applications"):
        for app in ("Microsoft Edge", "Google Chrome", "Chromium"):
            candidate = root / f"{app}.app" / "Contents" / "MacOS" / app
            if candidate.is_file():
                return str(candidate)
    raise ValueError("Edge, Chrome or Chromium is required for PDF. Use --browser or output .html.")


def print_pdf(browser: str, source: Path, result: Path) -> None:
    profile = source.parent / "profile"
    args = [
        browser,
        "--headless=new",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-background-networking",
        "--disable-sync",
        "--disable-extensions",
        "--no-pdf-header-footer",
        f"--user-data-dir={profile}",
        f"--print-to-pdf={result}",
        source.as_uri(),
    ]
    subprocess.run(args, check=True, capture_output=True, timeout=45)


def render_pdf(data: dict, source: Path, result: Path, browser: str | None) -> None:
    if not browser:
        try:
            from render_reportlab import FontUnavailable, render_pdf as render_local_pdf
        except ModuleNotFoundError as error:
            if error.name != "reportlab":
                raise
        else:
            try:
                render_local_pdf(data, result)
                return
            except FontUnavailable:
                pass
    print_pdf(find_browser(browser), source, result)


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a group-chat digest JSON to PDF or HTML.")
    parser.add_argument("input", type=Path, help="UTF-8 digest JSON")
    parser.add_argument("output", type=Path, help="Destination ending in .pdf or .html")
    parser.add_argument("--browser", help="Path to an Edge, Chrome or Chromium executable")
    args = parser.parse_args()
    output = args.output.resolve()
    extension = output.suffix.lower()
    if extension not in {".pdf", ".html"} or output == args.input.resolve():
        parser.error("Choose a different output file ending in .pdf or .html.")

    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        page = render_html(data)
        output.parent.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(prefix=".digest-", dir=output.parent, ignore_cleanup_errors=True) as temp:
            source = Path(temp) / "digest.html"
            source.write_text(page, encoding="utf-8")
            result = source
            if extension == ".pdf":
                result = source.with_suffix(".pdf")
                render_pdf(data, source, result, args.browser)
                with result.open("rb") as file:
                    if file.read(5) != b"%PDF-":
                        raise ValueError("The renderer did not produce a valid PDF header.")
            result.replace(output)
    except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
        parser.exit(1, "Could not print the digest. Try a different browser or output .html.\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"Could not render the digest: {error}\n")

    print(output)


if __name__ == "__main__":
    main()
