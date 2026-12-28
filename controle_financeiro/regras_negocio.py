_CATEGORIAS_TRANSFERENCIA = {"transferência", "transferencia", "movimentação interna"}

def eh_estorno(valor: float, classificacao: str | None) -> bool:
    if classificacao and classificacao.strip().lower() == "estornado":
        return True
    return False

def eh_transferencia_interna(estabelecimento: str, categoria: str | None) -> bool:
    cat = (categoria or "").strip().lower()
    return cat in _CATEGORIAS_TRANSFERENCIA


def eh_pagamento_fatura(descricao: str | None) -> bool:
    return "pagamento recebido" in (descricao or "").strip().lower()


NOME_PGTO_FATURA = "PGTO FATURA"

def eh_categoria_pagamento(nome: str | None) -> bool:
    return (nome or "").strip().upper() == NOME_PGTO_FATURA


def eh_pagamento_cartao_conta(descricao: str | None) -> bool:
    """Saída da conta corrente pra pagar o cartão (débito automático ou Pix).
    Excluída do gasto pra não contar em dobro com as compras do cartão."""
    d = (descricao or "").strip().lower()
    return ("pagamento para banco xp" in d) or ("pagamento de fatura" in d)


def eh_entrada(tipo: str | None, valor: float) -> bool:
    """Dinheiro que ENTROU: crédito da conta corrente (salário, depósito, Pix
    recebido, reembolso), gravado com valor negativo.

    Estorno de cartão também é negativo e NÃO é entrada: é compra devolvida, e
    continua abatendo o gasto do mês na aba Fatura.
    """
    return (tipo or "") == "conta" and valor < 0


def eh_reembolso(categoria_nome: str | None) -> bool:
    """Categoria de reembolso (ex.: 'Reembolso DK').

    O dono paga fornecedores pela conta pessoal e recebe de volta. As duas
    pernas levam a mesma categoria e vão as duas pra aba Fatura — a saída
    positiva, a volta negativa — então a linha da DRE fecha em zero: não é gasto
    dele nem ganho dele.
    """
    return "reembolso" in (categoria_nome or "").strip().lower()
