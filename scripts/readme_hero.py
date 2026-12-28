#!/usr/bin/env python3
"""readme-hero: an animated terminal SVG for your README, from a real command run.

The command types itself out, the output streams in, a cursor blinks, and it loops. The
un-animated state is the finished frame, so GitHub's image proxy, RSS readers and anything
that ignores SMIL still show the complete terminal. No JavaScript, no GIF, no external tool.
Standard library only.

    python3 readme_hero.py --run "python3 mytool.py --demo" -o docs/demo.svg
    python3 readme_hero.py --from transcript.txt -o docs/demo.svg      # first line is the command
    python3 readme_hero.py --run "pytest -q" --theme light --title "tests" --max-lines 30
    python3 readme_hero.py --run "./scan" --color "FAIL|ERROR=red" --color "OK|PASS=green" --color "^\\s+\\d+\\.=cyan"

Colour rules are regexes applied per line. Each match colours the matched span (or capture
group 1, if the regex has one); "regex=colour:line" colours the whole line. Named colours: red, green, yellow, blue,
cyan, magenta, muted, or any #hex.
"""
from __future__ import annotations

import argparse
import re
import shlex
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

THEMES = {
    "github-dark": {"fg": "#e6edf3", "muted": "#8b949e", "bg": "#0d1117", "bar": "#161b22",
                    "red": "#ff7b72", "green": "#56d364", "yellow": "#e3b341", "blue": "#79c0ff", "cyan": "#76e3ea", "magenta": "#d2a8ff"},
    "light": {"fg": "#1f2328", "muted": "#656d76", "bg": "#ffffff", "bar": "#f6f8fa",
              "red": "#cf222e", "green": "#1a7f37", "yellow": "#9a6700", "blue": "#0969da", "cyan": "#1b7c83", "magenta": "#8250df"},
    "dracula": {"fg": "#f8f8f2", "muted": "#6272a4", "bg": "#282a36", "bar": "#21222c",
                "red": "#ff5555", "green": "#50fa7b", "yellow": "#f1fa8c", "blue": "#8be9fd", "cyan": "#8be9fd", "magenta": "#ff79c6"},
    "solarized": {"fg": "#93a1a1", "muted": "#586e75", "bg": "#002b36", "bar": "#073642",
                  "red": "#dc322f", "green": "#859900", "yellow": "#b58900", "blue": "#268bd2", "cyan": "#2aa198", "magenta": "#d33682"},
}
CHAR_W, LINE_H, PAD, FONT, TOP = 8.1, 20, 18, 13.5, 44
ANSI = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
DEFAULT_RULES = [
    (r"^#.*$", "muted", True),
    (r"^(\S[^:]{0,60}):$", "blue", True),
    (r"^\s*(FAIL(?:ED|URE)?|ERROR|CRITICAL|HIGH|high|error|fail|critical)\b", "red", False),
    (r"\b(FAIL(?:ED|URE)?|ERROR|CRITICAL)\b", "red", False),
    (r"^\s*(OK|PASS(?:ED)?|SUCCESS|ok|pass(?:ed)?|done|clean)\b", "green", False),
    (r"\b(OK|PASS(?:ED)?|SUCCESS)\b", "green", False),
    (r"^\s*(WARN(?:ING)?|MEDIUM|medium|warn(?:ing)?|low|info)\b", "yellow", False),
    (r"\b(WARN(?:ING)?|MEDIUM)\b", "yellow", False),
]


def parse_rule(spec: str) -> tuple[str, str, bool]:
    if "=" not in spec:
        raise ValueError(f"colour rule needs regex=colour: {spec}")
    rx, col = spec.rsplit("=", 1)
    whole = col.endswith(":line")
    col = col[:-5] if whole else col
    re.compile(rx)
    return rx, col, whole


def colour_of(name: str, theme: dict) -> str:
    if name.startswith("#"):
        return name
    if name not in theme:
        raise ValueError(f"unknown colour {name}; use red, green, yellow, blue, cyan, magenta, muted or #hex")
    return theme[name]


def spans_for(line: str, rules: list[tuple[str, str, bool]], theme: dict) -> list[tuple[str, str | None]]:
    """Apply rules left to right: whole-line rules win; otherwise colour each non-overlapping match."""
    for rx, col, whole in rules:
        if whole and re.search(rx, line):
            return [(line, colour_of(col, theme))]
    marks: list[tuple[int, int, str]] = []
    for rx, col, whole in rules:
        if whole:
            continue
        for m in re.finditer(rx, line):
            a, b = m.span(1) if m.lastindex else m.span()  # a capture group names the span to colour
            if b == a or any(x < b and a < y for x, y, _ in marks):
                continue
            marks.append((a, b, colour_of(col, theme)))
    if not marks:
        return [(line, None)]
    marks.sort()
    out, i = [], 0
    for a, b, c in marks:
        if a > i:
            out.append((line[i:a], None))
        out.append((line[a:b], c))
        i = b
    if i < len(line):
        out.append((line[i:], None))
    return out


SPACE, NBSP = " ", "\u00a0"  # browsers collapse plain spaces in SVG text, and xml:space is no longer honoured everywhere


def build_svg(command: str, lines: list[str], theme_name: str = "github-dark", title: str | None = None,
              rules: list[tuple[str, str, bool]] | None = None, cycle: float = 9.0, max_width: int = 110,
              prompt: str = "$ ", aria: str | None = None, window: bool = True) -> str:
    top = TOP if window else PAD // 2
    theme = THEMES[theme_name]
    rules = DEFAULT_RULES if rules is None else rules
    body = [spans_for(ln[:max_width], rules, theme) for ln in lines]
    cmd_text = prompt + command
    longest = max([len(cmd_text)] + [sum(len(t) for t, _ in s) for s in body])
    width = int(PAD * 2 + CHAR_W * longest)
    height = top + LINE_H * (1 + len(body)) + PAD
    cmd_w = PAD + int(CHAR_W * len(cmd_text)) + 6
    body_top = top + LINE_H
    body_h = LINE_H * len(body) + PAD
    type_end, stream_end, hold_end = 1.6 / cycle, min(0.6, (1.6 + 0.06 * len(body) + 1.0) / cycle), (cycle - 0.6) / cycle
    fg, muted, bg, bar = theme["fg"], theme["muted"], theme["bg"], theme["bar"]
    aria = aria or f"Terminal recording: {command}"

    def text(spans, x, y, bold=False):
        parts, cx = [], x
        weight = ' font-weight="bold"' if bold else ""
        for t, col in spans:
            if t:
                parts.append(f'<text x="{cx:.1f}" y="{y}" fill="{col or fg}"{weight}>{escape(t).replace(SPACE, NBSP)}</text>')
                cx += len(t) * CHAR_W
        return parts

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" role="img" aria-label="{escape(aria, {chr(34): "&quot;"})}">',
        "<defs>",
        f'<clipPath id="cmd"><rect x="0" y="0" width="{cmd_w}" height="{top + LINE_H}">'
        f'<animate attributeName="width" values="0;{cmd_w};{cmd_w};{cmd_w};0" keyTimes="0;{type_end:.3f};{hold_end:.3f};0.995;1" dur="{cycle}s" repeatCount="indefinite"/></rect></clipPath>',
        f'<clipPath id="body"><rect x="0" y="{body_top}" width="{width}" height="{body_h}">'
        f'<animate attributeName="height" values="0;0;{body_h};{body_h};0" keyTimes="0;{type_end:.3f};{stream_end:.3f};{hold_end:.3f};1" dur="{cycle}s" repeatCount="indefinite"/></rect></clipPath>',
        "</defs>",
        f'<rect width="100%" height="100%" rx="10" fill="{bg}"/>',
        *([f'<rect width="100%" height="32" rx="10" fill="{bar}"/><rect y="20" width="100%" height="12" fill="{bar}"/>',
           '<circle cx="20" cy="16" r="6" fill="#ff5f56"/><circle cx="40" cy="16" r="6" fill="#ffbd2e"/><circle cx="60" cy="16" r="6" fill="#27c93f"/>'] if window else []),
    ]
    if title and window:
        out.append(f'<text x="{width / 2:.0f}" y="21" text-anchor="middle" font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,monospace" font-size="12" fill="{muted}">{escape(title)}</text>')
    out.append(f'<g font-family="ui-monospace,SFMono-Regular,Menlo,Consolas,\'Liberation Mono\',monospace" font-size="{FONT}" xml:space="preserve">')
    out.append('<g clip-path="url(#cmd)">')
    out += text([(prompt, muted), (command, None)], PAD, top + FONT, bold=True)
    out.append("</g>")
    cur_x = PAD + int(CHAR_W * len(cmd_text)) + 2
    out.append(f'<rect x="{cur_x}" y="{top + 4}" width="8" height="15" fill="{fg}"><animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="1s" repeatCount="indefinite"/></rect>')
    out.append('<g clip-path="url(#body)">')
    for i, spans in enumerate(body):
        out += text(spans, PAD, body_top + LINE_H * i + FONT)
    out.append("</g></g></svg>")
    return "\n".join(out) + "\n"


def capture(command: str, cwd: str | None, timeout: int) -> list[str]:
    r = subprocess.run(shlex.split(command), capture_output=True, text=True, cwd=cwd, timeout=timeout,
                       env=None, errors="replace")
    text = r.stdout + (("\n" + r.stderr) if r.stderr.strip() else "")
    return clean(text)


def clean(text: str) -> list[str]:
    lines = ANSI.sub("", text).replace("\r\n", "\n").replace("\t", "    ").split("\n")
    while lines and not lines[-1].strip():
        lines.pop()
    while lines and not lines[0].strip():
        lines.pop(0)
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Animated terminal SVG for a README, from a real run.")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--run", help="command to run and record (quoted)")
    src.add_argument("--from", dest="transcript", help="transcript file; first line is the command, the rest is output")
    ap.add_argument("-o", "--out", default="docs/demo.svg")
    ap.add_argument("--title", default=None, help="text in the title bar")
    ap.add_argument("--no-window", action="store_true", help="leave out the title bar and its three dots")
    ap.add_argument("--theme", default="github-dark", choices=sorted(THEMES))
    ap.add_argument("--color", action="append", default=None, metavar="REGEX=COLOUR[:line]", help="colour rule; repeatable; replaces the defaults")
    ap.add_argument("--max-lines", type=int, default=40, help="truncate output after this many lines (default 40)")
    ap.add_argument("--max-width", type=int, default=110, help="truncate lines at this many characters")
    ap.add_argument("--cycle", type=float, default=None, help="loop length in seconds (default: fits the output)")
    ap.add_argument("--prompt", default="$ ")
    ap.add_argument("--cwd", default=None, help="working directory for --run")
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--aria", default=None, help="alt text; default names the command")
    args = ap.parse_args(argv)

    if args.run:
        command, lines = args.run, capture(args.run, args.cwd, args.timeout)
    else:
        raw = Path(args.transcript).read_text(encoding="utf-8", errors="replace")
        all_lines = clean(raw)
        if not all_lines:
            print("empty transcript", file=sys.stderr)
            return 2
        command, lines = all_lines[0].lstrip("$ ").rstrip(), all_lines[1:]
    if len(lines) > args.max_lines:
        lines = lines[: args.max_lines - 1] + [f"... {len(lines) - args.max_lines + 1} more lines"]
    rules = [parse_rule(s) for s in args.color] if args.color else None
    cycle = args.cycle or round(min(16.0, 5.0 + 0.15 * len(lines)), 1)
    svg = build_svg(command, lines, args.theme, args.title, rules, cycle, args.max_width, args.prompt, args.aria, not args.no_window)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(svg, encoding="utf-8")
    w = int(svg.split('width="')[1].split('"')[0]) if 'width="' in svg else 0
    print(f"wrote {out} ({len(lines)} lines, {w}px wide, {cycle}s loop)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
