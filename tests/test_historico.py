"""/historico <id>: ate onde o banco guarda extrato, mes a mes.

Sem isso nao da pra prometer "puxar o ano inteiro" — quem decide e o banco.
"""
from controle_financeiro.contas import resumir_historico

TXS = [
    {"id": "1", "date": "2026-12-20", "amount": "900", "type": "DEBIT"},
    {"id": "2", "date": "2026-12-05", "amount": "16000", "type": "CREDIT"},
    {"id": "3", "date": "2026-11-11", "amount": "250", "type": "DEBIT"},
    {"id": "4", "date": "2026-03-02", "amount": "70", "type": "DEBIT"},
]


def test_conta_por_mes_e_mostra_o_mais_antigo():
    txt = resumir_historico(TXS)
    assert "2026-12" in txt and "2026-11" in txt and "2026-03" in txt
    assert "mais antigo" in txt.lower() and "2026-03-02" in txt


def test_separa_o_que_entrou_do_que_saiu():
    linha = [l for l in resumir_historico(TXS).splitlines() if "2026-12" in l][0]
    assert "16.000" in linha or "16000" in linha      # entrada
    assert "900" in linha                              # saida


def test_diz_quantos_meses_vieram():
    assert "3 mes" in resumir_historico(TXS)


def test_sem_dado_avisa():
    assert "nenhum lançamento" in resumir_historico([]).lower()
