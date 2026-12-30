from unittest import TestCase

from lxml import etree

from scielo_classic_website.models.document import Document
from scielo_classic_website.spsxml.sps_xml_article_meta import (  # XMLArticleMetaSelfUriPipe,; XMLArticleMetaCountsPipe,; XMLBodyPipe,; XMLArticleMetaCitationsPipe,; XMLSubArticlePipe,
    XMLArticleMetaAbstractsPipe,
    XMLArticleMetaAffiliationPipe,
    XMLArticleMetaAuthorNotesPipe,
    XMLArticleMetaElocationInfoPipe,
    XMLArticleMetaHistoryPipe,
    XMLArticleMetaIssueInfoPipe,
    XMLArticleMetaKeywordsPipe,
    XMLArticleMetaPagesInfoPipe,
    XMLArticleMetaPermissionPipe,
    XMLArticleMetaPublicationDatesPipe,
    XMLArticleMetaTitleGroupPipe,
    XMLArticleMetaTranslatedTitleGroupPipe,
    _create_date_element,
)


def tostring(node):
    return etree.tostring(node, encoding="utf-8").decode("utf-8")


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


def _get_document(data):
    for item in data:
        item.update({"v702": [{"_": "path/filename.xml"}]})
    data = {"article": data}
    data.update(_get_journal())
    return Document(data)


class TestXMLArticleMetaAffiliationPipe(TestCase):
    def setUp(self):
        document_data = {
            "v706": [{"_": "f"}],
            "v070": [
                {
                    "p": "Brasil",
                    "c": "São Paulo",
                    "_": "Fundação Getulio Vargas",
                    "1": "Escola de Administração de Empresas de São Paulo",
                    "i": "aff1",
                    "l": "1",
                    "s": "SP",
                    "e": "autor@foo.com",
                }
            ],
        }
        document = _get_document(document_data)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        self.data = document, etree.fromstring(xml)

    def test_transform(self):
        transformed = XMLArticleMetaAffiliationPipe().transform(self.data)
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            '<aff id="aff1">'
            '<institution content-type="orgname">Fundação Getulio Vargas</institution>'
            '<institution content-type="orgdiv1">Escola de Administração de Empresas de São Paulo</institution>'
            "<addr-line>"
            '<named-content content-type="city">São Paulo</named-content>'
            '<named-content content-type="state">SP</named-content>'
            "</addr-line>"
            '<country country="BR">Brasil</country>'
            "<email>autor@foo.com</email>"
            "</aff>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaTitleGroupPipe(TestCase):
    """
    Psicologia USP, v. 18, n. 2, 2007 (psi, S1678-51772007000200001): editorial
    sem título (v012) na base. O título identifica o documento no Pid Provider.
    """

    def _get_title_group(self, h_record, sections=None):
        record = {
            "v706": [{"_": "f"}],
            "v702": [{"_": "path/filename.htm"}],
            "v040": [{"_": "pt"}],
            "v049": [{"_": "PSICOUSP010"}],
            "v071": [{"_": "ed"}],
            "v880": [{"_": "S1678-51772007000200001"}],
        }
        record.update(h_record)
        if sections is None:
            sections = [
                {"_": "", "l": "en", "c": "PSICOUSP010", "t": "Editorial note"},
                {"_": "", "l": "pt", "c": "PSICOUSP010", "t": "Editorial"},
            ]
        data = {"article": [record], "issue": {"v049": sections}}
        data.update(_get_journal())
        document = Document(data)
        xml = etree.fromstring("<article><front><article-meta/></front></article>")
        XMLArticleMetaTitleGroupPipe().transform((document, xml))
        XMLArticleMetaTranslatedTitleGroupPipe().transform((document, xml))
        return tostring(xml.find(".//title-group"))

    def test_registered_title_is_kept(self):
        self.assertEqual(
            "<title-group><article-title>Apresentação</article-title></title-group>",
            self._get_title_group({"v012": [{"_": "Apresentação", "l": "pt"}]}),
        )

    def test_editorial_without_title_gets_section_title(self):
        self.assertEqual(
            "<title-group><article-title>Editorial</article-title></title-group>",
            self._get_title_group({}),
        )

    def test_section_title_is_in_the_document_language(self):
        self.assertEqual(
            "<title-group><article-title>Editorial note</article-title></title-group>",
            self._get_title_group({"v040": [{"_": "en"}]}),
        )

    def test_other_document_types_do_not_get_section_title(self):
        with self.assertLogs(level="WARNING") as logs:
            result = self._get_title_group({"v071": [{"_": "oa"}]})
        self.assertEqual("<title-group/>", result)
        self.assertIn("S1678-51772007000200001", logs.output[0])

    def test_section_not_registered_in_the_document_language(self):
        with self.assertLogs(level="WARNING") as logs:
            result = self._get_title_group({"v040": [{"_": "fr"}]})
        self.assertEqual("<title-group/>", result)
        self.assertIn("S1678-51772007000200001", logs.output[0])

    def test_no_registered_section(self):
        with self.assertLogs(level="WARNING"):
            self.assertEqual("<title-group/>", self._get_title_group({}, sections=[]))


class TestCreateDateElement(TestCase):
    def _get_parts(self, date_text):
        element = _create_date_element("pub-date", {}, date_text)
        return [(node.tag, node.text) for node in element]

    def test_complete_date(self):
        self.assertEqual(
            [("day", "16"), ("month", "09"), ("year", "2019")],
            self._get_parts("20190916"),
        )

    def test_unknown_day_keeps_month_and_year(self):
        self.assertEqual(
            [("month", "09"), ("year", "2009")], self._get_parts("20090900")
        )

    def test_unknown_month_and_day_keeps_year(self):
        self.assertEqual([("year", "2005")], self._get_parts("20050000"))

    def test_unknown_month_discards_day(self):
        self.assertEqual([("year", "2005")], self._get_parts("20050015"))

    def test_date_without_day_or_month(self):
        self.assertEqual(
            [("month", "09"), ("year", "2009")], self._get_parts("200909")
        )
        self.assertEqual([("year", "2009")], self._get_parts("2009"))

    def test_not_numeric_part_keeps_the_valid_ones(self):
        self.assertEqual(
            [("month", "09"), ("year", "2009")], self._get_parts("200909xx")
        )

    def test_invalid_year_has_no_parts(self):
        self.assertEqual([], self._get_parts("00000916"))

    def test_no_date(self):
        self.assertIsNone(_create_date_element("pub-date", {}, None))


class TestIssueYearIsNotReplacedByProcessingYear(TestCase):
    """
    Psicologia USP, v. 18, n. 2, 2007 (psi, S1678-51772007000200005):
    processado em 2008. O ano do fascículo identifica o artigo no Pid Provider
    e não pode ser trocado pelo ano do processamento.
    """

    def test_collection_date_has_issue_year(self):
        document = _get_document(
            [
                {"v706": [{"_": "o"}], "v091": [{"_": "20080115"}]},
                {"v706": [{"_": "f"}], "v065": [{"_": "20070600"}]},
            ]
        )
        xml = etree.fromstring("<article><front><article-meta/></front></article>")

        XMLArticleMetaPublicationDatesPipe().transform((document, xml))

        self.assertEqual(
            "2007", xml.findtext(".//pub-date[@date-type='collection']/year")
        )
        self.assertEqual("2008", xml.findtext(".//pub-date[@date-type='pub']/year"))


class TestXMLArticleMetaPublicationDatesPipe(TestCase):
    def setUp(self):
        # https://articlemeta.scielo.org/api/v1/article/?collection=scl&code=S0103-20032019000300379
        document_data = {
            "v706": [{"_": "f"}],
            "v065": [{"_": "20190000"}],
            "v223": [{"_": "20190916"}],
        }
        document = _get_document(document_data)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        self.data = document, etree.fromstring(xml)

    def test_transform(self):
        transformed = XMLArticleMetaPublicationDatesPipe().transform(self.data)
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            '<pub-date publication-format="electronic" date-type="pub">'
            "<day>16</day>"
            "<month>09</month>"
            "<year>2019</year>"
            "</pub-date>"
            '<pub-date publication-format="electronic" date-type="collection">'
            "<year>2019</year>"
            "</pub-date>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaProcessingDatePipe(TestCase):
    def setUp(self):
        # https://articlemeta.scielo.org/api/v1/article/?collection=scl&code=S0103-20032019000300379
        document_data = [
            {
                "v706": [{"_": "o"}],
                "v091": [{"_": "20190916"}],
            },
            {
                "v706": [{"_": "f"}],
                "v065": [{"_": "20190000"}],
            },
        ]
        document = _get_document(document_data)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        self.data = document, etree.fromstring(xml)

    def test_transform(self):
        transformed = XMLArticleMetaPublicationDatesPipe().transform(self.data)
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            '<pub-date publication-format="electronic" date-type="pub">'
            "<day>16</day>"
            "<month>09</month>"
            "<year>2019</year>"
            "</pub-date>"
            '<pub-date publication-format="electronic" date-type="collection">'
            "<year>2019</year>"
            "</pub-date>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaIssueInfoPipe(TestCase):
    def _get_document(self, document_data=None):
        document_data_default = {
            "v706": [{"_": "f"}],
            "v031": [{"_": "4"}],
            "v032": [{"_": "1"}],
            "v132": [{"_": "B"}],
        }
        document = _get_document(document_data or document_data_default)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        return document, etree.fromstring(xml)

    def test_transform_v4n1sB(self):
        transformed = XMLArticleMetaIssueInfoPipe().transform(self._get_document())
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "<volume>4</volume>"
            "<issue>1</issue>"
            "<supplement>B</supplement>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)

    def test_transform_v4(self):
        d = {
            "v706": [{"_": "f"}],
            "v031": [{"_": "4"}]
        ,}
        transformed = XMLArticleMetaIssueInfoPipe().transform(self._get_document(d))
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "<volume>4</volume>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)

    def test_transform_n2(self):
        d = {
            "v706": [{"_": "f"}],
            "v032": [{"_": "2"}]}
        transformed = XMLArticleMetaIssueInfoPipe().transform(self._get_document(d))
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "<issue>2</issue>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)

    def test_transform_n2s0(self):
        d = {
            "v706": [{"_": "f"}],
            "v032": [{"_": "2"}], "v132": [{"_": "0"}]}
        transformed = XMLArticleMetaIssueInfoPipe().transform(self._get_document(d))
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "<issue>2</issue>"
            "<supplement>0</supplement>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)

    def test_transform_v2s1(self):
        d = {
            "v706": [{"_": "f"}],
            "v031": [{"_": "2"}], "v132": [{"_": "1"}]}
        transformed = XMLArticleMetaIssueInfoPipe().transform(self._get_document(d))
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "<volume>2</volume>"
            "<supplement>1</supplement>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)

    def test_transform_aop(self):
        d = {
            "v706": [{"_": "f"}],
            "v032": [{"_": "ahead"}],
        }
        transformed = XMLArticleMetaIssueInfoPipe().transform(self._get_document(d))
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta/>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaElocationInfoPipe(TestCase):
    def _get_document(self, document_data=None):
        document_data_default = {
            "v706": [{"_": "f"}],
            "v014": [{"e": "44444"}],
        }
        document = _get_document(document_data or document_data_default)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        return document, etree.fromstring(xml)

    def test_transform(self):
        transformed = XMLArticleMetaElocationInfoPipe().transform(self._get_document())
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "<elocation-id>44444</elocation-id>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaPagesInfoPipe(TestCase):
    def _get_document(self, document_data=None):
        document_data_default = {
            "v706": [{"_": "f"}],
            "v014": [{"f": "4", "l": "9", "s": "a"}],
        }
        document = _get_document(document_data or document_data_default)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        return document, etree.fromstring(xml)

    def test_transform(self):
        transformed = XMLArticleMetaPagesInfoPipe().transform(self._get_document())
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            '<fpage seq="a">4</fpage>'
            "<lpage>9</lpage>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaHistoryPipe(TestCase):
    def _get_document(self, document_data=None):
        document_data_default = {
            "v706": [{"_": "f"}],
            "v112": [{"_": "20200220"}],
            "v116": [{"_": "20200515"}],
            "v114": [{"_": "20200905"}],
        }
        document = _get_document(document_data or document_data_default)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        return document, etree.fromstring(xml)

    def test_transform(self):
        transformed = XMLArticleMetaHistoryPipe().transform(self._get_document())
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "<history>"
            '<date date-type="received">'
            "<day>20</day><month>02</month><year>2020</year>"
            "</date>"
            '<date date-type="rev-recd">'
            "<day>15</day><month>05</month><year>2020</year>"
            "</date>"
            '<date date-type="accepted">'
            "<day>05</day><month>09</month><year>2020</year>"
            "</date>"
            "</history>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaAbstractsPipe(TestCase):
    def _get_document(self, document_data=None):
        document_data_default = {
            "v706": [{"_": "f"}],
            "v083": [
                {"_": "Resumo", "l": "pt"},
                {"_": "Resumen", "l": "es"},
                {"_": "Abstract", "l": "en"},
            ],
        }
        document = _get_document(document_data or document_data_default)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        return document, etree.fromstring(xml)

    def test_transform(self):
        transformed = XMLArticleMetaAbstractsPipe().transform(self._get_document())
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "<abstract><p>Resumo</p></abstract>"
            '<trans-abstract xml:lang="es"><p>Resumen</p></trans-abstract>'
            '<trans-abstract xml:lang="en"><p>Abstract</p></trans-abstract>'
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaKeywordsPipe(TestCase):
    def _get_document(self, document_data=None):
        document_data_default = {
            "v706": [{"_": "f"}],
            "v85": [
                {"_": "", "d": "nd", "i": "1"},
                {
                    "_": "",
                    "s": "growth and development",
                    "k": "lung",
                    "i": "1",
                    "l": "en",
                    "t": "m",
                },
                {"l": "en", "_": "", "t": "m", "k": "nutrition disorders", "i": "1"},
                {"l": "en", "_": "", "t": "m", "k": "Wistar rats", "i": "1"},
                {"_": "", "d": "nd", "i": "2"},
                {
                    "_": "",
                    "s": "crescimento",
                    "k": "pulm\u00e3o",
                    "i": "2",
                    "l": "pt",
                    "t": "m",
                },
                {
                    "l": "pt",
                    "_": "",
                    "t": "m",
                    "k": "transtornos nutricionais",
                    "i": "2",
                },
                {"l": "pt", "_": "", "t": "m", "k": "ratos wistar", "i": "2"},
            ],
        }
        document = _get_document(document_data or document_data_default)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        return document, etree.fromstring(xml)

    def test_transform(self):
        transformed = XMLArticleMetaKeywordsPipe().transform(self._get_document())
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            '<kwd-group xml:lang="en" kwd-group-type="author-generated">'
            "<kwd>lung, growth and development</kwd>"
            "<kwd>nutrition disorders</kwd>"
            "<kwd>Wistar rats</kwd>"
            "</kwd-group>"
            '<kwd-group xml:lang="pt" kwd-group-type="author-generated">'
            "<kwd>pulmão, crescimento</kwd>"
            "<kwd>transtornos nutricionais</kwd>"
            "<kwd>ratos wistar</kwd>"
            "</kwd-group>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaPermissionPipe(TestCase):
    def _get_document(self, document_data=None):
        document_data_default = {
            "v706": [{"_": "f"}],
            "v85": [
                {"_": "", "d": "nd", "i": "1"},
                {
                    "_": "",
                    "s": "growth and development",
                    "k": "lung",
                    "i": "1",
                    "l": "en",
                    "t": "m",
                },
                {"l": "en", "_": "", "t": "m", "k": "nutrition disorders", "i": "1"},
                {"l": "en", "_": "", "t": "m", "k": "Wistar rats", "i": "1"},
                {"_": "", "d": "nd", "i": "2"},
                {
                    "_": "",
                    "s": "crescimento",
                    "k": "pulm\u00e3o",
                    "i": "2",
                    "l": "pt",
                    "t": "m",
                },
                {
                    "l": "pt",
                    "_": "",
                    "t": "m",
                    "k": "transtornos nutricionais",
                    "i": "2",
                },
                {"l": "pt", "_": "", "t": "m", "k": "ratos wistar", "i": "2"},
            ],
        }
        document = _get_document(document_data or document_data_default)
        xml = (
            '<!DOCTYPE article PUBLIC "-//NLM//DTD JATS (Z39.96) '
            'Journal Publishing DTD v1.0 20120330//EN" '
            '"JATS-journalpublishing1.dtd">\n'
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        return document, etree.fromstring(xml)

    def test_transform(self):
        transformed = XMLArticleMetaPermissionPipe().transform(self._get_document())
        expected = (
            '<article xmlns:xlink="http://www.w3.org/1999/xlink" '
            'specific-use="sps-1.4" dtd-version="1.0">'
            "<front>"
            "<article-meta>"
            '<kwd-group xml:lang="en" kwd-group-type="author-generated">'
            "<kwd>lung, growth and development</kwd>"
            "<kwd>nutrition disorders</kwd>"
            "<kwd>Wistar rats</kwd>"
            "</kwd-group>"
            '<kwd-group xml:lang="pt" kwd-group-type="author-generated">'
            "<kwd>pulmão, crescimento</kwd>"
            "<kwd>transtornos nutricionais</kwd>"
            "<kwd>ratos wistar</kwd>"
            "</kwd-group>"
            "</article-meta>"
            "</front>"
            "</article>"
        )
        result = tostring(transformed[1])
        self.assertEqual(expected, result)


class TestXMLArticleMetaAuthorNotesPipe(TestCase):
    def _transform(self, xml_str):
        xml = get_tree(xml_str)
        XMLArticleMetaAuthorNotesPipe().transform((None, xml))
        return xml

    def test_transform_creates_author_notes_with_corresp(self):
        xml = self._transform(
            "<article><front><article-meta><contrib-group/></article-meta></front>"
            "<back><corresp>c</corresp></back></article>"
        )
        self.assertEqual(
            tostring(xml.find("./front/article-meta")),
            "<article-meta><contrib-group/>"
            "<author-notes><corresp>c</corresp></author-notes></article-meta>",
        )

    def test_transform_reuses_existing_author_notes(self):
        xml = self._transform(
            "<article><front><article-meta><contrib-group/></article-meta></front>"
            "<back><author-notes><fn>f</fn></author-notes>"
            "<corresp>c</corresp></back></article>"
        )
        self.assertEqual(len(xml.xpath(".//author-notes")), 1)
        self.assertEqual(
            tostring(xml.find("./front/article-meta")),
            "<article-meta><contrib-group/>"
            "<author-notes><fn>f</fn><corresp>c</corresp></author-notes>"
            "</article-meta>",
        )

    def test_transform_merges_multiple_author_notes(self):
        xml = self._transform(
            "<article><front><article-meta><contrib-group/></article-meta></front>"
            "<body><author-notes><fn>f1</fn></author-notes></body>"
            "<back><author-notes><fn>f2</fn></author-notes>"
            "<corresp>c</corresp></back></article>"
        )
        self.assertEqual(len(xml.xpath(".//author-notes")), 1)
        self.assertEqual(
            tostring(xml.find("./front/article-meta/author-notes")),
            "<author-notes><fn>f1</fn><fn>f2</fn><corresp>c</corresp></author-notes>",
        )
