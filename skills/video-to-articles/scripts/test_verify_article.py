#!/usr/bin/env python3
"""Comprehensive pytest suite for verify_article.py."""

import sys
import os
import re
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import verify_article
from verify_article import (
    main, _has_cjk, _norm, is_scaffold, payload_zones,
    EM, CAMERA, GREET_RE, MARKER_RE, FIGURE_RE, PATH_RE,
)

SEP = "-" * 25        # payload zone opener (20+ dashes)
END = "=" * 25        # payload zone closer (20+ equals)

# ── helpers ──────────────────────────────────────────────────────────────────

def _weight(ch: str) -> int:
    o = ord(ch)
    if o > 0xFFFF:
        return 2
    if (0x1100 <= o <= 0x11FF or 0x2E80 <= o <= 0x303E
            or 0x3041 <= o <= 0x33FF or 0x3400 <= o <= 0x4DBF
            or 0x4E00 <= o <= 0x9FFF or 0xA000 <= o <= 0xA4CF
            or 0xAC00 <= o <= 0xD7A3 or 0xF900 <= o <= 0xFAFF
            or 0xFE30 <= o <= 0xFE4F or 0xFF00 <= o <= 0xFF60
            or 0xFFE0 <= o <= 0xFFE6):
        return 2
    return 1


def run_verify(path: Path, *args) -> tuple[int, str]:
    from io import StringIO
    old_argv = sys.argv
    old_out = sys.stdout
    try:
        sys.argv = ["verify_article.py", str(path)] + list(args)
        buf = StringIO()
        sys.stdout = buf
        rc = main()
        return rc, buf.getvalue()
    finally:
        sys.argv = old_argv
        sys.stdout = old_out


def write(path: Path, content: str) -> Path:
    path.write_text(content, encoding="utf-8")
    return path


_BODY = (
    "This is a sufficiently long article paragraph that exists solely to exercise "
    "the HTML twin parity code path because short lines are intentionally skipped "
    "when len(_norm(line)) is not greater than sixty characters."
)


# ── fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture
def fs(tmp_path):
    cwd = Path.cwd()
    os.chdir(tmp_path)
    yield tmp_path
    os.chdir(cwd)


@pytest.fixture
def valid_x(fs):
    return write(
        fs / "x-article.md",
        "# X Draft\n\n"
        + SEP + "\n\n"
        "Single-sentence paragraph that ends with proper punctuation.\n\n"
        "Another complete paragraph on a single line with a period.\n\n"
        + END + "\n\n"
        "## 1) LAUNCH POST\n===============\n"
        "This is a short launch post that is well under the limit.\n\n"
        "## 2) REPLY\n=============\n"
        "Short reply text.\n\n"
        "## 4) THE ARTICLE\n==================\n"
        + _BODY + "\n"
    )


@pytest.fixture
def valid_medium(fs):
    return write(
        fs / "medium-article.md",
        SEP + "\n\n" + _BODY + "\n\n" + END + "\n"
    )


@pytest.fixture
def valid_linkedin(fs):
    return write(
        fs / "linkedin-post.md",
        SEP + "\n\n" + _BODY + "\n\n" + END + "\n"
    )


def make_twin(path: Path, body: str = _BODY) -> Path:
    twin = path.with_suffix(".html")
    twin.write_text("<html><body><p>" + body + "</p></body></html>", encoding="utf-8")
    return twin


def payload(content: str) -> str:
    return SEP + "\n\n" + content + "\n\n" + END + "\n"


# ═══════════════════════════════════════════════════════════════════════════════
# Basic cases
# ═══════════════════════════════════════════════════════════════════════════════

class TestBasic:
    def test_file_not_found(self, tmp_path):
        rc, out = run_verify(tmp_path / "nonexistent.md")
        assert rc == 1
        assert "FAIL" in out

    def test_empty_file(self, fs):
        f = write(fs / "x-article.md", "")
        rc, out = run_verify(f)
        assert rc == 1
        assert "payload zones: NONE found" in out

    def test_valid_x_article_passes(self, valid_x):
        make_twin(valid_x)
        rc, out = run_verify(valid_x)
        assert rc == 0, out

    def test_valid_medium_passes(self, valid_medium):
        make_twin(valid_medium)
        rc, out = run_verify(valid_medium, "--platform", "medium")
        assert rc == 0, out

    def test_valid_linkedin_passes(self, valid_linkedin):
        rc, out = run_verify(valid_linkedin, "--platform", "linkedin")
        assert rc == 0, out

    def test_no_payload_zones_fails(self, fs):
        f = write(fs / "test.md", "Some text without any proper payload zone markers.")
        rc, out = run_verify(f)
        assert rc == 1
        assert "payload zones: NONE found" in out


# ═══════════════════════════════════════════════════════════════════════════════
# Em dashes
# ═══════════════════════════════════════════════════════════════════════════════

class TestEmDash:
    CONTENT = SEP + "\n\nSingle sentence paragraph here.\n\n" + END + "\n"

    def _make(self, fs, line: str) -> Path:
        md = write(fs / "x-article.md",
                   self.CONTENT
                   + "## 1) LAUNCH POST\n==================\nShort.\n"
                   "## 4) THE ARTICLE\n==================\n" + _BODY + "\n"
                   + line + "\n")
        make_twin(md)
        return md

    def test_literal_em_dash_detected(self, fs):
        rc, out = run_verify(self._make(fs, "This is a sentence with an em dash\u2014right here."))
        assert rc == 1
        assert "em dashes: FOUND" in out

    def test_spaced_double_hyphen_detected(self, fs):
        rc, out = run_verify(self._make(fs, "This is a sentence -- with a spaced double hyphen."))
        assert rc == 1
        assert "em dashes: FOUND" in out

    def test_word_word_double_hyphen_detected(self, fs):
        rc, out = run_verify(self._make(fs, "This is a sentence--with a joined double hyphen."))
        assert rc == 1
        assert "em dashes: FOUND" in out

    def test_allow_em_dash_flag(self, fs):
        rc, out = run_verify(self._make(fs, "Sentence\u2014with em dash."), "--allow-em-dash", "--no-twin")
        assert rc == 0, out

    def test_em_dash_in_code_fence_ignored(self, fs):
        rc, out = run_verify(self._make(fs, "```\ncode with -- or \u2014 here\n```"),
                             "--no-twin")
        assert rc == 0, out

    def test_em_dash_in_inline_code_ignored(self, fs):
        rc, out = run_verify(self._make(fs, "Run with `tool --flag` or `code\u2014block`."),
                             "--no-twin")
        assert rc == 0, out

    def test_em_dash_in_url_ignored(self, fs):
        rc, out = run_verify(self._make(fs, "See https://example.com/foo--bar for details."),
                             "--no-twin")
        assert rc == 0, out

    def test_em_dash_in_html_comment_ignored(self, fs):
        rc, out = run_verify(self._make(fs, "Visible text<!-- comment with \u2014 or -- -->continues."),
                             "--no-twin")
        assert rc == 0, out

    def test_shell_flag_ignored(self, fs):
        rc, out = run_verify(self._make(fs, "Run with --build or --no-cache."),
                             "--no-twin")
        assert rc == 0, out

    @pytest.mark.parametrize("bad", ["word\u2014word", "word -- word", "word--word"])
    def test_various_em_dash_forms(self, fs, bad):
        rc, out = run_verify(self._make(fs, "This has a " + bad + " embedded in prose."))
        assert rc == 1
        assert "em dashes: FOUND" in out


# ═══════════════════════════════════════════════════════════════════════════════
# Hard-wrapped paragraphs
# ═══════════════════════════════════════════════════════════════════════════════

class TestWrappedParagraphs:
    def test_single_line_paragraphs_pass(self, fs):
        content = SEP + "\n\nFirst paragraph all on one line.\n\nSecond paragraph on its own line too.\n\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert "wrapped paragraphs: none" in out

    def test_consecutive_non_terminated_lines_fail(self, fs):
        content = SEP + "\n\nFirst part of a paragraph that continues\nonto the very next line without terminal punctuation\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert rc == 1
        assert "wrapped paragraphs: suspected" in out

    def test_blank_line_between_paragraphs_not_flagged(self, fs):
        content = SEP + "\n\nParagraph one continues\n\nParagraph two.\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert "wrapped paragraphs: none" in out

    def test_terminal_punctuation_skipped(self, fs):
        content = SEP + "\n\nLine ends with period.\nLine ends with exclamation!\nLine ends with question?\nLine ends with colon:\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert "wrapped paragraphs: none" in out

    def test_scaffold_lines_skipped(self, fs):
        content = SEP + "\n\n# Heading line\nSub heading that is not scaffold\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert "wrapped paragraphs: none" in out

    def test_list_item_not_flagged(self, fs):
        content = SEP + "\n\n- list item one\n- list item two\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert "wrapped paragraphs: none" in out

    def test_env_var_not_flagged(self, fs):
        content = SEP + "\n\nPATH=/usr/bin\nNODE_ENV=production\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert "wrapped paragraphs: none" in out

    def test_cjk_wrap_detected(self, fs):
        content = SEP + "\n\n这是一个测试段落看看它\n是否被正确检测为换行\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert rc == 1
        assert "wrapped paragraphs: suspected" in out

    def test_cjk_with_terminator_skipped(self, fs):
        content = SEP + "\n\n这是一个测试段落。\n这是另一个测试段落。\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert "wrapped paragraphs: none" in out

    def test_stack_lines_skipped(self, fs):
        content = SEP + "\n\n1) LAUNCH POST\nFirst line of stack\nSecond line of stack\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert "wrapped paragraphs: none" in out

    def test_wrap_in_fence_not_checked(self, fs):
        content = SEP + "\n\n```\nwrapped inside\na code fence\n```\n" + END + "\n"
        f = write(fs / "test.md", content)
        rc, out = run_verify(f, "--no-twin")
        assert "wrapped paragraphs: none" in out


# ═══════════════════════════════════════════════════════════════════════════════
# Greeting openers
# ═══════════════════════════════════════════════════════════════════════════════

class TestGreeting:
    @pytest.mark.parametrize("greeting", [
        "hi guys", "hey everyone", "hello folks",
        "good morning", "good afternoon", "good evening",
        "what's up", "whats up", "hi there", "hey team",
        "yo fam", "Hi Everyone", "HEY GUYS",
    ])
    def test_greeting_detected(self, fs, greeting):
        f = write(fs / "test.md",
                  SEP + "\n\n" + greeting + " and then some text.\n\nNormal second paragraph.\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert rc == 1
        assert "greeting opener: FOUND" in out

    def test_no_greeting_passes(self, valid_x):
        make_twin(valid_x)
        rc, out = run_verify(valid_x)
        assert "greeting opener: none" in out

    def test_greeting_in_middle_of_line_not_detected(self, fs):
        f = write(fs / "test.md",
                  SEP + "\n\nHe said hi guys but it is in the middle.\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert "greeting opener: none" in out

    def test_greeting_followed_by_more_text(self, fs):
        f = write(fs / "test.md",
                  SEP + "\n\ngreeting text without keyword.\n\nhi everyone this is a greeting.\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert rc == 1
        assert "greeting opener: FOUND" in out


# ═══════════════════════════════════════════════════════════════════════════════
# Image markers
# ═══════════════════════════════════════════════════════════════════════════════

class TestImageMarkers:
    def test_image_resolves(self, fs):
        img = fs / "photo.png"
        img.write_text("fake png")
        f = write(fs / "x-article.md",
                  SEP + "\n\nHere is a [" + CAMERA + "photo.png] here.\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert "image markers: all resolve" in out

    def test_image_missing(self, fs):
        f = write(fs / "x-article.md",
                  SEP + "\n\nMissing image: [" + CAMERA + "nope.png] here.\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert rc == 1
        assert "image markers: MISSING" in out

    def test_figure_marker_resolves(self, fs):
        img = fs / "diagram.jpg"
        img.write_text("fake jpg")
        f = write(fs / "x-article.md",
                  SEP + "\n\nFIGURE: [FIGURE: diagram.jpg] here.\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert "image markers: all resolve" in out

    def test_figure_marker_missing(self, fs):
        f = write(fs / "x-article.md",
                  SEP + "\n\nFIGURE: [FIGURE: missing.jpg] here.\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert rc == 1
        assert "image markers: MISSING" in out

    def test_marker_without_path_ignored(self, fs):
        f = write(fs / "x-article.md",
                  SEP + "\n\n[" + CAMERA + "] with no path.\n[FIGURE: ] empty.\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert "image markers: all resolve" in out

    def test_image_in_parent_directory(self, fs):
        parent = fs / "sub"
        parent.mkdir()
        img = fs / "assets" / "hero.png"
        img.parent.mkdir()
        img.write_text("fake png")
        f = write(parent / "x-article.md",
                  SEP + "\n\nImage: [" + CAMERA + "assets/hero.png]\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert "image markers: all resolve" in out, out


# ═══════════════════════════════════════════════════════════════════════════════
# X platform extras
# ═══════════════════════════════════════════════════════════════════════════════

class TestXPlatform:
    def _mk(self, fs, launch_body: str):
        return write(
            fs / "x-article.md",
            SEP + "\n\nText.\n\n" + END + "\n"
            "## 1) LAUNCH POST\n==================\n" + launch_body + "\n"
            "## 2) REPLY\n============\nReply text.\n"
            "## 4) THE ARTICLE\n==================\n" + _BODY + "\n"
        )

    def test_launch_post_valid(self, fs):
        f = self._mk(fs, "Short launch post under limit.")
        make_twin(f)
        rc, out = run_verify(f)
        assert rc == 0, out

    def test_launch_post_too_long(self, fs):
        f = self._mk(fs, "a" * 281)
        make_twin(f)
        rc, out = run_verify(f)
        assert rc == 1
        assert "X limit" in out

    def test_launch_post_has_link(self, fs):
        f = self._mk(fs, "Check this https://example.com")
        make_twin(f)
        rc, out = run_verify(f)
        assert rc == 1
        assert "link=YES" in out

    def test_launch_post_bare_domain_link(self, fs):
        f = self._mk(fs, "Visit example.com for more")
        make_twin(f)
        rc, out = run_verify(f)
        assert rc == 1
        assert "link=YES" in out

    def test_launch_post_www_link(self, fs):
        f = self._mk(fs, "Check www.example.io")
        make_twin(f)
        rc, out = run_verify(f)
        assert rc == 1
        assert "link=YES" in out

    def test_launch_post_empty(self, fs):
        f = write(
            fs / "x-article.md",
            SEP + "\n\nText.\n\n" + END + "\n"
            "## 1) LAUNCH POST\n==================\n"
            "(A parenthetical note that gets stripped)\n"
            "## 2) REPLY\n============\nReply text.\n"
            "## 4) THE ARTICLE\n==================\n" + _BODY + "\n"
        )
        make_twin(f)
        rc, out = run_verify(f)
        assert rc == 1
        assert "0 weighted chars" in out

    def test_launch_post_section_not_found(self, fs):
        f = write(fs / "x-article.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n")
        rc, out = run_verify(f, "--no-twin")
        assert rc == 1
        assert "launch post: section not found" in out

    def test_launch_post_cjk_weight(self, fs):
        f = self._mk(fs, "你" * 141)
        make_twin(f)
        rc, out = run_verify(f)
        assert rc == 1
        assert "282 weighted chars" in out

    def test_launch_post_cjk_at_limit(self, fs):
        f = self._mk(fs, "你" * 140)
        make_twin(f)
        rc, out = run_verify(f)
        assert rc == 0, out

    def test_launch_post_emoji_weight(self, fs):
        f = self._mk(fs, "\U0001F600" * 141)
        make_twin(f)
        rc, out = run_verify(f)
        assert rc == 1
        assert "282 weighted chars" in out

    def test_launch_post_codepoint_note(self, fs):
        body = "Hello world " + ("你" * 20)
        f = self._mk(fs, body)
        make_twin(f)
        rc, out = run_verify(f)
        assert "52 weighted chars" in out
        assert "codepoints" in out


# ═══════════════════════════════════════════════════════════════════════════════
# Medium platform extras
# ═══════════════════════════════════════════════════════════════════════════════

class TestMedium:
    def test_fences_balanced(self, fs):
        f = write(fs / "medium-article.md",
                  SEP + "\n\n" + _BODY + "\n\n```\ncode\n```\n\n" + END + "\n")
        make_twin(f)
        rc, out = run_verify(f, "--platform", "medium")
        assert rc == 0, out

    def test_fences_unbalanced(self, fs):
        f = write(fs / "medium-article.md",
                  SEP + "\n\n" + _BODY + "\n\n```\ncode without closer\n\n" + END + "\n")
        rc, out = run_verify(f, "--platform", "medium", "--no-twin")
        assert rc == 1
        assert "UNBALANCED" in out

    def test_no_fences(self, fs):
        f = write(fs / "medium-article.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n")
        make_twin(f)
        rc, out = run_verify(f, "--platform", "medium")
        assert rc == 0, out


# ═══════════════════════════════════════════════════════════════════════════════
# LinkedIn platform extras
# ═══════════════════════════════════════════════════════════════════════════════

class TestLinkedIn:
    def test_plain_text_payload_clean(self, fs):
        f = write(fs / "linkedin-post.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n")
        rc, out = run_verify(f, "--platform", "linkedin")
        assert rc == 0, out

    def test_heading_in_payload_fails(self, fs):
        f = write(fs / "linkedin-post.md",
                  SEP + "\n\n## This is a heading in payload\n\nSome body text here.\n\n" + END + "\n")
        rc, out = run_verify(f, "--platform", "linkedin")
        assert rc == 1
        assert "plain-text payload: markdown tokens" in out

    def test_bold_in_payload_fails(self, fs):
        f = write(fs / "linkedin-post.md",
                  SEP + "\n\nThis has **bold text** in the payload.\n\n" + END + "\n")
        rc, out = run_verify(f, "--platform", "linkedin")
        assert rc == 1
        assert "plain-text payload: markdown tokens" in out

    def test_markdown_link_in_payload_fails(self, fs):
        f = write(fs / "linkedin-post.md",
                  SEP + "\n\nCheck [this link](https://example.com) in payload.\n\n" + END + "\n")
        rc, out = run_verify(f, "--platform", "linkedin")
        assert rc == 1
        assert "plain-text payload: markdown tokens" in out

    def test_italic_in_payload_fails(self, fs):
        f = write(fs / "linkedin-post.md",
                  SEP + "\n\nThis has _italic text_ in the payload.\n\n" + END + "\n")
        rc, out = run_verify(f, "--platform", "linkedin")
        assert rc == 1
        assert "plain-text payload: markdown tokens" in out

    def test_double_star_exponent_not_false_positive(self, fs):
        f = write(fs / "linkedin-post.md",
                  SEP + "\n\nValue is 2**8 which equals 256.\n\n" + END + "\n")
        rc, out = run_verify(f, "--platform", "linkedin")
        assert rc == 0, out

    def test_clean_payload_after_markdown_in_scaffold(self, fs):
        f = write(fs / "linkedin-post.md",
                  "# Markdown in heading (scaffold)\n"
                  + SEP + "\n\n" + _BODY + "\n\n" + END + "\n")
        rc, out = run_verify(f, "--platform", "linkedin")
        assert rc == 0, out


# ═══════════════════════════════════════════════════════════════════════════════
# HTML twin parity
# ═══════════════════════════════════════════════════════════════════════════════

class TestHtmlTwin:
    def _twin_html(self, body: str) -> str:
        return "<html><body><p>" + body + "</p></body></html>"

    def _article_md(self, article_body: str) -> str:
        return ("## 1) LAUNCH POST\n==================\nShort.\n"
                "## 4) THE ARTICLE\n==================\n"
                + SEP + "\n\n" + article_body + "\n\n" + END + "\n")

    def test_twin_in_sync(self, fs):
        f = write(fs / "x-article.md", self._article_md(_BODY))
        write(f.with_suffix(".html"), self._twin_html(_BODY))
        rc, out = run_verify(f)
        assert rc == 0, out

    def test_twin_drift(self, fs):
        html_text = "Completely different text that does not match the markdown body at all."
        f = write(fs / "x-article.md", self._article_md(_BODY))
        write(f.with_suffix(".html"), self._twin_html(html_text))
        rc, out = run_verify(f)
        assert rc == 1
        assert "FAIL  html twin parity" in out

    def test_twin_missing(self, fs):
        f = write(fs / "x-article.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n"
                  "## 1) LAUNCH POST\n==================\nShort.\n")
        rc, out = run_verify(f)
        assert rc == 1
        assert "html twin:" in out

    def test_no_twin_flag_skips_check(self, fs):
        f = write(fs / "x-article.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n"
                  "## 1) LAUNCH POST\n==================\nShort.\n")
        rc, out = run_verify(f, "--no-twin")
        assert rc == 0, out

    def test_twin_skips_script_and_button_tags(self, fs):
        f = write(fs / "x-article.md", self._article_md(_BODY))
        html = ("<html><body><p>" + _BODY
                + "</p><script>alert('hidden')</script>"
                + "<button>Copy</button></body></html>")
        write(f.with_suffix(".html"), html)
        rc, out = run_verify(f)
        assert rc == 0, out

    def test_twin_medium_sync(self, fs):
        f = write(fs / "medium-article.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n")
        write(f.with_suffix(".html"), self._twin_html(_BODY))
        rc, out = run_verify(f, "--platform", "medium")
        assert rc == 0, out


# ═══════════════════════════════════════════════════════════════════════════════
# _weight function
# ═══════════════════════════════════════════════════════════════════════════════

class TestWeightFunction:
    @pytest.mark.parametrize("ch,expected", [
        ("a", 1), ("Z", 1), ("0", 1), (" ", 1), (".", 1), ("\n", 1),
    ])
    def test_latin_and_ascii(self, ch, expected):
        assert _weight(ch) == expected

    @pytest.mark.parametrize("ch,expected", [
        ("\u4E00", 2), ("\u9FFF", 2), ("\u3400", 2), ("\u4DBF", 2),
        ("\uAC00", 2), ("\uD7A3", 2), ("\u3041", 2), ("\u30A1", 2),
        ("\uFF01", 2), ("\uFFE0", 2),
    ])
    def test_cjk_and_fullwidth(self, ch, expected):
        assert _weight(ch) == expected

    @pytest.mark.parametrize("ch,expected", [
        ("\U0001F600", 2), ("\U0001F389", 2), ("\U0001F4F7", 2), ("\U00020000", 2),
    ])
    def test_emoji_and_astral(self, ch, expected):
        assert _weight(ch) == expected

    def test_mixed_string(self):
        assert sum(_weight(c) for c in "Hello世界") == 9   # 5 Latin + 2 CJK*2

    def test_korean(self):
        assert sum(_weight(c) for c in "한글") == 4

    def test_all_ascii_string(self):
        s = "Hello, World!" * 20  # 13 chars * 20 = 260 codepoints
        assert sum(_weight(c) for c in s) == 260


# ═══════════════════════════════════════════════════════════════════════════════
# _has_cjk detection
# ═══════════════════════════════════════════════════════════════════════════════

class TestCjkDetection:
    @pytest.mark.parametrize("s,expected", [
        ("Hello", False), ("123", False), ("hello world", False),
        ("你好", True), ("こんにちは", True), ("한글", True),
        ("ภาษาไทย", True), ("Hello世界", True), ("", False),
    ])
    def test_has_cjk(self, s, expected):
        assert _has_cjk(s) == expected


# ═══════════════════════════════════════════════════════════════════════════════
# Platform guessing from filename
# ═══════════════════════════════════════════════════════════════════════════════

class TestPlatformGuessing:
    def test_x_from_filename(self, fs):
        f = write(fs / "my-x-article.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n"
                  "## 1) LAUNCH POST\n==================\nShort.\n"
                  "## 4) THE ARTICLE\n==================\n" + _BODY + "\n")
        write(f.with_suffix(".html"), "<p>" + _BODY + "</p>")
        rc, out = run_verify(f)
        assert "platform=x" in out

    def test_medium_from_filename(self, fs):
        f = write(fs / "my-medium-post.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n")
        write(f.with_suffix(".html"), "<p>" + _BODY + "</p>")
        rc, out = run_verify(f)
        assert "platform=medium" in out

    def test_linkedin_from_filename(self, fs):
        f = write(fs / "linkedin-post.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n")
        rc, out = run_verify(f)
        assert "platform=linkedin" in out

    def test_unknown_filename_defaults_to_x(self, fs):
        f = write(fs / "notes.md",
                  SEP + "\n\n" + _BODY + "\n\n" + END + "\n")
        rc, out = run_verify(f)
        assert "platform=x" in out
        assert "could not infer platform from filename" in out


# ═══════════════════════════════════════════════════════════════════════════════
# _norm helper
# ═══════════════════════════════════════════════════════════════════════════════

class TestNorm:
    def test_strips_markdown_links(self):
        assert _norm("[text](url)") == "text"

    def test_strips_bold(self):
        assert _norm("**bold**") == "bold"

    def test_strips_backticks(self):
        assert _norm("`code`") == "code"

    def test_curly_to_straight_quotes(self):
        assert _norm("\u2018hello\u2019") == "'hello'"
        assert _norm("\u201chello\u201d") == '"hello"'

    def test_collapses_whitespace(self):
        assert _norm("hello    world") == "hello world"

    def test_lowercases(self):
        assert _norm("HELLO") == "hello"

    def test_strips_leading_trailing(self):
        assert _norm("  hello  ") == "hello"

    def test_punctuation_spacing(self):
        assert _norm("hello . world") == "hello. world"
        assert _norm("hello , world") == "hello, world"
        assert _norm("( hello") == "(hello"

    def test_html_unescape(self):
        assert _norm("&amp;") == "&"
        assert _norm("&lt;") == "<"


# ═══════════════════════════════════════════════════════════════════════════════
# is_scaffold helper
# ═══════════════════════════════════════════════════════════════════════════════

class TestIsScaffold:
    @pytest.mark.parametrize("line", [
        "", "   indented", "# Heading", "- list item", "* list item",
        "1) numbered", "1. numbered", "> blockquote", "| table", "`code`",
        "git status", "docker build .", "cd /tmp", "npm install",
        "PATH=/usr/bin", "BODY", "LAUNCH POST", "## 1) LAUNCH POST", "UPPERCASE",
    ])
    def test_is_scaffold_true(self, line):
        assert is_scaffold(line)

    @pytest.mark.parametrize("line", [
        "Normal sentence.",
        "Sentence with lowercase words.",
        "Mixed Case Title Here",
    ])
    def test_is_scaffold_false(self, line):
        assert not is_scaffold(line)


# ═══════════════════════════════════════════════════════════════════════════════
# payload_zones helper
# ═══════════════════════════════════════════════════════════════════════════════

class TestPayloadZones:
    def test_yields_lines_between_separators(self):
        lines = ["preamble", SEP, "payload1", "payload2", END, "footer"]
        result = list(payload_zones(lines))
        assert result == [(3, "payload1"), (4, "payload2")]

    def test_respects_code_fences(self):
        lines = [SEP, "```", "fenced", "```", "payload", END]
        result = list(payload_zones(lines))
        assert result == [(5, "payload")]

    def test_no_zones(self):
        lines = ["a", "b"]
        assert list(payload_zones(lines)) == []

    def test_multiple_zones(self):
        lines = [SEP, "p1", END, SEP, "p2", END]
        result = list(payload_zones(lines))
        assert result == [(2, "p1"), (5, "p2")]

    def test_line_numbers_are_one_indexed(self):
        lines = [SEP, "x", END]
        result = list(payload_zones(lines))
        assert result == [(2, "x")]

    def test_fence_boundary_resets_at_separator(self):
        lines = [SEP, "```", "inside", SEP, "outside", END]
        result = list(payload_zones(lines))
        assert result == [(5, "outside")]
