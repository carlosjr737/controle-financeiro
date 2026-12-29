"""O palpite por pedaco de nome tem que escolher o padrao MAIS ESPECIFICO.

28/12: "Pagamento para SEGURADORA XPTO" foi classificado como Ifood e "Rendimento
automatico" como Renda Extra. Causa: sem regra exata, o classificador percorria
as regras e aceitava A PRIMEIRA cujo padrao estivesse contido no nome — sem
ordem e sem tamanho minimo. Padrao curto casa com quase tudo, e a ordem do
banco decidia a categoria.

Em todos os casos abaixo a regra ERRADA e inserida PRIMEIRO de proposito: e
assim que o bug aparece.
Nomes e valores aqui sao ficticios: este repositorio e publico, e quem o
dono paga e dado de terceiro.
"""
from controle_financeiro.db import criar_engine, criar_sessao, Base
from controle_financeiro.models import Categoria, Regra
from controle_financeiro.classificador import Classificador


def _sessao_com(*trios):
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); s = criar_sessao(e)
    for padrao, nome, prioridade in trios:
        cat = s.query(Categoria).filter_by(nome=nome).one_or_none()
        if cat is None:
            cat = Categoria(nome=nome); s.add(cat); s.flush()
        s.add(Regra(padrao=padrao, categoria_id=cat.id, prioridade=prioridade))
    s.commit()
    return s


def test_vence_o_padrao_mais_longo_e_nao_o_primeiro():
    # "AGA" esta dentro de "PAGAMENTO"; "XPTO" tambem casa, e e o certo
    s = _sessao_com(("AGA", "Ifood", 100),
                    ("XPTO", "Plano de Saúde", 100))
    r = Classificador(s).classificar("Pagamento para SEGURADORA XPTO")
    assert r.categoria_nome == "Plano de Saúde"


def test_padrao_curto_demais_nao_casa_com_nada():
    # "AU" esta dentro de "AUTOMATICO" — casar por isso e ruido, nao palpite
    s = _sessao_com(("AU", "Renda Extra", 100))
    assert Classificador(s).classificar("Rendimento automatico").categoria_nome is None


def test_empate_no_tamanho_usa_a_prioridade():
    # 29/12/2026: o exemplo antigo usava "MENTO" e "AMENT" dentro de
    # "PAGAMENTO" — dois pedacos no MEIO de uma palavra, que desde a regra de
    # fronteira nao casam mais (era assim que "SEGURO" pegava "PAGSEGURO").
    # O criterio sob teste e o mesmo: dois padroes do mesmo tamanho, ganha o de
    # maior prioridade. So o exemplo mudou para palavras de verdade.
    s = _sessao_com(("ALFA", "Outros", 100),
                    ("BETA", "Lazer", 200))
    assert Classificador(s).classificar("ALFA BETA LTDA").categoria_nome == "Lazer"


def test_regra_exata_continua_ganhando_de_tudo():
    s = _sessao_com(("FULANO", "Ajuda Pais", 100),
                    ("PIX ENVIADO PARA FULANO SILVA", "Reembolso Empresa", 100))
    r = Classificador(s).classificar("Pix enviado para Fulano Silva")
    assert r.categoria_nome == "Reembolso Empresa" and r.confianca == 1.0
