"""Checks on the panels that sections.py draws: each one builds, is well-formed XML, has working internal references and
points at an SVG that is committed in assets/profile/. The README is checked the other way round: it must embed every
committed SVG, with an alt text. The text copies of the panels (the README's "Read as text", llms.txt, site/src/data/profile.ts) must
say what the panels say: the number of premium tools, the skills, services, facts about me and products.

Run from the repository root:

    python3 -m unittest discover -s profile-src -v

(From inside profile-src/ that command fails with "Start directory is not importable"; there, leave out -s profile-src.)

The panels are built in memory with Doc.render(''), so no fonts are embedded and no file is written; assets/profile/ is only
looked at, never changed. They need fonttools and brotli (see build.sh): without fonttools they are all skipped, without brotli only
the checks that read the .woff2 fonts are: the command-line checks that really build panels and the one that measures the tool
names against their chips on the stack panel.
"""
from __future__ import annotations

import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from subprocess import CompletedProcess

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import kit
    import sections
except ImportError as err:  # fonttools / brotli missing: the same pip install build.sh asks for
    raise unittest.SkipTest(f'profile-src needs fonttools and brotli ({err})')
HAS_BROTLI = importlib.util.find_spec('brotli') is not None  # fontTools needs it to read the .woff2 fonts; kit and sections import fine without it

PANELS = ('about', 'skills', 'code', 'work', 'products', 'stack', 'contact', 'showcase')
CARD = ('website', 'indigo', 'globe', 'Website', 'aiwithrakshith.tech', 'Visit the website')
COMMITTED = os.path.join(kit.HERE, '..', 'assets', 'profile')


def built() -> Iterator[tuple[str, kit.Doc, str]]:
    """(label for the failure message, Doc, file name) for every panel and one card."""
    for name in PANELS:
        doc, file = getattr(sections, name)()
        yield name, doc, file
    doc, file = sections.card(*CARD)
    yield 'card', doc, file


class EveryPanel(unittest.TestCase):
    def test_each_panel_returns_a_doc_and_an_svg_file_name_that_is_committed(self):
        for name, doc, file in built():
            with self.subTest(panel=name):
                self.assertIsInstance(doc, kit.Doc)
                self.assertTrue(file.endswith('.svg'), file)
                self.assertTrue(os.path.isfile(os.path.join(COMMITTED, file)), f'assets/profile/{file} is not committed')

    def test_each_panel_is_well_formed_xml_with_a_text_alternative(self):
        for name, doc, _ in built():
            with self.subTest(panel=name):
                root = ET.fromstring(doc.render(''))  # raises on an unescaped & or an unclosed tag
                self.assertEqual(root.tag, '{http://www.w3.org/2000/svg}svg')
                self.assertEqual(root.get('role'), 'img')
                self.assertGreater(len(root.get('aria-label', '').strip()), 10)

    def test_ids_are_unique_and_every_reference_to_one_exists(self):
        for name, doc, _ in built():
            svg = doc.render('')
            ids = re.findall(r'\bid="([^"]+)"', svg)
            refs = set(re.findall(r'url\(#([^)]+)\)', svg)) | set(re.findall(r'\bhref="#([^"]+)"', svg))
            with self.subTest(panel=name):
                self.assertEqual(sorted({i for i in ids if ids.count(i) > 1}), [], 'ids used twice')
                self.assertEqual(sorted(r for r in refs if r not in ids), [], 'references to ids that do not exist')

    def test_nothing_is_loaded_from_outside_the_file(self):
        # An SVG shown through <img> in the README cannot fetch anything anyway; a link or image that tried would show nothing.
        for name, doc, _ in built():
            svg = doc.render('')
            with self.subTest(panel=name):
                for value in re.findall(r'\b(?:xlink:)?(?:href|src)="([^"]*)"', svg):
                    self.assertTrue(value.startswith(('#', 'data:image/')), value[:40])
                self.assertNotRegex(svg, r'url\((?!#)')

    def test_the_panel_sizes_are_the_1200_wide_cards_the_readme_expects(self):
        for name, doc, _ in built():
            if name != 'card':
                with self.subTest(panel=name):
                    self.assertEqual(doc.w, 1200)
                    self.assertGreater(doc.h, 300)


class ReducedMotion(unittest.TestCase):
    """kit.py switches every animation off under prefers-reduced-motion, so what an animation reveals must already be shown
    in the base CSS (checked in a browser: the panel is readable with motion off, and identical with motion on)."""

    def test_the_typing_cover_on_the_code_panel_is_collapsed_without_its_animation(self):
        doc, _ = sections.code()
        rule = re.search(r'\.type\{([^}]*)\}', doc.render('')).group(1)
        self.assertIn('transform:scaleX(0)', rule)  # else the white cover hides every line of code when animations are off


class CodePanel(unittest.TestCase):
    def test_the_caret_and_the_status_bar_both_sit_just_after_the_last_line_of_code(self):
        svg = sections.code()[0].render('')
        gutter = [int(n) for n in re.findall(r'text-anchor="end" class="m" font-size="12" [^>]*>(\d+)</text>', svg)]
        self.assertEqual(gutter, list(range(1, len(gutter) + 1)))   # one line number per line, counted from 1
        x, y, markup = re.findall(r'<text x="([\d.]+)" y="([\d.]+)" class="m" font-size="13" xml:space="preserve"[^>]*>(.*?)</text>', svg)[-1]
        chars = len(html.unescape(re.sub(r'<[^>]+>', '', markup)))   # the last line of code, as typed
        # the status bar says what an editor would: line n, and column n + 1 after n characters
        self.assertEqual(re.search(r'Ln (\d+), Col (\d+)', svg).groups(), (str(len(gutter)), str(chars + 1)))
        # the caret waits one character width (13 px monospace: 7.8 px) per character after the start of that line, level with it
        caret = re.search(r'<rect class="caret" x="([\d.]+)" y="([\d.]+)"', svg)
        self.assertAlmostEqual(float(caret.group(1)), float(x) + chars * 7.8, delta=0.06)
        self.assertEqual(float(caret.group(2)), float(y) - 13)


class EndlessStrips(unittest.TestCase):
    """The logo strips on the stack panel and the card strips on the showcase panel slide for ever: a CSS animation moves the strip
    by one span and then starts again. That only looks endless if the first and last frame of a cycle are the same picture, so
    whatever is in the 1200 px panel at one end of the slide has to be in it, in the same place, at the other."""

    @staticmethod
    def frames(svg: str, strip: str, reach: float) -> list[set[tuple[str | None, float]]]:
        """(what is in the panel when the slide starts, when it ends) for the strip with this class: sets of (what, x)."""
        root = ET.fromstring(svg)
        ns = '{http://www.w3.org/2000/svg}'
        shift = re.search(r'@keyframes ' + strip + r'\{from\{transform:translateX\((-?[\d.]+)px\)\}to\{transform:translateX\((-?[\d.]+)px\)\}\}', svg)
        assert shift is not None, f'no @keyframes rule for .{strip} in the svg: this test reads its two translateX values'
        group = next(g for g in root.iter(ns + 'g') if g.get('class') == strip)
        items = [(u.get('href'), float(u.attrib['x'])) for u in group.iter(ns + 'use')]
        # an item reaches `reach` px to the right of its x, so it is in the panel from -reach up to 1200
        return [{(what, round(x + float(t), 2)) for what, x in items if -reach < x + float(t) < 1200} for t in shift.groups()]

    def test_the_first_and_last_frame_of_each_stack_row_are_the_same_picture(self):
        svg = sections.stack()[0].render('')
        for strip in ('mq0', 'mq1', 'mq2'):
            with self.subTest(strip=strip):
                first, last = self.frames(svg, strip, 188)   # a chip is 188 px wide
                self.assertTrue(first)
                self.assertEqual(sorted(first ^ last), [], 'what is in the panel changes when the strip starts again')

    def test_the_first_and_last_frame_of_each_showcase_row_are_the_same_picture(self):
        svg = sections.showcase()[0].render('')
        for strip, card_width in (('sh0', 320), ('sh1', 150)):
            with self.subTest(strip=strip):
                first, last = self.frames(svg, strip, card_width)
                self.assertTrue(first)
                self.assertEqual(sorted(first ^ last), [], 'what is in the panel changes when the strip starts again')


class LoadLogos(unittest.TestCase):
    """load_logos() reads input/logos.json for stack(). It needs no brotli: nothing here draws a panel."""

    def load(self, data):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'logos.json')
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f)
            return sections.load_logos(path)

    def test_the_committed_file_loads_unchanged(self):
        with open(os.path.join(kit.INPUT, 'logos.json'), encoding='utf-8') as f:
            self.assertEqual(sections.load_logos(), json.load(f))

    def test_an_entry_without_a_logo_is_named_by_file_place_and_tool(self):
        # stack() used to end in a bare `KeyError: 'w'` that named neither the file nor the tool
        good = {'n': 'Alpha', 'c': 'AI Chat', 'w': 'AAAA', 'b': None}
        with self.assertRaises(ValueError) as caught:
            self.load([good, {'n': 'Beta', 'c': 'Design'}])
        message = str(caught.exception)
        self.assertIn('logos.json entry 2 (Beta)', message)
        self.assertIn('"w"', message)

    def test_an_entry_without_a_name_or_with_a_category_that_is_not_text_says_which_key(self):
        for entry, place, key in (({'c': 'Image', 'w': 'AAAA'}, 'entry 1:', '"n"'), ({'n': 'Gamma', 'c': 7, 'w': 'AAAA'}, 'entry 1 (Gamma):', '"c"')):
            with self.subTest(entry=entry):
                with self.assertRaises(ValueError) as caught:
                    self.load([entry])
                self.assertIn(place, str(caught.exception))
                self.assertIn(key, str(caught.exception))

    def test_a_file_that_is_not_a_list_of_objects_is_refused(self):
        for data, shown in (({'n': 'Alpha'}, 'dict'), ([['Alpha']], 'entry 1 must be an object')):
            with self.subTest(data=data):
                with self.assertRaises(ValueError) as caught:
                    self.load(data)
                self.assertIn(shown, str(caught.exception))


class Stack(unittest.TestCase):
    def test_the_premium_tool_count_in_the_heading_is_the_number_of_logos(self):
        with open(os.path.join(kit.INPUT, 'logos.json'), encoding='utf-8') as f:
            logos = json.load(f)
        doc, _ = sections.stack()
        svg = doc.render('')
        self.assertIn(f'{len(logos)} premium AI tools', doc.label)  # the text alternative (aria-label and <title>)
        shown = re.search(r'>(\d+) premium AI tools, <tspan', svg)  # the heading people see
        self.assertIsNotNone(shown, 'the heading no longer reads "<n> premium AI tools, ..."')
        self.assertEqual(int(shown.group(1)), len(logos))
        self.assertEqual(len(re.findall(r'<image ', svg)), len(logos))  # one logo drawn per entry

    def test_the_category_pills_count_every_logo_once(self):
        # a logo whose category ('c') is not one of the pills in stack() is drawn but counted nowhere
        with open(os.path.join(kit.INPUT, 'logos.json'), encoding='utf-8') as f:
            logos = json.load(f)
        svg = sections.stack()[0].render('')
        pills = {name.replace('&amp;', '&'): int(n) for name, n in re.findall(r'>([^<>]+?) · (\d+)</text>', svg)}
        self.assertEqual(len(pills), 11, pills)
        self.assertEqual(sorted(set(l['c'] for l in logos) - set(pills)), [], 'logos.json has a category that has no pill')
        self.assertEqual(sum(pills.values()), len(logos))
        for name, n in pills.items():
            self.assertEqual(n, sum(1 for l in logos if l['c'] == name), name)

    @staticmethod
    def text_width(text: str, font: str, size: float) -> float:
        """Width in px of `text` in the embedded font kit.FONT_FILES[font] at `size` px: the sum of the advance widths, kerning left out."""
        from fontTools.ttLib import TTFont
        ttf = TTFont(kit.FONT_FILES[font][3])
        cmap, hmtx, units = ttf.getBestCmap(), ttf['hmtx'], ttf['head'].unitsPerEm
        missing = sorted({c for c in text if ord(c) not in cmap})
        if missing:
            raise AssertionError(f'{missing} of {text!r} are not in the font, so the browser would draw them in a system font')
        return sum(hmtx[cmap[ord(c)]][0] for c in text) * size / units

    @unittest.skipUnless(HAS_BROTLI, 'measuring the text reads the .woff2 fonts, which needs brotli (pip install fonttools brotli)')
    def test_every_tool_name_and_category_fits_inside_its_chip(self):
        # The chips do not clip: a name that is too long for its 188 px chip is drawn across the chip's edge and into the next one.
        # A name starts 54 px into the chip (13 px, weight 600) with its category below it (11 px, weight 500).
        svg = sections.stack()[0].render('')
        with open(os.path.join(kit.INPUT, 'logos.json'), encoding='utf-8') as f:
            logos = json.load(f)
        chips = re.findall(r'<rect x="([\d.-]+)" y="[\d.]+" width="188" height="54" .*?'
                           r'<text x="([\d.-]+)" y="[\d.]+" class="b" font-weight="600" font-size="13" fill="[^"]+">([^<]+)</text>'
                           r'<text x="[\d.-]+" y="[\d.]+" class="b" font-weight="500" font-size="11" fill="[^"]+">([^<]+)</text>', svg)
        self.assertGreater(len(chips), len(logos), 'the chip markup changed: this test no longer finds the chips')
        for chip_x, text_x, name, category in chips:
            room = float(chip_x) + 188 - float(text_x)  # from where the text starts to the chip's right edge
            name, category = html.unescape(name), html.unescape(category)
            with self.subTest(name=name):
                self.assertLessEqual(self.text_width(name, 'IN600', 13), room - 4, f'{name!r} is too wide for its chip')
                self.assertLessEqual(self.text_width(category, 'IN500', 11), room - 4, f'{category!r} is too wide for its chip')


class Readme(unittest.TestCase):
    """The profile README is what shows the SVGs, so it has to stay in step with assets/profile/."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(kit.HERE, '..', 'README.md'), encoding='utf-8') as f:
            cls.images = re.findall(r'<img src="assets/profile/([^"]+)"([^>]*)>', f.read())

    def test_every_image_in_the_readme_is_committed(self):
        self.assertTrue(self.images, 'no <img src="assets/profile/..."> found in README.md')
        for name, _ in self.images:
            with self.subTest(image=name):
                self.assertTrue(os.path.isfile(os.path.join(COMMITTED, name)), f'README.md shows assets/profile/{name}, which is not committed')

    def test_every_committed_svg_is_shown_in_the_readme(self):
        shown = {name for name, _ in self.images}
        committed = {n for n in os.listdir(COMMITTED) if n.endswith('.svg')}
        self.assertEqual(sorted(committed - shown), [], 'committed in assets/profile/ but not in README.md')

    def test_every_image_in_the_readme_has_an_alt_text(self):
        for name, attrs in self.images:
            with self.subTest(image=name):
                alt = re.search(r'\balt="([^"]*)"', attrs)
                self.assertIsNotNone(alt, f'{name} has no alt attribute')
                self.assertGreater(len(alt.group(1).strip()), 10)


def read_repo_file(case: unittest.TestCase, *path: str) -> str:
    """The text of a file in the repository, given as path parts from the root; skips the test if the checkout does not have it."""
    full = os.path.join(kit.HERE, '..', *path)
    if not os.path.isfile(full):
        case.skipTest(f'{os.path.join(*path)} is not in this checkout')
    with open(full, encoding='utf-8') as f:
        return f.read()


class PremiumToolCount(unittest.TestCase):
    """The number of premium tools is the number of entries in input/logos.json, and it is typed by hand in the other panels, the
    README, llms.txt and the earlier React site (profile-src/README.md, "Adding or removing a tool"). A tool added to logos.json
    without the other places following would leave them saying a different number."""

    @classmethod
    def setUpClass(cls):
        with open(os.path.join(kit.INPUT, 'logos.json'), encoding='utf-8') as f:
            cls.count = len(json.load(f))

    def read(self, *path: str) -> str:
        return read_repo_file(self, *path)

    def test_the_panels_say_the_number_of_logos(self):
        for name in ('about', 'code', 'stack'):
            with self.subTest(panel=name):
                doc, _ = getattr(sections, name)()
                self.assertEqual(re.findall(r'(\d+) premium', doc.label), [str(self.count)], 'text alternative')
        about = sections.about()[0].render('')
        self.assertEqual(re.findall(r'>(\d+)</text><text[^>]*>Premium tools</text>', about), [str(self.count)], 'the stat on the about panel')
        code = sections.code()[0].render('')
        self.assertEqual(re.findall(r'premium</tspan><tspan[^>]*>: </tspan><tspan[^>]*>(\d+)</tspan>', code), [str(self.count)], 'the tools line of the code panel')

    def test_the_readme_and_llms_txt_say_the_number_of_logos(self):
        for name in ('README.md', 'llms.txt'):
            with self.subTest(file=name):
                said = re.findall(r'\b(\d+) premium', self.read(name))
                self.assertTrue(said, f'{name} no longer mentions the premium tools')
                self.assertEqual(sorted(set(said)), [str(self.count)])

    def test_the_site_says_the_number_of_logos_and_lists_as_many_tools(self):
        about = re.findall(r'\b(\d+) premium', self.read('site', 'src', 'data', 'profile.ts'))
        self.assertTrue(about, 'site/src/data/profile.ts no longer mentions the premium tools')
        self.assertEqual(sorted(set(about)), [str(self.count)])
        heading = re.findall(r'<CountUp to=\{(\d+)\} /> premium', self.read('site', 'src', 'App.tsx'))
        self.assertEqual(heading, [str(self.count)], 'the heading of the AI stack section in site/src/App.tsx')
        self.assertEqual(len(json.loads(self.read('site', 'public', 'data', 'tools.json'))), self.count, 'site/public/data/tools.json')


class TextCopies(unittest.TestCase):
    """The README's "Read as text" part and llms.txt say again, in plain text, what the panels draw, and site/src/data/profile.ts
    holds the earlier site's copy of the same sentences. The panels are the reference; a copy that drifts from them (the README once
    listed "motion" where the Skills panel says "Motion & micro-interactions") tells the visitor something else."""

    @staticmethod
    def norm(text: str) -> str:
        """Lower case, `&` read as "and" (llms.txt writes both), no markdown emphasis, one space between words."""
        return re.sub(r'\s+', ' ', html.unescape(text).replace('&', ' and ').replace('*', '')).strip().lower()

    @staticmethod
    def panel_texts(name: str) -> list[str]:
        """The text of each <text> element of the panel, unescaped, in drawing order."""
        return [html.unescape(t) for t in re.findall(r'<text[^>]*>([^<]*)</text>', getattr(sections, name)()[0].render(''))]

    def line(self, text: str, start: str) -> str:
        found = [l for l in text.splitlines() if l.startswith(start)]
        self.assertEqual(len(found), 1, f'expected one line starting {start!r}')
        return found[0]

    def test_the_skills_in_the_readme_and_llms_txt_are_the_chips_of_the_skills_panel(self):
        chips = re.findall(r'font-size="12.5" fill="[^"]+">([^<]+)</text>', sections.skills()[0].render(''))
        self.assertTrue(chips, 'no skill chips found in the Skills panel')
        readme = self.norm(self.line(read_repo_file(self, 'README.md'), '**Skills:**'))
        llms = self.norm(self.line(read_repo_file(self, 'llms.txt'), '- [About]'))
        for chip in map(self.norm, map(html.unescape, chips)):
            with self.subTest(chip=chip):
                self.assertIn(chip, readme, 'README.md, "Skills"')
                self.assertIn(chip, llms, 'llms.txt, "About"')

    def test_the_six_services_are_the_same_in_every_copy_and_in_the_same_order(self):
        panel = [html.unescape(t) for t in re.findall(r'class="d" font-size="19" [^>]*>([^<]+)</text>', sections.work()[0].render(''))]
        self.assertEqual(len(panel), 6, panel)
        readme = self.line(read_repo_file(self, 'README.md'), '**What I work on:**').split(':**', 1)[1]
        self.assertEqual([t.strip() for t in readme.split('·')], panel, 'README.md, "What I work on"')
        llms = read_repo_file(self, 'llms.txt').split('## Services', 1)[1].split('\n##', 1)[0]
        self.assertEqual(re.findall(r'^\d\. ([^:]+):', llms, re.M), panel, 'llms.txt, "Services"')
        areas = re.search(r'export const areas\b.*?\n\]', read_repo_file(self, 'site', 'src', 'data', 'profile.ts'), re.S).group(0)
        self.assertEqual(re.findall(r"title: '([^']+)'", areas), panel, 'site/src/data/profile.ts, areas')

    def test_the_six_facts_about_me_are_the_same_in_the_panel_the_readme_and_the_site(self):
        ts = read_repo_file(self, 'site', 'src', 'data', 'profile.ts')
        facts = re.findall(r"'([^']+)'", re.search(r'about: \[(.*?)\n  \],', ts, re.S).group(1))
        self.assertEqual(len(facts), 6, facts)
        panel = self.norm(' '.join(self.panel_texts('about')))   # a long fact is drawn as several lines of text
        readme = read_repo_file(self, 'README.md').split('**About me**', 1)[1].split('\n\n', 1)[0]
        bullets = [self.norm(b.split(' ', 2)[2]) for b in readme.strip().splitlines()]   # "- <emoji> text"
        for fact, bullet in zip(facts, bullets):
            with self.subTest(fact=fact):
                self.assertIn(self.norm(fact), panel, 'the About panel')
                self.assertEqual(bullet, self.norm(fact).rstrip('.'), 'README.md, "About me"')
        self.assertEqual(len(bullets), len(facts))

    def test_the_headline_numbers_of_the_site_are_the_ones_the_about_and_code_panels_draw(self):
        ts = read_repo_file(self, 'site', 'src', 'data', 'profile.ts')
        stats = re.findall(r"\{ value: ([\d.]+), decimals: (\d), suffix: '([^']*)', label: '([^']+)' \}", ts)
        self.assertEqual(len(stats), 4, stats)   # 300+ tools, 20+ projects, 3.2M+ plays, 1.6M top Reel
        about = [self.norm(t) for t in self.panel_texts('about')]
        for value, decimals, suffix, label in stats[:3]:   # the three big tiles: the number on its own line, then its label
            number = f'{float(value):.{decimals}f}{suffix}'.lower()
            with self.subTest(number=number):
                self.assertIn(number, about, 'a tile of the About panel')
                self.assertTrue(any(t.startswith(self.norm(label)) for t in about), f'no tile says "{label}"')
        self.assertIn('top reel 1.6m', about[about.index('3.2m+') + 1].split(' · ')[1])   # the 1.6M is in the label of the 3.2M+ tile
        svg = sections.code()[0].render('')   # the lines of code are <tspan>s inside each <text>
        code = self.norm(' '.join(re.sub(r'<[^>]+>', '', t) for t in re.findall(r'<text[^>]*>(.*?)</text>', svg)))
        for claim in ('shipped: "20+ projects"', 'reach: "3.2m+ reel plays"'):
            self.assertIn(claim, code, 'the code panel')

    def test_the_products_are_the_same_in_the_panel_the_readme_llms_txt_and_the_site(self):
        ts = read_repo_file(self, 'site', 'src', 'data', 'profile.ts')
        products = re.findall(r"name: '([^']+)', kind: '[^']*', blurb: '([^']+)', status: '([^']+)'", ts)
        self.assertEqual([name for name, _, _ in products], ['ContentBrisk', 'Adsynthra'])
        panel = self.panel_texts('products')
        readme = self.norm(self.line(read_repo_file(self, 'README.md'), '**Products:**'))
        llms = self.norm(read_repo_file(self, 'llms.txt').split('## Products', 1)[1].split('\n##', 1)[0])
        for name, blurb, status in products:
            with self.subTest(product=name):
                for part in (name, blurb, status):
                    self.assertIn(part, panel, 'the Products panel')
                for copy, where in ((readme, 'README.md'), (llms, 'llms.txt')):
                    for part in (name, blurb.rstrip('.'), status):
                        self.assertIn(self.norm(part), copy, where)


class Card(unittest.TestCase):
    def test_a_card_is_saved_as_find_followed_by_its_name_and_labelled_with_its_value(self):
        doc, file = sections.card(*CARD)
        self.assertEqual(file, 'find-website.svg')
        self.assertEqual(doc.label, 'Website: aiwithrakshith.tech')


class CommandLine(unittest.TestCase):
    """python3 sections.py [panel ...]: run from a copy of profile-src in a temporary folder, so its output goes to <tmp>/assets/profile
    and the committed SVGs are never touched."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name
        self.src = os.path.join(self.tmp, 'profile-src')
        shutil.copytree(kit.HERE, self.src, ignore=shutil.ignore_patterns('__pycache__', 'test_*.py'))
        self.out = os.path.join(self.tmp, 'assets', 'profile')

    def run_sections(self, *args: str) -> CompletedProcess[str]:
        return subprocess.run([sys.executable, '-B', os.path.join(self.src, 'sections.py'), *args], capture_output=True, text=True)

    def test_an_unknown_panel_name_lists_the_choices_and_builds_nothing(self):
        for args in (('bogus',), ('about', 'bogus')):   # the second one: a good name before the bad one is not built either
            with self.subTest(args=args):
                r = self.run_sections(*args)
                self.assertEqual(r.returncode, 1)
                self.assertIn('Unknown panel: bogus. Choose from: about, skills,', r.stderr)
                self.assertFalse(os.path.exists(self.out))

    @unittest.skipUnless(HAS_BROTLI, 'building a panel embeds the .woff2 fonts, which needs brotli (pip install fonttools brotli)')
    def test_a_named_panel_writes_only_its_own_svg(self):
        r = self.run_sections('about')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(os.listdir(self.out), ['about.svg'])
        self.assertIn('about.svg', r.stdout)

    @unittest.skipUnless(HAS_BROTLI, 'building a panel embeds the .woff2 fonts, which needs brotli (pip install fonttools brotli)')
    def test_the_find_me_cards_are_the_images_the_readme_shows_and_say_the_same_handles_as_it_and_the_site(self):
        # The six cards are only listed inside sections.py's command line (python3 sections.py cards), so this is the one place they are built.
        r = self.run_sections('cards')
        self.assertEqual(r.returncode, 0, r.stderr)
        readme = read_repo_file(self, 'README.md')
        alts = {file: html.unescape(alt) for file, alt in re.findall(r'<img src="assets/profile/(find-[^"]+\.svg)" alt="([^"]*)"', readme)}
        profile = read_repo_file(self, 'site', 'src', 'data', 'profile.ts')
        site_labels = ' '.join(re.findall(r"label: '([^']+)', url:", profile))
        self.assertEqual(sorted(os.listdir(self.out)), sorted(alts), 'the cards built and the find-*.svg images in README.md differ')
        for file in alts:
            with self.subTest(card=file):
                with open(os.path.join(self.out, file), encoding='utf-8') as f:
                    label = ET.fromstring(f.read()).get('aria-label')  # "<small label>: <value>", see card()
                value = label.rsplit(': ', 1)[1]
                whole = re.compile(r'(?<![\w.])' + re.escape(value) + r'(?![\w.])')  # a whole word: "@AIwithRakshit" is not "@AIwithRakshith"
                self.assertRegex(alts[file], whole, 'the alt text in README.md')
                if value.startswith('@'):
                    self.assertRegex(site_labels, whole, 'the links in site/src/data/profile.ts')


if __name__ == '__main__':
    unittest.main()
