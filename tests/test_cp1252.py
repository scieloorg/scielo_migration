import os
import tempfile
from unittest import TestCase

from scielo_classic_website.htmlbody.html_body import HTMLContent
from scielo_classic_website.htmlbody.html_code_utils import html_decode
from scielo_classic_website.iid2json import id2json3
from scielo_classic_website.iid2json.id_file import ClassicIdFile
from scielo_classic_website.models.issue_folder import fix_html_content
from scielo_classic_website.utils.cp1252 import fix_cp1252_chars


class TestFixCp1252Chars(TestCase):
    def test_control_characters(self):
        self.assertEqual(
            "d’Ecléa “x” – y — z…",
            fix_cp1252_chars("d\x92Ecléa \x93x\x94 \x96 y \x97 z\x85"),
        )

    def test_numeric_entities(self):
        self.assertEqual("d’ “x” –", fix_cp1252_chars("d&#146; &#x93;x&#X94; &#0150"))

    def test_other_entities_are_kept(self):
        text = "&#60; &#38; &#127; &#160; &#1467; &#8217; &#x92A; &rsquo; &amp;#146;"
        self.assertEqual(text, fix_cp1252_chars(text))

    def test_undefined_positions_are_kept(self):
        self.assertEqual("\x81 &#129;", fix_cp1252_chars("\x81 &#129;"))

    def test_correct_text_is_kept(self):
        text = "São Paulo\xa0– d’Ecléa “ação” Kjørholt\n"
        self.assertEqual(text, fix_cp1252_chars(text))

    def test_no_text(self):
        self.assertEqual("", fix_cp1252_chars(""))
        self.assertIsNone(fix_cp1252_chars(None))


class TestReadIdFile(TestCase):
    """
    Psicologia USP, v. 19, n. 1, 2008 (psi, S1678-51772008000100007)
    """

    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".id")
        with os.fdopen(fd, "wb") as fp:
            fp.write(
                b"!ID 0000001\n"
                b"!v706!o\n"
                b"!v880!S1678-51772008000100007\n"
                b"!ID 0000002\n"
                b"!v706!h\n"
                b"!v880!S1678-51772008000100007\n"
                b"!v012!La lettre vivante d\x92Ecl\xe9a Bosi^lfr\n"
                b"!v012!Era uma vez\x85\n"
                b"!v012!Antes\x85 depois^lpt\n"
                b"!v012!La lettre vivante d&#146;Ecl\xe9a Bosi^lfr\n"
            )
        self.expected = [
            {"_": "La lettre vivante d’Ecléa Bosi", "l": "fr"},
            {"_": "Era uma vez…"},
            {"_": "Antes… depois", "l": "pt"},
            {"_": "La lettre vivante d’Ecléa Bosi", "l": "fr"},
        ]

    def tearDown(self):
        os.remove(self.path)

    def test_classic_id_file(self):
        item = next(ClassicIdFile("artigo", self.path).items())
        self.assertEqual(self.expected, item.records[1]["v012"])

    def test_offset_is_in_bytes_of_the_original_file(self):
        with open(self.path, "ab") as fp:
            fp.write(b"!ID 0000003\n!v706!o\n!v880!S1678-51772008000100008\n")
        id_file = ClassicIdFile("artigo", self.path)
        offsets = [offset for offset, _, _ in id_file.iter_raw_records()]
        with open(self.path, "rb") as fp:
            fp.seek(offsets[-1])
            self.assertEqual(b"!ID 0000003\n", fp.readline())

    def test_id2json3(self):
        _, records = next(iter(id2json3.pids_and_their_records(self.path, "artigo")))
        self.assertEqual(self.expected, records[1]["v012"])


class TestReadHTML(TestCase):
    def test_html_content(self):
        for text in ("d\x92Ecléa \x93x\x94", "d&#146;Ecléa &#147;x&#148;"):
            with self.subTest(text=text):
                content = HTMLContent(f"<p>{text}</p>").content
                self.assertEqual("<p>d’Ecléa “x”</p>", content)

    def test_translation_file(self):
        content = fix_html_content(b"<p>d\x92Ecl\xe9a \x93x\x94</p>")
        self.assertEqual("<p>d’Ecléa “x”</p>", content)

    def test_reference_characters_are_not_removed(self):
        self.assertEqual("l’esprit – x", html_decode("l\x92esprit \x96 x"))
