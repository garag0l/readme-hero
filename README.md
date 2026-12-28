# readme-hero

An animated terminal for your README, made from a real run of your command. One SVG. No GIF, no JavaScript, no screen recorder.

[![CI](https://github.com/garag0l/readme-hero/actions/workflows/ci.yml/badge.svg)](https://github.com/garag0l/readme-hero/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

<img src="docs/demo.svg" alt="A command types itself out and prints a color palette, each hex code in its own color" width="600">

```bash
npx skills add garag0l/readme-hero
```

That adds it to Claude Code and other coding agents as a skill. [Other ways to install](#install)

## Why this exists

A README with the tool visibly running gets read. The usual ways to get that picture all cost something: a GIF is blurry, heavy and needs a screen recorder; asciinema needs its player; a screenshot is static and goes stale. An SVG with SMIL animation is none of those. GitHub renders it inline, it is a few kilobytes, it is crisp at any width, and in a renderer that ignores animation (an RSS reader, an image proxy, a PDF export) it shows the complete finished terminal rather than a blank box, because the un-animated state is the last frame.

The catch is that writing one by hand is fiddly. This writes it for you from a real run.

## Install

```bash
git clone https://github.com/garag0l/readme-hero.git            # anywhere, to use the script
git clone https://github.com/garag0l/readme-hero.git ~/.claude/skills/readme-hero   # as a Claude skill
```

Python 3.11+, nothing to pip install.

## Usage

```bash
python3 readme-hero/scripts/readme_hero.py --run "python3 mytool.py examples/sample" -o docs/demo.svg
```

Then in the README:

```markdown
![mytool scanning the sample project](docs/demo.svg)
```

More:

```bash
--from transcript.txt            # paste a transcript instead of running; first line is the command
--title "mytool 2.1"             # title-bar text
--no-window                      # leave out the title bar and its three dots
--theme light                    # github-dark (default), light, dracula, solarized
--max-lines 30 --max-width 100   # truncation; default 40 lines, 110 characters
--cycle 12                       # loop length in seconds; default fits the output
--color "^\s*(CRIT|HIGH)\b=red" --color "^\[\+\].*=green:line"   # your own colour rules
```

Default rules colour severity words at the start of a line (`high`, `FAIL`, `ERROR` red; `OK`, `PASS`, `done` green; `medium`, `WARN` yellow), uppercase status words anywhere, `Heading:` lines blue and `# comment` lines muted. Your own rules replace them; a capture group picks the span, `:line` colours the whole line, any `#hex` works.

Python 3.11+, standard library only. ANSI codes are stripped, tabs expanded, stderr appended if the command wrote any.

## As a Claude skill

Clone it into `~/.claude/skills/readme-hero` and Claude will reach for it whenever it writes a README for a command-line tool, or when you ask for "a demo for the README". `SKILL.md` carries the judgement calls: which command to record, how much to colour, where the image goes, and the rule that the frame is a real run, not a mockup.

## What's inside

| File | Purpose |
|---|---|
| [`scripts/readme_hero.py`](scripts/readme_hero.py) | The generator |
| [`SKILL.md`](SKILL.md) | How to pick the command, colour it, and place it |
| [`examples/transcript.txt`](examples/transcript.txt) | A transcript to try `--from` on |
| [`tests/`](tests) | 23 unit tests |

## How it's tested

CI runs on Ubuntu and Windows, Python 3.11 and 3.13: colour rules (leading severities, inline uppercase, whole-line, capture groups, custom rules replacing defaults, spans reassemble to the original line), SVG output (well-formed with quotes and angle brackets in the command, finished frame present un-animated, width tracks the longest line, truncation, every theme, deterministic), transcript cleaning, and the CLI end to end with `--run`, `--from` and an empty transcript.

## More from Murat Bekgi

- [squeegee](https://github.com/garag0l/squeegee): before and after images for a README
- [palette-kit](https://github.com/garag0l/palette-kit): color palettes with contrast checks
- [sincerely](https://github.com/garag0l/sincerely): does this sound like AI?

I'm a penetration tester and write about security at [muratbekgi.com](https://muratbekgi.com).

## License

MIT. Built by [Murat Bekgi](https://muratbekgi.com).
