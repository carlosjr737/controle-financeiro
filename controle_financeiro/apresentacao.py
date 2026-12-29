"""Como o nome de um lançamento aparece nas LISTAS do Telegram.

O banco manda a descrição inteira: "Pix enviado para <nome completo>". As
listas cortavam em 26 caracteres — e o prefixo "Pix enviado para " come 17
deles. Sobravam nove letras do nome. Em todo Pix acontecia o mesmo, sempre no
mesmo ponto, e quem lia não reconhecia a pessoa: o dono chegou a concluir que o
robô não puxava o nome todo (29/12/2026). Pior, vetou uma regra por achar que o
nome real era o pedaço que via na tela.

Aqui o prefixo sai ANTES do corte, e o nome fica com a tela inteira. Isto é
só apresentação: a chave de classificação continua sendo a descrição completa
(normalizar_estabelecimento), senão as regras já gravadas deixariam de casar.
"""
import re

# "Pix enviado para", "Pagamento para", "TED recebida de"... o que vem antes do
# nome em extrato de conta corrente. Só no começo do texto (^).
_PREFIXO_TELA = re.compile(
    r"^(?:"
    r"pix\s+(?:enviado|recebido|devolvido)(?:\s+(?:para|de|a))?"
    r"|pagamento\s+(?:para|a)"
    r"|(?:transferencia|transferência|ted|doc)\s+"
    r"(?:enviada?|recebida?)?(?:\s+(?:para|de|a))?"
    r"|(?:deposito|depósito)(?:\s+(?:recebido|de|para))*"
    r"|debito\s+automatico|débito\s+automático"
    r"|compra\s+no\s+debito|compra\s+no\s+débito"
    r")\s+",
    re.IGNORECASE)


def nome_para_tela(estabelecimento: str, limite: int = 26) -> str:
    """Nome do lançamento pronto pra uma linha de lista, sem o prefixo do banco.

    Corta no `limite` e marca o corte com reticências, pra quem lê saber que
    há mais nome. Se a descrição for SÓ o prefixo, devolve o original: melhor
    um texto estranho do que uma linha sem nome nenhum.
    """
    s = re.sub(r"\s+", " ", (estabelecimento or "")).strip()
    sem_prefixo = _PREFIXO_TELA.sub("", s).strip()
    # "...enviada para A CONTA INVESTIMENTO": o artigo sozinho não é nome
    sem_prefixo = re.sub(r"^(?:a|o|as|os|da|do)\s+", "", sem_prefixo,
                         flags=re.IGNORECASE).strip()
    # sobrou só uma preposição solta (ou nada): o texto era só o prefixo
    if sem_prefixo and sem_prefixo.lower() not in ("para", "de", "a", "do", "da"):
        s = sem_prefixo
    if len(s) > limite:
        return s[:limite - 1].rstrip() + "…"
    return s
