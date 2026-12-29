"""Alimenta a aba 'Fatura [mês]' (que a DRE soma via SUMIF) sem tocar nas
fórmulas da DRE nem nas linhas manuais. As linhas do sistema levam Status 'OF'
e um id na última coluna, pra deduplicar e atualizar a classificação depois."""
from controle_financeiro.models import Transacao, Categoria
from controle_financeiro.regras_negocio import eh_reembolso

# Abaixo disto é chute (o fallback de IA dá 0.5), e chute não vira
# classificação na planilha: em 28/12 isso pôs R$ 2.825 de peça de moto e
# película na linha de Ifood da DRE. Melhor não somado do que somado errado.
CONFIANCA_MINIMA = 0.7

MESES = ["Jan", "Fev", "Mar", "Abr", "Mai", "Jun", "Jul", "Ago", "Set", "Out", "Nov", "Dez"]

def aba_fatura(mes: str) -> str:
    return f"Fatura {MESES[int(mes[5:7]) - 1]}"

def linhas_para_fatura(sessao, mes: str, incluir_conta: bool = False) -> list[dict]:
    """Gastos do mês pra aba 'Fatura <mês>'.

    `incluir_conta` liga o extrato da conta corrente (Pix, boleto, débito). Fica
    DESLIGADO por padrão de propósito: enquanto houver linha de Pix digitada à
    mão na aba, ligar isso contaria o mesmo gasto duas vezes.
    Exclui estorno e pagamento de fatura. A entrada de dinheiro da conta fica
    fora (vai pra receita), menos o reembolso: ele abate a saída correspondente.
    """
    tipos = ["cartao", "conta"] if incluir_conta else ["cartao"]
    q = (sessao.query(Transacao)
         .filter(Transacao.mes_competencia == mes,
                 Transacao.tipo.in_(tipos),
                 Transacao.status_classificacao.notin_(["estorno", "pagamento"])))
    linhas = []
    for t in q:
        cat = sessao.get(Categoria, t.categoria_id) if t.categoria_id else None
        # entrada de dinheiro na conta fica fora daqui (vai pra receita) — exceto
        # reembolso, que precisa abater a saída que ele pagou por fora.
        if (t.tipo == "conta" and t.valor < 0
                and not eh_reembolso(cat.nome if cat else None)):
            continue
        linhas.append({
            "id_externo": t.id_externo or f"local-{t.id}",
            "data": t.data or "",
            "estabelecimento": t.estabelecimento,
            "portador": t.portador or "",
            "valor": t.valor,   # com sinal: pagamento sai negativo
            "parcela": t.parcela or "",
            "classificacao": (cat.nome if cat and (t.confianca or 0) >= CONFIANCA_MINIMA
                              else ""),
        })
    return linhas

def diff_fatura(linhas_db: list[dict], existentes: dict):
    """existentes: {id_externo: {'row': n, 'classificacao': str}}.
    Retorna (anexar: list[dict], atualizar: list[(row, classificacao)])."""
    anexar, atualizar = [], []
    for ln in linhas_db:
        ex = existentes.get(ln["id_externo"])
        if ex is None:
            anexar.append(ln)
        elif (ex.get("classificacao") or "") != (ln["classificacao"] or ""):
            atualizar.append((ex["row"], ln["classificacao"]))
    return anexar, atualizar


def linhas_para_receita(sessao, mes: str) -> list[dict]:
    """Dinheiro que ENTROU no mês (salário, depósito, reembolso, Pix recebido).

    No banco a entrada fica com valor negativo — aqui ela sai positiva, que é
    como a DRE mostra receita. Pagamento de fatura e reembolso não são receita:
    ficam de fora.
    """
    q = (sessao.query(Transacao)
         .filter(Transacao.mes_competencia == mes,
                 Transacao.tipo == "conta",
                 Transacao.valor < 0,
                 Transacao.status_classificacao.notin_(["estorno", "pagamento"])))
    linhas = []
    for t in q:
        cat = sessao.get(Categoria, t.categoria_id) if t.categoria_id else None
        if eh_reembolso(cat.nome if cat else None):
            continue        # reembolso não é receita: abate o gasto na aba Fatura
        linhas.append({
            "id_externo": t.id_externo or f"local-{t.id}",
            "data": t.data or "",
            "estabelecimento": t.estabelecimento,
            "portador": t.portador or "",
            "valor": abs(t.valor),
            "classificacao": cat.nome if cat else "",
        })
    return linhas
