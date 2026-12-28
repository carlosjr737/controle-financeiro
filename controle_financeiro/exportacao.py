"""Despejo do extrato cru numa aba da planilha, pra estudo.

Estudar o extrato por print de Telegram não funciona: não cabe, e joga nome de
terceiro em imagem. Numa aba, a análise acontece sobre o dado completo e o dado
pessoal não sai do lugar onde já mora.

Cru de propósito: sem categoria, sem palpite. O valor sai positivo e o sentido
vai em coluna própria, que é o formato mais fácil de somar e filtrar.
"""

CABECALHO = ["Data", "Descrição", "Valor", "Sentido", "id", "Conta"]


def linhas_do_extrato(transacoes: list, conta: str = "") -> list:
    linhas = []
    for t in transacoes or []:
        try:
            valor = abs(float(t.get("amount")))
        except (TypeError, ValueError):
            valor = 0.0
        entrada = (t.get("type") or "").upper() == "CREDIT"
        linhas.append([
            str(t.get("date", ""))[:10],
            t.get("description") or "",
            valor,
            "entrada" if entrada else "saída",
            t.get("id") or "",
            conta,
        ])
    return linhas


TETO_PAGINA = 500        # o que o banco devolve numa consulta só


def _dividir(fonte, ini, fim, cap, profundidade=0):
    """Busca um pedaço; se ele voltar cheio (= cortado no teto), parte no meio.
    Três níveis bastam: 60 dias viram 7 dias, e nenhum mês real tem 500
    lançamentos em uma semana."""
    import datetime as dt
    txs = fonte.buscar_transacoes(ini.isoformat(), fim.isoformat())
    if len(txs) < cap or profundidade >= 3 or ini >= fim:
        return txs
    meio = ini + (fim - ini) / 2
    return (_dividir(fonte, ini, meio, cap, profundidade + 1)
            + _dividir(fonte, meio + dt.timedelta(days=1), fim, cap,
                       profundidade + 1))


def buscar_em_janelas(fonte, desde: str, ate: str, dias: int = 60,
                      cap: int = TETO_PAGINA) -> list:
    """Varre o período em janelas, pra não bater no teto de uma consulta só.

    Uma consulta de 400 dias voltava exatamente 500 lançamentos — o teto, não o
    fim do extrato. Em janelas menores cada consulta volta abaixo do teto, e o
    que repetir na borda é removido pelo id.
    """
    import datetime as dt
    d0 = dt.date.fromisoformat(desde[:10])
    d1 = dt.date.fromisoformat(ate[:10])
    vistos, todas = set(), []
    ini = d0
    while ini <= d1:
        fim = min(ini + dt.timedelta(days=dias - 1), d1)
        for t in _dividir(fonte, ini, fim, cap):
            tid = t.get("id")
            if tid and tid in vistos:
                continue
            if tid:
                vistos.add(tid)
            todas.append(t)
        ini = fim + dt.timedelta(days=1)
    return todas
