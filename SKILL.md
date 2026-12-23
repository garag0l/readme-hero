---
name: readme-hero
description: "Give a repository README the animated terminal hero that professional repos have: the command types itself out, the real output streams in, a cursor blinks, and it loops, as one dependency-free SVG that GitHub renders inline and that degrades to a complete static frame anywhere SMIL is ignored. Bundles a standard-library generator that records a real command run (or a pasted transcript), colours severities and headings, truncates long output, and offers four themes. Use whenever someone asks for a README demo, a GIF of their CLI, a terminal screenshot, 'make the README look professional', 'show what the tool does at the top of the repo', or when you are writing a README for any command-line tool and have no picture for it. No ffmpeg, no asciinema, no JavaScript."
---

# README hero

A README with a moving picture of the tool running gets read; one with a wall of text under the title gets skimmed. The picture should be the real tool producing real output, not a mockup. This skill makes that picture as an SVG: small, crisp at any width, animated on GitHub without JavaScript, and still a complete still frame in an RSS reader or an image proxy.

## 1. Pick the command that shows the point

One command, the one a new user would run first, whose output tells the story in under 40 lines. A test suite passing, a scan finding things, a build finishing. If the default output is quiet, use the tool's own verbose or demo flag. If it needs input, prefer a fixture that ships in the repo so the picture stays reproducible.

## 2. Record it

```bash
python3 scripts/readme_hero.py --run "python3 mytool.py examples/sample.txt" -o docs/demo.svg
```

The command runs for real and its stdout (and stderr, if any) becomes the frame. ANSI colour codes are stripped, tabs expanded, blank edges trimmed. Output longer than `--max-lines` (default 40) is cut with a "... N more lines" line; lines longer than `--max-width` (110 characters) are truncated.

When the tool cannot run where you are, or the output needs a hand-edit (a real path replaced with `~/`), paste a transcript instead:

```bash
python3 scripts/readme_hero.py --from transcript.txt -o docs/demo.svg   # first line is the command
```

Options worth knowing: `--title` puts text in the title bar; `--theme github-dark|light|dracula|solarized`; `--cycle 12` sets the loop length (default fits the output); `--prompt "❯ "` changes the prompt; `--aria` sets the alt text (default names the command).

## 3. Colour what matters, and only that

Default rules colour severity words at the start of a line (`high`, `FAIL`, `ERROR` red; `OK`, `PASS`, `done` green; `medium`, `WARN` yellow), uppercase status words anywhere, `Heading:` lines blue and `# comment` lines muted. For a tool with its own vocabulary, pass your own rules; they replace the defaults:

```bash
python3 scripts/readme_hero.py --run "./scan" \
  --color "^\s*(CRIT|HIGH)\b=red" --color "^\s*LOW\b=yellow" --color "^\[\+\].*=green:line" --color "\bCVE-\d{4}-\d+\b=cyan"
```

A capture group names the span to colour; `:line` colours the whole line. Keep it to three or four colours. The output should look like a terminal, not a Christmas tree.

## 4. Put it in the README

Right under the title and the one-sentence hook, before the badges or just after them:

```markdown
![mytool scanning the example project and finding two high findings](docs/demo.svg)
```

Write the alt text as a sentence about what the picture shows. Commit the SVG; do not regenerate it in CI unless the output is deterministic, or every build produces a diff.

Check it once in the GitHub preview. If the frame is wider than the README column it will scale down and the type gets small; cut lines with `--max-width` or shorten the command rather than shrinking the font.

## 5. Keep it honest

The frame is a recording of a real run. Do not edit numbers into it that the tool did not produce. If a transcript was hand-trimmed, trim lines, not results.
