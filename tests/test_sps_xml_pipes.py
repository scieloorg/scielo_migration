from unittest import TestCase
from unittest.mock import MagicMock, patch

from lxml import etree

from scielo_classic_website.models.document import Document
from scielo_classic_website.spsxml.sps_xml_pipes import (
    SetupArticlePipe,
    XMLCheckArticleLanguagePipe,
    XMLClosePipe,
    get_xml_rsps,
    XMLFontFaceSymbolPipe,
    XMLSubArticlePipe,
)


def get_tree(xml_str):
    return etree.fromstring(xml_str)


def _get_journal():
    record = {
        "v068": [{"_": "jacron"}],
        "v100": [{"_": "Título do Periódico"}],
        "v150": [{"_": "Título Abreviado do Periódico"}],
        "v435": [
            {"_": "1234-5678", "t": "PRINT"},
            {"_": "5678-1234", "t": "ONLIN"},
        ],
        "v150": [{"_": "Título Abreviado do Periódico"}],
        "v310": [{"_": "BR"}],
        "v320": [{"_": "SP"}],
        "v490": [{"_": "São Paulo"}],
        "v480": [{"_": "XXX Society"}],
    }
    return {"title": record}


def _get_article_record_content():
    data = {
        "v002": [{"_": "S0044-5967(99)000300260"}],
        "v880": [{"_": "S0044-59671999000300260"}],
        "v881": [{"_": "S0044-59671998005000260"}],
        "v885": [{"_": "zGfhXPfmQxVkLNzXy9FTkFf"}],
        "v121": [{"_": "00260"}],
        "v237": [{"_": "10.1590/adjdadla"}],
        "v049": [{"_": "Biotechnology"}],
        "v040": [{"_": "es"}],
        "v012": [
            {
                "_": "Conocimientos de los pediatras sobre la laringomalacia: ¿siempre es un proceso banal?",
                "l": "es",
            },
            {
                "_": "Pediatrician knowledge about laryngomalacia: is it always a banal process?",
                "l": "en",
            },
        ],
        "v010": [
            {"n": "Albert", "s": "Einstein", "r": "ND", "k": "0000-0001-8528-2091"},
            {"n": "Rogerio", "s": "Meneghini", "r": "ND", "l": "4760273612238540"},
        ],
    }
    return {"article": data}


class TestGetXmlRsps(TestCase):
    def test_get_xml_rsps(self):
        data = _get_article_record_content()
        data.update(_get_journal())
        document = Document(data)
        expected = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<journal-meta>"
            '<journal-id journal-id-type="publisher-id">jacron</journal-id>'
            "<journal-title-group>"
            "<journal-title>Título do Periódico</journal-title>"
            '<abbrev-journal-title abbrev-type="publisher">Título Abreviado do Periódico</abbrev-journal-title>'
            "</journal-title-group>"
            '<issn pub-type="ppub">1234-5678</issn>'
            '<issn pub-type="epub">5678-1234</issn>'
            "<publisher>"
            "<publisher-name>XXX Society</publisher-name>"
            "<publisher-loc>São Paulo, SP, Brazil</publisher-loc>"
            "</publisher>"
            "</journal-meta>"
            "<article-meta>"
            '<article-id pub-id-type="publisher-id" specific-use="scielo-v1">S0044-5967(99)000300260</article-id>'
            '<article-id pub-id-type="publisher-id" specific-use="scielo-v2">S0044-59671999000300260</article-id>'
            '<article-id pub-id-type="publisher-id" specific-use="scielo-v3">zGfhXPfmQxVkLNzXy9FTkFf</article-id>'
            '<article-id specific-use="previous-pid">S0044-59671998005000260</article-id>'
            '<article-id pub-id-type="other">00260</article-id>'
            '<article-id pub-id-type="doi">10.1590/adjdadla</article-id>'
            "<article-categories>"
            '<subj-group subj-group-type="heading">'
            "<subject>Biotechnology</subject>"
            "</subj-group>"
            "</article-categories>"
            "<title-group>"
            "<article-title>Conocimientos de los pediatras sobre la laringomalacia: ¿siempre es un proceso banal?</article-title>"
            '<trans-title-group xml:lang="en">'
            "<trans-title>Pediatrician knowledge about laryngomalacia: is it always a banal process?</trans-title>"
            "</trans-title-group>"
            "</title-group>"
            "<contrib-group>"
            '<contrib contrib-type="author">'
            '<contrib-id contrib-id-type="orcid">0000-0001-8528-2091</contrib-id>'
            "<name>"
            "<surname>Einstein</surname>"
            "<given-names>Albert</given-names>"
            "</name>"
            "</contrib>"
            '<contrib contrib-type="author">'
            '<contrib-id contrib-id-type="lattes">4760273612238540</contrib-id>'
            "<name>"
            "<surname>Meneghini</surname>"
            "<given-names>Rogerio</given-names>"
            "</name>"
            "</contrib>"
            "</contrib-group>"
            "</article-meta>"
            "</front>"
            "</article>"
        ).encode("utf-8")
        result = get_xml_rsps(document)
        self.assertEqual(expected, result)


class TestSetupArticlePipe(TestCase):
    def test_SetupArticlePipe(self):
        data = None, None
        _raw, _xml = SetupArticlePipe().transform(data)
        self.assertEqual("sps-1.4", _xml.get("specific-use"))
        self.assertEqual("1.0", _xml.get("dtd-version"))


class TestXMLClosePipe(TestCase):
    def test_XMLClosePipe(self):
        data = None, etree.fromstring("<article/>")
        _xml = XMLClosePipe().transform(data)
        expected = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            "<article/>"
        ).encode("utf-8")
        self.assertEqual(expected, _xml)

class TestXMLFontFaceSymbolPipe(TestCase):
    def test_XMLFontFaceSymbolPipe(self):
        data = None, etree.fromstring(
            '<article>'
            '<font-face-symbol face="Symbol">£</font-face-symbol>'
            '<font-face-symbol face="Symbol">¨</font-face-symbol>'
            '<font-face-symbol face="Symbol">!</font-face-symbol>'
            '</article>'
        )
        
        _raw, _xml = XMLFontFaceSymbolPipe().transform(data=data)
        expected = etree.fromstring(
            '<article>'
            '≤'
            '♦'
            '!'
            '</article>'
        )
        
        self.assertEqual(etree.tostring(expected), etree.tostring(_xml))

    def test_XMLFontFaceSymbolPipe_no_replacements(self):
        data = None, etree.fromstring(
            '<article>'
            '<font-face-symbol face="Symbol">!</font-face-symbol>'
            '</article>'
        )
        
        _raw, _xml = XMLFontFaceSymbolPipe().transform(data=data)
        
        expected = etree.fromstring(
            '<article>'
            '!'
            '</article>'
        )
        
        self.assertEqual(etree.tostring(expected), etree.tostring(_xml))

    def test_XMLFontFaceSymbolPipe_empty(self):
        data = None, etree.fromstring('<article></article>')
        
        _raw, _xml = XMLFontFaceSymbolPipe().transform(data=data)
        
        expected = etree.fromstring('<article></article>')
        
        self.assertEqual(etree.tostring(expected), etree.tostring(_xml))


class TestXMLSubArticlePipe(TestCase):
    def _make_raw(self, section=None, translated_titles=None, translated_abstracts=None, keywords_groups=None):
        raw = MagicMock()
        raw.section = section
        raw.translated_titles = translated_titles
        raw.translated_abstracts = translated_abstracts

        titles = {}
        if translated_titles:
            for item in translated_titles:
                titles[item["language"]] = item["text"]
        raw.get_article_title = MagicMock(side_effect=lambda lang: titles.get(lang))

        abstracts = {}
        if translated_abstracts:
            for item in translated_abstracts:
                abstracts[item["language"]] = item["text"]
        raw.get_abstract = MagicMock(side_effect=lambda lang: abstracts.get(lang))

        kw_groups = keywords_groups or {}
        raw.get_keywords_group = MagicMock(side_effect=lambda lang: kw_groups.get(lang))
        return raw

    def test_transform_subarticle_without_lang_and_abstracts(self):
        """Test that sub-articles without xml:lang don't crash and skip empty abstract."""
        xml_body = (
            '<body>'
            '<sub-article article-type="translation">'
            '<body><p>Content</p></body>'
            '</sub-article>'
            '</body>'
        )
        raw = self._make_raw(translated_abstracts=[{"language": "en", "text": "Abstract"}])
        raw.xml_body = xml_body
        xml = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0"/>'
        )
        data = raw, xml
        result_raw, result_xml = XMLSubArticlePipe().transform(data)
        # Should not raise TypeError
        sub = result_xml.find(".//sub-article")
        self.assertIsNotNone(sub)
        # No abstract should be created since get_abstract(None) returns None
        abstract = sub.find(".//abstract")
        self.assertIsNone(abstract)

    def test_transform_subarticle_with_lang_and_abstracts(self):
        """Test that sub-articles with xml:lang still set the lang attribute properly."""
        xml_body = (
            '<body>'
            '<sub-article article-type="translation" xml:lang="en">'
            '<body><p>Content</p></body>'
            '</sub-article>'
            '</body>'
        )
        raw = self._make_raw(translated_abstracts=[{"language": "en", "text": "Abstract"}])
        raw.xml_body = xml_body
        xml = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0"/>'
        )
        data = raw, xml
        result_raw, result_xml = XMLSubArticlePipe().transform(data)
        sub = result_xml.find(".//sub-article")
        self.assertIsNotNone(sub)
        abstract = sub.find(".//abstract")
        self.assertIsNotNone(abstract)
        self.assertEqual("en", abstract.get("{http://www.w3.org/XML/1998/namespace}lang"))

    def test_transform_subarticle_without_lang_and_titles(self):
        """Test that sub-articles without xml:lang skip empty title-group."""
        xml_body = (
            '<body>'
            '<sub-article article-type="translation">'
            '<body><p>Content</p></body>'
            '</sub-article>'
            '</body>'
        )
        raw = self._make_raw(translated_titles=[{"language": "en", "text": "Title"}])
        raw.xml_body = xml_body
        xml = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0"/>'
        )
        data = raw, xml
        result_raw, result_xml = XMLSubArticlePipe().transform(data)
        sub = result_xml.find(".//sub-article")
        self.assertIsNotNone(sub)
        # No title should be created since get_article_title(None) returns None
        title = sub.find(".//article-title")
        self.assertIsNone(title)

    def test_transform_subarticle_with_lang_and_titles(self):
        """Test that sub-articles with xml:lang create title-group with lang attribute."""
        xml_body = (
            '<body>'
            '<sub-article article-type="translation" xml:lang="en">'
            '<body><p>Content</p></body>'
            '</sub-article>'
            '</body>'
        )
        raw = self._make_raw(translated_titles=[{"language": "en", "text": "Title"}])
        raw.xml_body = xml_body
        xml = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0"/>'
        )
        data = raw, xml
        result_raw, result_xml = XMLSubArticlePipe().transform(data)
        sub = result_xml.find(".//sub-article")
        self.assertIsNotNone(sub)
        title = sub.find(".//article-title")
        self.assertIsNotNone(title)
        self.assertEqual("en", title.get("{http://www.w3.org/XML/1998/namespace}lang"))

    def test_transform_subarticle_without_lang_and_keywords(self):
        """Test that sub-articles without xml:lang don't crash when keywords exist."""
        xml_body = (
            '<body>'
            '<sub-article article-type="translation">'
            '<body><p>Content</p></body>'
            '</sub-article>'
            '</body>'
        )
        raw = self._make_raw(keywords_groups={"en": ["kw1", "kw2"]})
        raw.xml_body = xml_body
        xml = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0"/>'
        )
        data = raw, xml
        result_raw, result_xml = XMLSubArticlePipe().transform(data)
        sub = result_xml.find(".//sub-article")
        self.assertIsNotNone(sub)
        # No kwd-group since get_keywords_group(None) returns None
        kwd_group = sub.find(".//kwd-group")
        self.assertIsNone(kwd_group)

    def test_transform_subarticle_with_lang_and_keywords(self):
        """Test that sub-articles with xml:lang create kwd-group with lang attribute."""
        xml_body = (
            '<body>'
            '<sub-article article-type="translation" xml:lang="en">'
            '<body><p>Content</p></body>'
            '</sub-article>'
            '</body>'
        )
        raw = self._make_raw(keywords_groups={"en": ["kw1", "kw2"]})
        raw.xml_body = xml_body
        xml = etree.fromstring(
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0"/>'
        )
        data = raw, xml
        result_raw, result_xml = XMLSubArticlePipe().transform(data)
        sub = result_xml.find(".//sub-article")
        self.assertIsNotNone(sub)
        kwd_group = sub.find(".//kwd-group")
        self.assertIsNotNone(kwd_group)
        self.assertEqual("en", kwd_group.get("{http://www.w3.org/XML/1998/namespace}lang"))


class TestXMLCheckArticleLanguagePipe(TestCase):
    """
    Psicologia USP, v. 18, n. 2, 2007 (psi, S1678-51772007000200001): editorial
    em português (v040), sem título e sem resumo na base, convertido como "es"
    """

    XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"

    def _get_lang(self, article_titles, detected, xml_lang=' xml:lang="pt"'):
        raw = MagicMock(article_titles=article_titles, abstracts=[])
        xml = get_tree(
            f"<article{xml_lang}><front><article-meta/></front></article>"
        )
        with patch(
            "scielo_classic_website.spsxml.sps_xml_pipes.get_node_text_language_code",
            return_value=detected,
        ):
            XMLCheckArticleLanguagePipe().transform((raw, xml))
        return xml.get(self.XML_LANG)

    def test_registered_language_is_kept_without_title_and_abstract(self):
        self.assertEqual("pt", self._get_lang([], detected="es"))

    def test_language_is_detected_if_it_is_not_registered(self):
        self.assertEqual("es", self._get_lang([], detected="es", xml_lang=""))

    def test_language_is_still_detected_with_title_and_no_abstract(self):
        titles = [{"text": "The title", "language": "en"}]
        self.assertEqual("en", self._get_lang(titles, detected="en"))
