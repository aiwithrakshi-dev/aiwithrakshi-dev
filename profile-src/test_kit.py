"""Tests for the SVG building blocks in kit.py: icon(), Doc (ids, gradients, render), page(), eyebrow() / heading() and finish().

Run from the repository root:

    python3 -m unittest discover -s profile-src -v

(From inside profile-src/ that command fails with "Start directory is not importable"; there, leave out -s profile-src.)

Every file is written to a temporary folder; assets/profile/ is never touched. They need fonttools and brotli (the build's
own requirements, see build.sh): without fonttools they are all skipped, without brotli only the finish() tests are, because
those are the ones that read the .woff2 fonts.
"""
import base64
import io
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import kit
except ImportError as err:  # fonttools / brotli missing: the same pip install build.sh asks for
    raise unittest.SkipTest(f'profile-src needs fonttools and brotli ({err})')
try:
    import brotli  # fontTools needs it to read the .woff2 fonts; kit itself imports fine without it
except ImportError:
    brotli = None


class Icon(unittest.TestCase):
    def test_icon_scales_the_24_unit_grid_and_keeps_the_stroke_width_in_pixels(self):
        svg = kit.icon('check', 10, 20, size=48, color='#123456', sw=2)
        self.assertIn('transform="translate(10.00 20.00) scale(2.0000)"', svg)
        self.assertIn('stroke="#123456"', svg)
        self.assertIn('stroke-width="1.00"', svg)  # 2 px on screen = 1 unit before the 2x scale

    def test_icon_has_one_path_per_entry_of_the_icon_table(self):
        for name, paths in kit.ICONS.items():
            self.assertEqual(kit.icon(name, 0, 0).count('<path '), len(paths), name)

    def test_icon_class_and_extra_attributes_are_optional(self):
        self.assertNotIn('class=', kit.icon('check', 0, 0))
        svg = kit.icon('check', 0, 0, cls='pulse', extra='opacity=".5"')
        self.assertTrue(svg.startswith('<g class="pulse" '))
        self.assertIn('opacity=".5">', svg)

    def test_an_unknown_icon_name_is_a_key_error(self):
        with self.assertRaises(KeyError):
            kit.icon('no-such-icon', 0, 0)


class DocParts(unittest.TestCase):
    def test_nid_counts_up_per_document(self):
        doc = kit.Doc(100, 50, 'x')
        self.assertEqual([doc.nid(), doc.nid('pg'), doc.nid()], ['i1', 'pg2', 'i3'])
        self.assertEqual(kit.Doc(1, 1, 'y').nid(), 'i1')

    def test_grad_adds_each_gradient_once_and_returns_a_url(self):
        doc = kit.Doc(100, 50, 'x')
        self.assertEqual(doc.grad('blue'), 'url(#g_blue_135)')
        self.assertEqual(doc.grad('blue'), 'url(#g_blue_135)')
        doc.grad('blue', '90')
        self.assertEqual(len(doc.defs), 2)  # the 135 and the 90 version of "blue"; the repeat added nothing

    def test_grad_direction_follows_the_angle(self):
        doc = kit.Doc(1, 1, 'x')
        doc.grad('blue', '135')
        doc.grad('blue', '90')
        doc.grad('blue', '0')
        corners = [re.search(r'x2="(\d)" y2="(\d)"', d).groups() for d in doc.defs]
        self.assertEqual(corners, [('1', '1'), ('1', '0'), ('0', '1')])

    def test_grad_stops_are_spread_evenly(self):
        doc = kit.Doc(1, 1, 'x')
        doc.grad('insta')  # three colours
        self.assertEqual(re.findall(r'offset="([\d.]+)"', doc.defs[0]), ['0.00', '0.50', '1.00'])

    def test_add_keeps_the_drawing_order(self):
        doc = kit.Doc(1, 1, 'x')
        doc.add('<a/>', '<b/>')
        doc.add('<c/>')
        self.assertEqual(doc.body, ['<a/>', '<b/>', '<c/>'])

    def test_badge_and_glass_return_markup_without_adding_it_to_the_body(self):
        doc = kit.Doc(1, 1, 'x')
        self.assertIn('<rect', doc.badge(0, 0, 40, 'violet', 'check'))
        self.assertIn('filter="url(#sh)"', doc.glass(0, 0, 10, 10))
        self.assertNotIn('filter=', doc.glass(0, 0, 10, 10, shadow=False))
        self.assertEqual(doc.body, [])


class Render(unittest.TestCase):
    def test_render_is_an_svg_with_the_label_as_title_and_aria_label(self):
        svg = kit.Doc(640, 320, 'Tom & "Jerry" <3').render('')
        self.assertTrue(svg.startswith('<svg xmlns="http://www.w3.org/2000/svg"'))
        self.assertIn('width="640" height="320" viewBox="0 0 640 320" role="img"', svg)
        self.assertIn('aria-label="Tom &amp; &quot;Jerry&quot; &lt;3"', svg)
        self.assertIn('<title>Tom &amp; &quot;Jerry&quot; &lt;3</title>', svg)

    def test_render_switches_animation_off_for_reduced_motion_after_the_documents_own_css(self):
        doc = kit.Doc(1, 1, 'x')
        doc.css.append('.mine{animation:none}')
        svg = doc.render('@font-face{}')
        self.assertLess(svg.index('@font-face{}'), svg.index('.mine{'))
        self.assertLess(svg.index('.mine{'), svg.index('@media (prefers-reduced-motion:reduce)'))

    def test_render_puts_defs_before_the_body(self):
        doc = kit.Doc(1, 1, 'x')
        doc.grad('blue')
        doc.add('<rect id="body-marker"/>')
        svg = doc.render('')
        self.assertLess(svg.index('<linearGradient'), svg.index('body-marker'))
        self.assertTrue(svg.endswith('</svg>'))


class PageBackground(unittest.TestCase):
    """page() is the first thing every panel draws: the rounded white card with the drifting colour blobs."""

    def test_page_clips_to_a_rounded_rectangle_of_the_documents_size_and_returns_its_id(self):
        doc = kit.Doc(300, 200, 'x')
        cid = kit.page(doc, [], r=20)
        self.assertEqual(cid, 'pg1')  # an id from doc.nid('pg'), so two clip paths in one SVG cannot clash
        self.assertEqual(doc.defs, [f'<clipPath id="{cid}"><rect width="300" height="200" rx="20"/></clipPath>'])
        body = ''.join(doc.body)
        self.assertIn(f'<g clip-path="url(#{cid})"><rect width="300" height="200" fill="#FFFFFF"/>', body)

    def test_page_background_colour_is_a_parameter(self):
        doc = kit.Doc(10, 10, 'x')
        kit.page(doc, [], bg='#F4F5F9')
        self.assertIn('<rect width="10" height="10" fill="#F4F5F9"/>', ''.join(doc.body))

    def test_page_edge_line_is_drawn_inside_the_card_so_it_is_not_cut_off(self):
        doc = kit.Doc(300, 200, 'x')
        kit.page(doc, [], r=28)
        # half a unit in from every side, so the 1-unit stroke lies wholly inside the 300 x 200 canvas
        self.assertIn('<rect x=".5" y=".5" width="299" height="199" rx="27.5" fill="none"', ''.join(doc.body))

    def test_page_gives_the_blobs_the_three_drift_animations_in_turn(self):
        doc = kit.Doc(300, 200, 'x')
        blobs = [(10 * i, 5, 40, '#FF375F', .2) for i in range(5)]
        kit.page(doc, blobs)
        body = ''.join(doc.body)
        self.assertEqual(re.findall(r'<g class="(drift\d)">', body), ['drift1', 'drift2', 'drift3', 'drift1', 'drift2'])
        self.assertEqual(body.count('<circle '), 5)

    def test_page_blob_is_a_blurred_circle_with_the_given_position_size_colour_and_opacity(self):
        doc = kit.Doc(300, 200, 'x')
        kit.page(doc, [(160, 80, 220, '#007AFF', .16)])
        self.assertIn('<circle cx="160" cy="80" r="220" fill="#007AFF" fill-opacity="0.16" filter="url(#blur)"/>', ''.join(doc.body))
        self.assertIn('<filter id="blur"', doc.render(''))  # the filter the blobs point at is one that every Doc defines


class TextMarkup(unittest.TestCase):
    def test_eyebrow_is_upper_case_and_escaped(self):
        svg = kit.eyebrow(5, 6, 'AI & film', anchor='middle')
        self.assertIn('>AI &amp; FILM</text>', svg)
        self.assertIn('text-anchor="middle"', svg)

    def test_heading_escapes_both_parts_and_sets_the_serif_accent_a_little_larger(self):
        svg = kit.heading(0, 0, 'A <b>', 'c & d', size=50)
        self.assertIn('A &lt;b&gt;<tspan', svg)
        self.assertIn('>c &amp; d</tspan>', svg)
        self.assertIn('letter-spacing="-2.00"', svg)  # -0.04 x size
        self.assertIn('font-size="52.0"', svg)  # 1.04 x size, for the italic serif


class FontsCss(unittest.TestCase):
    def test_a_woff2_that_cannot_be_read_without_brotli_names_the_font_and_the_pip_command(self):
        # fontTools raises a bare ImportError("No module named brotli") from inside TTFont() for a .woff2; a direct
        # `python3 sections.py` without brotli ended in that line alone. Stand in for it, so that this test also runs without brotli.
        def no_brotli(path, **kwargs):
            raise ImportError('No module named brotli')
        original = kit.TTFont
        kit.TTFont = no_brotli
        try:
            with self.assertRaises(ImportError) as caught:
                kit.fonts_css('abc', ['IN400'])
        finally:
            kit.TTFont = original
        message = str(caught.exception)
        self.assertIn('inter-latin-400-normal.woff2', message)
        self.assertIn('pip install fonttools brotli', message)
        self.assertIn('No module named brotli', message)  # fontTools's own words stay in the message


@unittest.skipIf(brotli is None, 'finish() reads the .woff2 fonts, which needs brotli (pip install fonttools brotli)')
class Finish(unittest.TestCase):
    def test_finish_writes_utf8_so_the_symbols_survive_on_any_platform_default(self):
        # kit.finish used to rely on the platform's default encoding: on Windows (cp1252) it wrote a curly apostrophe and a
        # middle dot as single bytes and stopped on the check mark and the arrow after emptying the file.
        doc = kit.Doc(300, 100, 'symbols')
        doc.add('<text x="0" y="20" class="b">It’s ✓ done · next →</text>')
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'out.svg')
            size = kit.finish(doc, path)
            with open(path, 'rb') as f:
                raw = f.read()
        text = raw.decode('utf-8')  # raises if any byte is not UTF-8
        self.assertIn('It’s ✓ done · next →', text)
        self.assertEqual(size, len(text))  # the return value is the number of characters, not bytes
        self.assertGreater(len(raw), len(text))  # so the multi-byte symbols really were written as UTF-8

    def test_finish_embeds_only_the_fonts_the_text_classes_use(self):
        doc = kit.Doc(300, 100, 'one font')
        doc.add('<text x="0" y="20" class="b">Hello</text>')
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'out.svg')
            kit.finish(doc, path)
            with open(path, encoding='utf-8') as f:
                svg = f.read()
        families = re.findall(r'@font-face\{font-family:(\w+);', svg)
        self.assertEqual(sorted(set(families)), ['IN'])  # Inter only: no Anton, serif, mono or Inter Display
        self.assertEqual(len(families), 3)  # Inter 400, 500 and 600

    def test_each_embedded_font_holds_the_glyphs_of_the_text_and_no_others(self):
        # A font is cut down to the characters the SVG draws. A character left out is not an error: the browser draws it in a
        # system font instead. A font that is not cut down adds the whole Latin set (about 16 KB of woff2 per Inter weight, against
        # about 1.5 KB for this text) to every SVG.
        from fontTools.ttLib import TTFont
        shown = 'It’s Mon · 9'
        doc = kit.Doc(300, 100, 'subset')
        doc.add(f'<text x="0" y="20" class="b">{shown}</text>')
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, 'out.svg')
            kit.finish(doc, path)
            with open(path, encoding='utf-8') as f:
                svg = f.read()
        fonts = re.findall(r'font-family:IN;src:url\(data:font/woff2;base64,([^)]+)\)', svg)
        self.assertEqual(len(fonts), 3)  # Inter 400, 500 and 600
        allowed = set(kit.text_chars(doc.render('')) + ' ')  # what finish() is asked to keep: the text and the CSS text
        for data in fonts:
            cmap = TTFont(io.BytesIO(base64.b64decode(data))).getBestCmap()
            for ch in shown:
                self.assertIn(ord(ch), cmap, f'{ch!r} was left out of the embedded font')
            self.assertLessEqual(set(map(chr, cmap)) - {'\x00', '\r'}, allowed)  # tolerate NUL and CR, which some fontTools versions keep
            self.assertNotIn(ord('Ž'), cmap)  # a letter Inter has but this SVG does not draw
            self.assertLess(len(cmap), 120)

    def test_finish_embeds_the_bold_display_font_only_when_some_text_asks_for_weight_700(self):
        # Inter Display (class "d") is stored as 600 and 700. Headings are 600, so the 700 file, the larger of the two, is left out
        # unless an element in the SVG sets font-weight="700".
        for markup, weights in (('<text x="0" y="20" class="d">Hello</text>', ['600']),
                                ('<text x="0" y="20" class="d" font-weight="700">Hello</text>', ['600', '700'])):
            with self.subTest(markup=markup):
                doc = kit.Doc(300, 100, 'display')
                doc.add(markup)
                with tempfile.TemporaryDirectory() as tmp:
                    path = os.path.join(tmp, 'out.svg')
                    kit.finish(doc, path)
                    with open(path, encoding='utf-8') as f:
                        svg = f.read()
                faces = re.findall(r'@font-face\{font-family:(\w+);[^}]*?font-weight:(\d+);', svg)
                self.assertEqual(faces, [('ID', w) for w in weights])

    def test_finish_finds_the_font_class_wherever_it_stands_in_the_class_list(self):
        # The check used to look only for class="b" or class="b ...", so text drawn with class="up b" was left without its
        # font and fell back to a system one.
        for classes in ('b', 'b up', 'up b', 'up b fade'):
            with self.subTest(classes=classes):
                doc = kit.Doc(300, 100, 'classes')
                doc.add(f'<text x="0" y="20" class="{classes}">Hello</text>')
                with tempfile.TemporaryDirectory() as tmp:
                    path = os.path.join(tmp, 'out.svg')
                    kit.finish(doc, path)
                    with open(path, encoding='utf-8') as f:
                        svg = f.read()
                families = re.findall(r'@font-face\{font-family:(\w+);', svg)
                self.assertEqual(sorted(set(families)), ['IN'])

    def test_the_embedded_font_keeps_the_modified_time_of_its_source_so_a_rebuild_gives_the_same_bytes(self):
        # fontTools stamps the time of the run into a font's head table unless told not to, so the same sources gave a different
        # SVG on every build (the embedded woff2 differed) and a rebuild of unchanged sources showed up as a change in git.
        from fontTools.ttLib import TTFont
        css = kit.fonts_css('Mon Tue', ['IN400'])
        embedded = TTFont(io.BytesIO(base64.b64decode(re.search(r'base64,([^)]+)\)', css).group(1))))
        source = TTFont(kit.FONT_FILES['IN400'][3])
        self.assertEqual(embedded['head'].modified, source['head'].modified)
        self.assertEqual(kit.fonts_css('Mon Tue', ['IN400']), css)


if __name__ == '__main__':
    unittest.main()
