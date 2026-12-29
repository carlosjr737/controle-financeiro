"""Palpite fraco nao vira classificacao em lugar nenhum.

28/12, em producao: o fallback de IA chutou "Ifood" para uma loja de pecas de
moto (R$ 2.000), uma de pelicula (R$ 625) e outras duas, e "Criptomoedas" para
um pagamento de R$ 85. Os quatro ja estavam ESCRITOS na aba Fatura Dez com o
selo OF, somando na linha de Ifood da DRE.

Causa: o robo escrevia o chute da IA (confianca 0.5) com o mesmo peso de uma
regra. Agora so escreve o que sabe por regra. O gasto continua aparecendo na
planilha — o que fica em branco e a CLASSIFICACAO, ate alguem confirmar.
Melhor nao somado do que somado errado.
"""
from controle_financeiro.db import criar_engine, criar_sessao, Base
from controle_financeiro.models import Categoria, Transacao
from controle_financeiro.dre_fatura import linhas_para_fatura, CONFIANCA_MINIMA
from controle_financeiro.revisao import transacoes_para_revisar


def _sessao():
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); return criar_sessao(e)


def _tx(s, nome, valor, confianca, cat_nome):
    cat = s.query(Categoria).filter_by(nome=cat_nome).one_or_none()
    if cat is None:
        cat = Categoria(nome=cat_nome); s.add(cat); s.flush()
    s.add(Transacao(id_externo=nome, estabelecimento=nome, valor=valor,
                    data="2026-12-14", tipo="cartao", mes_competencia="2026-12",
                    status_classificacao="sugerida", confianca=confianca,
                    categoria_id=cat.id))
    s.commit()


def test_chute_da_ia_vai_pra_planilha_sem_classificacao():
    s = _sessao()
    _tx(s, "WESTSIDE MOTOS", 2000.0, 0.5, "Ifood")     # confiança de chute
    linha = linhas_para_fatura(s, "2026-12")[0]
    assert linha["estabelecimento"] == "WESTSIDE MOTOS"
    assert linha["valor"] == 2000.0                     # o gasto NÃO some
    assert linha["classificacao"] == ""                 # mas não entra no Ifood


def test_regra_continua_escrevendo_normalmente():
    s = _sessao()
    _tx(s, "IFOODCOM AGENCIA", 70.0, 1.0, "Ifood")
    assert linhas_para_fatura(s, "2026-12")[0]["classificacao"] == "Ifood"


def test_palpite_do_historico_tambem_vale():
    s = _sessao()
    _tx(s, "ALMANARA RESTAURANTES", 267.0, CONFIANCA_MINIMA, "Restaurantes")
    assert linhas_para_fatura(s, "2026-12")[0]["classificacao"] == "Restaurantes"


def test_a_fila_nao_mostra_chute_como_sugestao():
    s = _sessao()
    _tx(s, "BH PELICULAS", 625.0, 0.5, "Ifood")
    item = transacoes_para_revisar(s, "2026-12")[0]
    assert item["estabelecimento"] == "BH PELICULAS"
    assert item["categoria_nome"] is None       # sem palpite, em vez de errado


def test_a_fila_mostra_palpite_que_veio_de_regra():
    s = _sessao()
    _tx(s, "ALMANARA RESTAURANTES", 267.0, 0.7, "Restaurantes")
    assert transacoes_para_revisar(s, "2026-12")[0]["categoria_nome"] == "Restaurantes"
