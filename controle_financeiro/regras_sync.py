"""Sincroniza a aba 'Regras' da planilha com as regras de classificação.

O conhecimento de quem é cada pagador ("este prestador a empresa reembolsa",
"esta cobrança é o plano de saúde") não pode
viver só em botão do Telegram, um por vez. Ele mora numa aba, que dá pra
escrever em lote, revisar e desfazer apagando a linha.

Prioridade: correção do dono pelo botão (200) > regra da planilha (150) >
regra aprendida do histórico (100). Quem clicou manda.
"""
from controle_financeiro.models import Categoria, Regra
from controle_financeiro.normalizacao import normalizar_estabelecimento

PRIORIDADE_PLANILHA = 150
ORIGEM = "planilha"


def sincronizar_regras(sessao, linhas: list) -> int:
    """`linhas`: [{"padrao": ..., "classificacao": ...}]. A aba manda: regra
    desta origem que sumiu da aba é apagada. Regra de outra origem (o botão do
    dono, o histórico) não é tocada."""
    vistos, gravadas = set(), 0
    for ln in linhas or []:
        padrao = normalizar_estabelecimento((ln or {}).get("padrao") or "")
        nome = ((ln or {}).get("classificacao") or "").strip()
        if not padrao or not nome:
            continue
        cat = sessao.query(Categoria).filter_by(nome=nome).one_or_none()
        if cat is None:
            cat = Categoria(nome=nome); sessao.add(cat); sessao.flush()
        regra = (sessao.query(Regra)
                 .filter_by(padrao=padrao, origem=ORIGEM).one_or_none())
        if regra is None:
            regra = Regra(padrao=padrao, categoria_id=cat.id,
                          prioridade=PRIORIDADE_PLANILHA, origem=ORIGEM)
            sessao.add(regra)
        else:
            regra.categoria_id = cat.id
            regra.prioridade = PRIORIDADE_PLANILHA
        vistos.add(padrao)
        gravadas += 1

    for regra in sessao.query(Regra).filter_by(origem=ORIGEM).all():
        if regra.padrao not in vistos:
            sessao.delete(regra)
    sessao.commit()
    return gravadas
