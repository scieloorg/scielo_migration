"""
Caracteres do Windows-1252 em textos tratados como ISO-8859-1.

As bases ISIS e os HTML do site clássico têm aspas, apóstrofos, travessões e
reticências digitados no Windows. Em ISO-8859-1, os bytes 0x80 a 0x9F são
caracteres de controle, sem representação visual: "d’Ecléa" vira
"d\\x92Ecléa". O mesmo ocorre com as entidades numéricas de 128 a 159
(ex.: "&#146;"), que o lxml converte nos mesmos caracteres de controle.
"""

import re

CP1252_CHARS = {
    code: bytes([code]).decode("cp1252")
    for code in range(0x80, 0xA0)
    # posições sem caractere no Windows-1252
    if code not in (0x81, 0x8D, 0x8F, 0x90, 0x9D)
}

_CP1252_RE = re.compile(
    r"(?P<char>[\x80-\x9f])"
    r"|&#0*(?P<dec>1(?:2[89]|[345]\d))(?:;|(?!\d))"
    r"|&#[xX]0*(?P<hex>[89][0-9a-fA-F])(?:;|(?![0-9a-fA-F]))"
)


def _get_cp1252_char(match):
    if match["char"]:
        code = ord(match["char"])
    elif match["dec"]:
        code = int(match["dec"])
    else:
        code = int(match["hex"], 16)
    return CP1252_CHARS.get(code, match[0])


def fix_cp1252_chars(text):
    """
    Troca os caracteres de controle (U+0080 a U+009F) e as entidades numéricas
    equivalentes pelos caracteres correspondentes do Windows-1252

    >>> fix_cp1252_chars("d\\x92Ecléa &#147;x&#148;")
    'd’Ecléa “x”'
    """
    if not text:
        return text
    return _CP1252_RE.sub(_get_cp1252_char, text)
