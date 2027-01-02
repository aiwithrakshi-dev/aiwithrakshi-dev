"""Checks on hero.svg, the one panel sections.py does not draw.

Run from the repository root:

    python3 -m unittest discover -s profile-src -v

(From inside profile-src/ that command fails with "Start directory is not importable"; there, leave out -s profile-src.)

hero.py builds its panel when it is imported, so the import is done with kit.finish swapped for a function that only keeps
the document: nothing is written under assets/. It needs fonttools, because kit.py imports it; without it the tests are skipped.
It does not need brotli, which only the .woff2 fonts that finish() embeds are read with.
"""
import contextlib
import html
import importlib
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import kit
except ImportError as err:  # fonttools / brotli missing: the same pip install build.sh asks for
    raise unittest.SkipTest(f'profile-src needs fonttools and brotli ({err})')


class Hero(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.written = []

        def keep(doc, path, extra_chars=''):
            cls.written.append((doc, path))
            return 0

        sys.modules.pop('hero', None)
        with mock.patch.object(kit, 'finish', keep), contextlib.redirect_stdout(io.StringIO()):
            importlib.import_module('hero')
        cls.doc, cls.path = cls.written[0]
        cls.svg = cls.doc.render('')

    def test_it_writes_one_file_the_committed_hero_svg(self):
        self.assertEqual(len(self.written), 1)
        self.assertEqual(os.path.basename(self.path), 'hero.svg')
        self.assertTrue(os.path.isfile(self.path), 'assets/profile/hero.svg is not committed')

    def test_it_is_a_well_formed_1200_by_676_image_with_a_text_alternative(self):
        root = ET.fromstring(self.svg)  # raises on an unescaped & or an unclosed tag
        self.assertEqual(root.tag, '{http://www.w3.org/2000/svg}svg')
        self.assertEqual((root.get('width'), root.get('height'), root.get('role')), ('1200', '676', 'img'))
        self.assertEqual(root.get('aria-label'), self.doc.label)

    def test_ids_are_unique_and_every_reference_to_one_exists(self):
        ids = re.findall(r'\bid="([^"]+)"', self.svg)
        refs = set(re.findall(r'url\(#([^)]+)\)', self.svg))
        self.assertEqual(sorted({i for i in ids if ids.count(i) > 1}), [], 'ids used twice')
        self.assertEqual(sorted(r for r in refs if r not in ids), [], 'references to ids that do not exist')

    def test_nothing_is_loaded_from_outside_the_file(self):
        for value in re.findall(r'\b(?:xlink:)?(?:href|src)="([^"]*)"', self.svg):
            self.assertTrue(value.startswith(('#', 'data:image/')), value[:40])
        self.assertNotRegex(self.svg, r'url\((?!#)')

    def test_the_moving_highlights_start_in_their_resting_state_so_the_card_reads_with_animations_off(self):
        # kit.py switches every animation off under prefers-reduced-motion, and then only the base CSS is left. Without these base
        # states the dark "selected" copy of every day and time chip, the sweep over the name and the shine on the button would all be
        # drawn on the card at once, covering the labels.
        css = ''.join(self.doc.css)
        resting_states = (('sel', 'opacity:0'), ('selt', 'opacity:0'),
                          ('sweep', 'transform:translateX(-460px)'), ('shine', 'transform:translateX(-300px)'))
        for cls, resting in resting_states:
            with self.subTest(highlight=cls):
                rule = re.search(r'\.' + cls + r'\{([^}]*)\}', css)
                self.assertIsNotNone(rule, f'hero.py has no .{cls} rule')
                self.assertIn(resting, rule.group(1).split(';'), f'.{cls} no longer starts hidden or off the card')

    def test_the_day_and_time_chips_are_lit_for_2_s_each_one_after_another_in_the_order_shown(self):
        # The "selected" copy of a chip shows for the first part of its cycle; its negative delay moves that window, so chip i
        # is lit from 2*i s to 2*i + 2 s: the slots follow one another, with no gap and no overlap, in the order they are written.
        css = ''.join(self.doc.css)
        for cls, labels in (('sel', ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']),
                            ('selt', ['9 AM', '10 AM', '11 AM', '12 PM', '1 PM', '2 PM', '3 PM'])):
            with self.subTest(chips=cls):
                cycle = float(re.search(r'\.' + cls + r'\{[^}]*animation:' + cls + r' ([\d.]+)s', css).group(1))
                lit = float(re.search(r'@keyframes ' + cls + r'\{0%\{opacity:1\}([\d.]+)%', css).group(1)) / 100 * cycle
                chips = re.findall(r'<g class="' + cls + r'" style="animation-delay:(-?\d+)s"><rect[^>]*/><text[^>]*>([^<]*)</text></g>', self.svg)
                self.assertEqual([label for _, label in chips], labels)
                self.assertAlmostEqual(lit, 2, places=3)
                self.assertEqual(cycle, 2 * len(labels))   # the windows fill the whole cycle, so the last one is followed by the first
                for i, (delay, label) in enumerate(chips):
                    self.assertEqual(int(delay) % cycle, 2 * i, f'{label} is not lit from {2 * i} s')

    def test_the_role_tagline_and_location_drawn_on_the_card_are_the_ones_in_the_readme_and_the_site(self):
        # The panel is the reference: the README's "Read as text" part and site/src/data/profile.ts repeat these three sentences.
        def norm(text):
            return re.sub(r'\s+', ' ', html.unescape(text).replace('&', ' and ').replace('*', '')).strip().lower()
        drawn = norm(' '.join(re.findall(r'<text[^>]*>([^<]*)</text>', self.svg)))
        root = os.path.join(kit.HERE, '..')
        with open(os.path.join(root, 'README.md'), encoding='utf-8') as f:
            readme = norm(f.read().split('<summary><b>Read as text</b></summary>', 1)[1].split('</details>', 1)[0])
        with open(os.path.join(root, 'site', 'src', 'data', 'profile.ts'), encoding='utf-8') as f:
            ts = f.read()
        for key in ('role', 'tagline', 'location'):
            with self.subTest(sentence=key):
                sentence = norm(re.search(r"\n  " + key + r": '([^']+)'", ts).group(1))
                self.assertIn(sentence, drawn, f'hero.py draws something else than profile.ts {key}')
                self.assertIn(sentence, readme, f'README.md, "Read as text", differs from profile.ts {key}')

    def test_the_readme_alt_text_is_the_panel_label(self):
        with open(os.path.join(kit.HERE, '..', 'README.md'), encoding='utf-8') as f:
            alt = re.search(r'<img src="assets/profile/hero\.svg" alt="([^"]*)"', f.read())
        self.assertIsNotNone(alt, 'README.md no longer shows assets/profile/hero.svg')
        self.assertEqual(html.unescape(alt.group(1)), self.doc.label)


class LogoWithoutPathData(unittest.TestCase):
    """hero.py draws its logo from the d="..." attribute of input/logo.svg; a file without one used to end in an AttributeError."""

    def test_it_stops_with_a_message_that_names_the_file_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, 'profile-src')
            shutil.copytree(kit.HERE, src, ignore=shutil.ignore_patterns('__pycache__', 'test_*.py'))
            with open(os.path.join(src, 'input', 'logo.svg'), 'w', encoding='utf-8') as f:
                f.write('<svg viewBox="0 0 10 10"><path/></svg>')
            r = subprocess.run([sys.executable, '-B', os.path.join(src, 'hero.py')], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertIn('input/logo.svg has no path data', r.stderr)
            self.assertNotIn('Traceback', r.stderr)
            self.assertFalse(os.path.exists(os.path.join(tmp, 'assets', 'profile', 'hero.svg')))


if __name__ == '__main__':
    unittest.main()
