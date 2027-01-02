"""Tests for the pure text helpers of the profile builders: kit.esc / kit.text_chars and sections.wrap / tw / stag.

Run from the repository root:

    python3 -m unittest discover -s profile-src -v

(From inside profile-src/ that command fails with "Start directory is not importable"; there, leave out -s profile-src.)

They build no SVG and write nothing. They need fonttools, because kit.py imports it; without it the tests are skipped. They
do not need brotli, which only the tests that embed a .woff2 font read.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import kit
    import sections
except ImportError as err:  # fonttools / brotli missing: the same pip install build.sh asks for
    raise unittest.SkipTest(f'profile-src needs fonttools and brotli ({err})')


class Escaping(unittest.TestCase):
    def test_esc_escapes_markup_and_both_quotes(self):
        self.assertEqual(kit.esc('<a href="x">Tom & \'Jerry\'</a>'),
                         '&lt;a href=&quot;x&quot;&gt;Tom &amp; &#x27;Jerry&#x27;&lt;/a&gt;')

    def test_esc_leaves_plain_text_and_non_ascii_alone(self):
        self.assertEqual(kit.esc('ಕನ್ನಡ — AI 300+'), 'ಕನ್ನಡ — AI 300+')

    def test_text_chars_returns_the_unescaped_text_between_tags_only(self):
        svg = '<svg viewBox="0 0 1 1"><text x="1">A &amp; B</text><g class="c"/><text>é</text></svg>'
        self.assertEqual(kit.text_chars(svg), 'A & Bé')

    def test_text_chars_round_trips_esc(self):
        self.assertEqual(kit.text_chars(f'<text>{kit.esc("a < b & c")}</text>'), 'a < b & c')


class Layout(unittest.TestCase):
    def test_tw_is_characters_times_size_times_k(self):
        self.assertAlmostEqual(sections.tw('abcd', 10), 4 * 10 * 0.55)
        self.assertAlmostEqual(sections.tw('abcd', 10, k=0.5), 20.0)
        self.assertEqual(sections.tw('', 30), 0)

    def test_wrap_keeps_a_line_that_fits(self):
        self.assertEqual(sections.wrap('one two three', 1000, 20), ['one two three'])

    def test_wrap_breaks_between_words_and_no_line_is_over_the_width(self):
        text = 'one two three four five six seven eight'
        lines = sections.wrap(text, 130, 20)       # 130 / (20 * 0.53) = 12.2 characters per line
        self.assertEqual(lines, ['one two', 'three four', 'five six', 'seven eight'][:len(lines)])
        self.assertEqual(' '.join(lines), text)
        for line in lines:
            self.assertLessEqual(len(line) * 20 * 0.53, 130)

    def test_wrap_never_splits_a_word_that_is_too_long(self):
        self.assertEqual(sections.wrap('a extraordinarily b', 50, 20), ['a', 'extraordinarily', 'b'])

    def test_wrap_of_nothing_is_no_lines(self):
        self.assertEqual(sections.wrap('   ', 100, 20), [])

    def test_wrap_uses_k_as_the_character_width(self):
        self.assertEqual(sections.wrap('abcd efgh', 80, 20, k=0.5), ['abcd', 'efgh'])   # 9 characters x 10 px = 90 > 80
        self.assertEqual(sections.wrap('abcd efgh', 100, 20, k=0.5), ['abcd efgh'])

    def test_stag_delays_item_i_by_base_plus_step_per_item(self):
        self.assertEqual(sections.stag(0), 'style="animation-delay:0.10s"')
        self.assertEqual(sections.stag(3), 'style="animation-delay:0.34s"')
        self.assertEqual(sections.stag(2, base=0.5, step=0.25), 'style="animation-delay:1.00s"')


if __name__ == '__main__':
    unittest.main()
