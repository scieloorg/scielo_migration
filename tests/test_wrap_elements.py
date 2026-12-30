from unittest import TestCase

from lxml import etree

from scielo_classic_website.models.document import Document
from scielo_classic_website.spsxml.sps_xml_body_pipes import wrap_elements


class WrapElementsTest(TestCase):
    def assert_wrapped(self, expected, xml):
        root = etree.fromstring(xml)
        text = "".join(root.itertext())
        wrap_elements(root, xpath=None, stop_tag="p")
        self.assertEqual(expected, etree.tostring(root, encoding="unicode"))
        self.assertEqual(text, "".join(root.itertext()))

    def test_loose_text_after_p_comes_before_the_next_elements(self):
        self.assert_wrapped(
            "<body><p>A</p><p>B<sup>1</sup> C</p><p>D</p></body>",
            "<body><p>A</p>B<sup>1</sup> C<p>D</p></body>",
        )

    def test_loose_text_after_each_p(self):
        self.assert_wrapped(
            "<body><p>A</p><p>B<sup>1</sup></p><p>C</p><p>D<i>E</i></p></body>",
            "<body><p>A</p>B<sup>1</sup><p>C</p>D<i>E</i></body>",
        )

    def test_loose_text_after_element_which_has_p(self):
        self.assert_wrapped(
            "<body><p><p>A</p></p><p>B<sup>1</sup> C</p></body>",
            "<body><font><p>A</p></font>B<sup>1</sup> C</body>",
        )

    def test_empty_p_receives_the_loose_text(self):
        self.assert_wrapped(
            "<body><p>A<sup>1</sup> B</p></body>",
            "<body><p/>A<sup>1</sup> B</body>",
        )

    def test_no_loose_text(self):
        self.assert_wrapped(
            "<body><p>A<sup>1</sup> B</p></body>",
            "<body><p>A</p><sup>1</sup> B</body>",
        )

    def test_blank_text_after_p_does_not_create_p(self):
        root = etree.fromstring("<body><p>A</p> \n <p>B</p></body>")
        wrap_elements(root, xpath=None, stop_tag="p")
        self.assertEqual(2, len(root.findall("p")))


class BodyTextOrderTest(TestCase):
    """
    Trecho com a estrutura das traduções da Rev. Saúde Pública v38n3, como é
    entregue por HTMLContent: os parágrafos são <font> soltos entre <p> vazios
    """

    def test_text_keeps_the_order(self):
        html = (
            '<p><font size="3"><span style="bold">INTRODUCTION</span></font></p> '
            '<p type="open"></p><font size="2">The prediction of events'
            '<span style="sup">4</span> models.</font><p type="close"></p> '
            '<p type="open"></p><font size="2">One of the goals'
            '<span style="sup">18</span> is used.</font><p type="close"></p> '
            '<p><font size="3"><span style="bold">METHODS</span></font></p> '
            '<p type="open"></p><font size="2">The study'
            '<span style="sup">8</span> was done.</font><p type="close"></p>'
        )
        document = Document({"article": {"v040": [{"_": "en"}]}})
        document.main_html_paragraphs = {
            "before references": html,
            "references": [],
            "after references": "",
        }
        document.generate_body_and_back_from_html()
        self.assertFalse(document.exceptions)

        xml = etree.fromstring(document.xml_body_and_back[-1].encode("utf-8"))
        self.assertEqual(
            "INTRODUCTIONThepredictionofevents4models.Oneofthegoals18isused."
            "METHODSThestudy8wasdone.",
            "".join("".join(xml.find("body").itertext()).split()),
        )
