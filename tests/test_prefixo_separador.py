"""Prefixo de maquininha so sai quando ESTA separado do nome.

29/12/2026, varredura do extrato: a lista de prefixos (DL, MP, MC, EC, PG, TB...)
era removida mesmo colada na palavra seguinte. Resultado:

    MCDONALD39S   -> DONALD39S      (regra "MCDONALD" nunca casaria)
    MCS VISTORIA  -> S VISTORIA
    Pgto fatura   -> TO FATURA
    DL            -> ""             (chave vazia)

Sao 23 lancamentos no ano. Pouco em dinheiro, muito em confianca: e desse tipo
de corte que nasce a impressao de que o robo nao entende nada.
"""
from controle_financeiro.normalizacao import normalizar_estabelecimento as norm


def test_prefixo_colado_no_nome_nao_e_prefixo():
    assert norm("MCDONALD39S") == "MCDONALD39S"
    assert norm("MCS VISTORIA") == "MCS VISTORIA"
    assert norm("MCA ALIMENTACAO LTDA") == "MCA ALIMENTACAO LTDA"
    assert norm("MPK GH CORPORATE") == "MPK GH CORPORATE"


def test_pgto_fatura_nao_perde_o_pg():
    assert norm("Pgto fatura") == "PGTO FATURA"


def test_sigla_sozinha_nao_vira_chave_vazia():
    """Chave vazia nao casa com regra nenhuma e some da conferencia."""
    assert norm("DL") == "DL"


def test_prefixo_de_verdade_continua_saindo():
    assert norm("DL *UBERRIDES") == "UBERRIDES"
    assert norm("DL*UBERRIDES") == "UBERRIDES"
    assert norm("MP*MERCADOLIVRE") == "MERCADOLIVRE"
    assert norm("EBN*SPOTIFY") == "SPOTIFY"
    assert norm("IFD*LANCHONETE DO ZE") == "LANCHONETE DO ZE"
    assert norm("PARC=103OMEGA AUTO PECAS") == "OMEGA AUTO PECAS"


def test_prefixo_separado_por_espaco_tambem_sai():
    assert norm("TB  HOTELC") == "HOTELC"
