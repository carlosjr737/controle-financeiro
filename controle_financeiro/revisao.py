from sqlalchemy import func
from controle_financeiro.models import Transacao, Categoria

def reclassificar_pendentes(sessao, classificador, mes: str, limite: int = 8) -> int:
    """Re-roda o classificador nos pendentes do mês (útil quando a IA é ligada).
    Limitado por execução pra caber no tempo da função serverless."""
    pend = (sessao.query(Transacao)
            .filter(Transacao.mes_competencia == mes,
                    Transacao.status_classificacao == "pendente")
            .order_by(Transacao.id.desc()).limit(limite).all())
    n = 0
    for t in pend:
        r = classificador.classificar(t.estabelecimento)
        if r.categoria_nome:
            cat = sessao.query(Categoria).filter_by(nome=r.categoria_nome).one_or_none()
            t.categoria_id = cat.id if cat else None
            t.status_classificacao = "sugerida"
            t.confianca = r.confianca
            n += 1
    sessao.commit()
    return n

def categorias_frequentes(sessao, n: int = 6) -> list:
    q = (sessao.query(Categoria.id, Categoria.nome)
         .join(Transacao, Transacao.categoria_id == Categoria.id)
         .group_by(Categoria.id, Categoria.nome)
         .order_by(func.count(Transacao.id).desc()).limit(n))
    return [(cid, nome) for cid, nome in q]

def contar_para_revisar(sessao, mes: str) -> int:
    """Tamanho real da fila de classificação (sem limite de página)."""
    return (sessao.query(Transacao)
            .filter(Transacao.mes_competencia == mes,
                    Transacao.status_classificacao.in_(["sugerida", "pendente"]),
                    Transacao.confianca < 1.0).count())


def transacoes_para_revisar(sessao, mes: str, limite: int = 12) -> list:
    """Itens que valem revisão: confiança < 1.0 (IA/substring/pendente) e ainda
    não confirmados. As regras de alta confiança (1.0) não aparecem."""
    q = (sessao.query(Transacao)
         .filter(Transacao.mes_competencia == mes,
                 Transacao.status_classificacao.in_(["sugerida", "pendente"]),
                 Transacao.confianca < 1.0)
         .order_by(Transacao.id.desc()).limit(limite))
    from controle_financeiro.dre_fatura import CONFIANCA_MINIMA
    itens = []
    for t in q:
        cat = sessao.get(Categoria, t.categoria_id) if t.categoria_id else None
        # chute não aparece como sugestão: um toque distraído no botão viraria
        # regra definitiva em cima de um palpite errado.
        confiavel = cat is not None and (t.confianca or 0) >= CONFIANCA_MINIMA
        itens.append({"id": t.id, "estabelecimento": t.estabelecimento, "data": t.data or "",
                      "valor": abs(t.valor),
                      "categoria_nome": cat.nome if confiavel else None})
    return itens


def transacoes_para_corrigir(sessao, mes: str, termo: str | None = None, limite: int = 12) -> list:
    """Transações do mês pra corrigir (inclui as já classificadas). Filtra por
    termo no estabelecimento, se dado."""
    q = sessao.query(Transacao).filter(
        Transacao.mes_competencia == mes,
        Transacao.status_classificacao != "estorno")
    if termo:
        q = q.filter(Transacao.estabelecimento.ilike(f"%{termo.strip()}%"))
    q = q.order_by(Transacao.id.desc()).limit(limite)
    itens = []
    for t in q:
        cat = sessao.get(Categoria, t.categoria_id) if t.categoria_id else None
        itens.append({"id": t.id, "estabelecimento": t.estabelecimento, "data": t.data or "",
                      "valor": abs(t.valor), "categoria_nome": cat.nome if cat else None})
    return itens


def reclassificar_fila(sessao, classificador, mes: str, limite: int = 500) -> int:
    """Re-roda o classificador na fila inteira do mês (pendente + sugestão
    fraca). Serve pra uma regra nova valer no que já está esperando, em vez de
    só no que chegar amanhã.

    Nunca mexe no que o dono já confirmou: status "confirmada" e confiança 1.0
    ficam de fora pela própria consulta.
    """
    fila = (sessao.query(Transacao)
            .filter(Transacao.mes_competencia == mes,
                    Transacao.status_classificacao.in_(["sugerida", "pendente"]),
                    Transacao.confianca < 1.0)
            .limit(limite).all())
    n = 0
    for t in fila:
        r = classificador.classificar(t.estabelecimento)
        if not r.categoria_nome:
            continue
        cat = sessao.query(Categoria).filter_by(nome=r.categoria_nome).one_or_none()
        if cat is None or (t.categoria_id == cat.id and t.confianca == r.confianca):
            continue
        t.categoria_id = cat.id
        t.status_classificacao = "sugerida"
        t.confianca = r.confianca
        n += 1
    sessao.commit()
    return n
