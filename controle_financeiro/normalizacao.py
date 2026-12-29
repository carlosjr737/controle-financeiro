import re
import unicodedata

# Prefixos de adquirencia/gateway que poluem o nome do estabelecimento.
# So valem quando SEPARADOS do nome por "*" ou espaco: colados, eles comiam
# letras de verdade ("MCDONALD39S" virava "DONALD39S", "Pgto fatura" virava
# "TO FATURA", "DL" sozinho virava chave vazia).
_SIGLAS = r"DL|MP|MC|EBN|EC|PG|IFD|STB|TB"
_PREFIXOS = re.compile(
    rf"^(?:(?:{_SIGLAS})\s*\*\s*|(?:{_SIGLAS})\s+|PARC=\d*\s*\*?\s*)",
    re.IGNORECASE)

def _sem_acento(texto: str) -> str:
    """Acento não pode decidir se uma regra casa. O banco escreve
    "TRANSFERÊNCIA" e quem digita a regra na aba escreve "TRANSFERENCIA": na
    tela os dois são iguais, e a regra silenciosamente não pegava nada.
    Como padrão e descrição passam os dois por aqui, continuam casando."""
    nfkd = unicodedata.normalize("NFKD", texto or "")
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def normalizar_estabelecimento(texto: str) -> str:
    s = _sem_acento(texto).strip().upper()
    s = re.sub(r"\s+", " ", s)
    anterior = None
    while anterior != s:                 # remove prefixos encadeados
        anterior = s
        s = _PREFIXOS.sub("", s).strip()
    s = re.sub(r"\s+", " ", s)
    return s
