"""Acento nao pode decidir se uma regra casa ou nao.

29/12/2026, varredura do extrato do ano: o banco escreve "TRANSFERENCIA" com
acento circunflexo ("TRANSFER\u00caNCIA ENVIADA PARA A CONTA INVESTIMENTO"). Um
padrao digitado sem acento na aba Regras nao casava com nenhuma dessas 13
linhas, e o dono nao tinha como descobrir por que: na tela os dois textos
parecem iguais.

Vale pros dois lados — regra com acento tem que casar com descricao sem.
"""
from controle_financeiro.normalizacao import normalizar_estabelecimento as norm


def test_descricao_com_acento_vira_a_mesma_chave_que_sem():
    assert norm("TRANSFERÊNCIA ENVIADA") == norm("TRANSFERENCIA ENVIADA")


def test_cedilha_tambem():
    assert norm("OPERAÇÕES EM BOLSA") == norm("OPERACOES EM BOLSA")
    assert norm("DEVOLUÇÃO TX") == norm("DEVOLUCAO TX")


def test_nome_de_pessoa_com_acento():
    assert norm("Lucas Silva Araújo") == norm("LUCAS SILVA ARAUJO")


def test_a_chave_fica_sem_acento_de_verdade():
    assert norm("TRANSFERÊNCIA") == "TRANSFERENCIA"
    assert norm("Pix enviado para José") == "PIX ENVIADO PARA JOSE"


def test_nao_estraga_o_que_ja_funcionava():
    assert norm("DL *UBERRIDES") == "UBERRIDES"
    assert norm("PARC=103OMEGA AUTO PECAS") == "OMEGA AUTO PECAS"


def test_regra_gravada_com_acento_continua_valendo():
    """A regra que ja estava no banco (padrao com acento) nao pode virar regra
    orfa quando a chave da descricao passa a sair sem acento."""
    from controle_financeiro.db import criar_engine, criar_sessao, Base
    from controle_financeiro.models import Categoria, Regra
    from controle_financeiro.classificador import Classificador
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); s = criar_sessao(e)
    cat = Categoria(nome="Carteira Carlos"); s.add(cat); s.flush()
    s.add(Regra(padrao="TRANSFERÊNCIA ENVIADA", categoria_id=cat.id,
                prioridade=150, origem="planilha"))
    s.commit()
    r = Classificador(s).classificar("TRANSFERÊNCIA ENVIADA PARA A CONTA INVESTIMENTO")
    assert r.categoria_nome == "Carteira Carlos"
    r2 = Classificador(s).classificar("TRANSFERENCIA ENVIADA PARA CONTA INVESTIMENTO")
    assert r2.categoria_nome == "Carteira Carlos"
