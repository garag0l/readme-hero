import subprocess
import sys
import tempfile
import unittest
import xml.dom.minidom as minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import readme_hero as H  # noqa: E402

T = H.THEMES["github-dark"]


class SpanCase(unittest.TestCase):
    def test_no_rule_plain(self):
        self.assertEqual(H.spans_for("just words", H.DEFAULT_RULES, T), [("just words", None)])

    def test_leading_severity_coloured(self):
        spans = H.spans_for("  high   ~/.aws/credentials", H.DEFAULT_RULES, T)
        self.assertEqual(spans[0], ("  ", None))
        self.assertEqual(spans[1], ("high", T["red"]))

    def test_inline_lowercase_not_coloured(self):
        spans = H.spans_for("a high-risk condition", H.DEFAULT_RULES, T)
        self.assertEqual(spans, [("a high-risk condition", None)])

    def test_uppercase_inline_coloured(self):
        spans = H.spans_for("3 tests: 2 OK, 1 FAIL", H.DEFAULT_RULES, T)
        cols = [c for _, c in spans if c]
        self.assertEqual(cols, [T["green"], T["red"]])

    def test_heading_line_whole(self):
        self.assertEqual(H.spans_for("AI agents:", H.DEFAULT_RULES, T), [("AI agents:", T["blue"])])

    def test_comment_line_muted(self):
        self.assertEqual(H.spans_for("# note", H.DEFAULT_RULES, T), [("# note", T["muted"])])

    def test_custom_rules_replace_defaults(self):
        rules = [H.parse_rule(r"\d+=magenta")]
        spans = H.spans_for("FAIL 42 OK", rules, T)
        self.assertEqual(spans, [("FAIL ", None), ("42", T["magenta"]), (" OK", None)])

    def test_whole_line_rule_and_hex(self):
        rules = [H.parse_rule("^>>=#123456:line")]
        self.assertEqual(H.spans_for(">> hi", rules, T), [(">> hi", "#123456")])

    def test_bad_rule(self):
        with self.assertRaises(ValueError):
            H.parse_rule("nocolour")
        with self.assertRaises(ValueError):
            H.colour_of("purple", T)

    def test_spans_reassemble_to_line(self):
        line = "  medium ~/.aws/config  210d  ERROR x OK y"
        self.assertEqual("".join(t for t, _ in H.spans_for(line, H.DEFAULT_RULES, T)), line)


class SvgCase(unittest.TestCase):
    def test_well_formed_with_quotes_and_angles(self):
        svg = H.build_svg('echo "<a & b>"', ["<a & b>", "x"], title='t "q"')
        minidom.parseString(svg)
        self.assertIn("&quot;", svg)
        self.assertIn("&lt;a &amp; b&gt;", svg)

    def test_finished_frame_is_base_state(self):
        svg = H.build_svg("cmd", ["one", "two"])
        self.assertIn('<text x="18.0" y="77.5"', svg)   # body text present un-animated
        self.assertIn("repeatCount=\"indefinite\"", svg)

    def test_width_tracks_longest_line(self):
        a = H.build_svg("c", ["short"])
        b = H.build_svg("c", ["a much longer line of output here"])
        wa = int(a.split('width="')[1].split('"')[0])
        wb = int(b.split('width="')[1].split('"')[0])
        self.assertGreater(wb, wa)

    def test_max_width_truncates(self):
        svg = H.build_svg("c", ["x" * 500], max_width=50)
        self.assertNotIn("x" * 51, svg)

    def test_every_theme_renders(self):
        for name in H.THEMES:
            minidom.parseString(H.build_svg("c", ["FAIL", "OK:"], theme_name=name))

    def test_deterministic(self):
        self.assertEqual(H.build_svg("c", ["a", "b"]), H.build_svg("c", ["a", "b"]))


class CleanCase(unittest.TestCase):
    def test_strips_ansi_tabs_blank_edges(self):
        lines = H.clean("\n\x1b[31mred\x1b[0m\tx\r\nlast\n\n\n")
        self.assertEqual(lines, ["red    x", "last"])


class CLICase(unittest.TestCase):
    def test_run_and_truncate(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "sub" / "demo.svg"
            cmd = [sys.executable, "-c", "print('\\n'.join(str(i) for i in range(50)))"]
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "readme_hero.py"), "--run",
                                " ".join(H.shlex.quote(c) for c in cmd), "-o", str(out), "--max-lines", "10"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            svg = out.read_text(encoding="utf-8")
            minidom.parseString(svg)
            self.assertIn("41 more lines", svg.replace(H.NBSP, " "))
            self.assertNotIn(">45<", svg)

    def test_from_transcript(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "demo.svg"
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "readme_hero.py"), "--from",
                                str(ROOT / "examples" / "transcript.txt"), "-o", str(out), "--theme", "dracula"],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            svg = out.read_text(encoding="utf-8")
            minidom.parseString(svg)
            self.assertIn("cred_audit.py", svg)
            self.assertIn(H.THEMES["dracula"]["bg"], svg)

    def test_empty_transcript(self):
        with tempfile.TemporaryDirectory() as d:
            t = Path(d) / "t.txt"
            t.write_text("\n\n")
            r = subprocess.run([sys.executable, str(ROOT / "scripts" / "readme_hero.py"), "--from", str(t), "-o", str(Path(d) / "o.svg")],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 2)


class WindowCase(unittest.TestCase):
    def test_no_window_drops_bar_and_title(self):
        full = H.build_svg("ls", ["a.txt"], title="files")
        bare = H.build_svg("ls", ["a.txt"], title="files", window=False)
        self.assertEqual(full.count("<circle"), 3)
        self.assertNotIn("<circle", bare)
        self.assertNotIn("files</text>", bare)
        height = [int(minidom.parseString(s).documentElement.getAttribute("viewBox").split()[3]) for s in (full, bare)]
        self.assertLess(height[1], height[0])


class LayoutCase(unittest.TestCase):
    def test_spaces_survive_in_uncoloured_text(self):
        svg = H.build_svg("ls", ["  text               x"])
        self.assertIn(H.NBSP * 15, svg)

    def test_command_clip_reaches_the_last_character(self):
        cmd = "python3 a.py --long-flag"
        svg = H.build_svg(cmd, ["ok"])
        clip = int(svg.split('<clipPath id="cmd"><rect x="0" y="0" width="')[1].split('"')[0])
        self.assertGreaterEqual(clip, H.PAD + H.CHAR_W * len("$ " + cmd))


if __name__ == "__main__":
    unittest.main()
