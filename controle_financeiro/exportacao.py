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
