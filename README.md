# readme-hero

**The animated terminal at the top of every repo you wish yours looked like. One command, one SVG, no GIF, no JavaScript, no ffmpeg.**

[![CI](https://github.com/garag0l/readme-hero/actions/workflows/ci.yml/badge.svg)](https://github.com/garag0l/readme-hero/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Works with Claude Code](https://img.shields.io/badge/works%20with-Claude%20Code-d97757)](https://claude.com/claude-code)
[![GitHub stars](https://img.shields.io/github/stars/garag0l/readme-hero?style=flat)](https://github.com/garag0l/readme-hero/stargazers)

![readme-hero recording itself generating docs/demo.svg](docs/demo-self.svg)

That picture was made by the command in it. Here is what it made:

![a credential scanner's output, typed out and streamed in, with severities coloured](docs/demo.svg)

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
| [`docs/make_demo.py`](docs/make_demo.py) | Regenerates the two images above |
| [`tests/`](tests) | 20 unit tests |

## How it's tested

CI runs on Ubuntu and Windows, Python 3.11 and 3.13: colour rules (leading severities, inline uppercase, whole-line, capture groups, custom rules replacing defaults, spans reassemble to the original line), SVG output (well-formed with quotes and angle brackets in the command, finished frame present un-animated, width tracks the longest line, truncation, every theme, deterministic), transcript cleaning, and the CLI end to end with `--run`, `--from` and an empty transcript.

## Used on

[agent-cred-audit](https://github.com/garag0l/agent-cred-audit), [sincerely](https://github.com/garag0l/sincerely), [phish-triage](https://github.com/garag0l/phish-triage), [sigma-rule-writer](https://github.com/garag0l/sigma-rule-writer), [palette-kit](https://github.com/garag0l/palette-kit), [resume-tailor](https://github.com/garag0l/resume-tailor). Open a PR to add yours.

## License

MIT. Built by [Murat Bekgi](https://muratbekgi.com).
