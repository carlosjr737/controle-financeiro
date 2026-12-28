"""Comando /contas: lista as contas do banco pro dono no Telegram.

Serve pra descobrir o account_id da conta corrente sem precisar entrar no painel
do banco nem ler um segredo da Vercel (segredo lá é write-only).
"""
from controle_financeiro.contas import formatar_contas

RESPOSTA_BANCO = {"/accounts/list": [
    {"id": "7fcc6f40-aaaa", "name": "Cartão XP Visa Infinite", "type": "CREDIT_CARD"},
    {"id": "18ce8778-bbbb", "name": "Conta Corrente XP", "type": "CHECKING",
     "institution": "XP"},
]}


def test_lista_as_contas_com_o_identificador():
    txt = formatar_contas(RESPOSTA_BANCO)
    assert "Conta Corrente XP" in txt
    assert "18ce8778-bbbb" in txt
    assert "7fcc6f40-aaaa" in txt


def test_marca_qual_ja_e_o_cartao_configurado():
    txt = formatar_contas(RESPOSTA_BANCO, id_cartao="7fcc6f40-aaaa")
    linha_cartao = [l for l in txt.splitlines() if "7fcc6f40-aaaa" in l][0]
    assert "já configurado" in linha_cartao
    linha_conta = [l for l in txt.splitlines() if "18ce8778-bbbb" in l][0]
    assert "já configurado" not in linha_conta


def test_diz_onde_colar_o_valor():
    assert "XP_ACCOUNT_IDS_CONTA" in formatar_contas(RESPOSTA_BANCO)


def test_sem_contas_mostra_a_resposta_crua_pra_diagnostico():
    txt = formatar_contas({"/accounts/list": [], "/connections/list (erro)": "404 nao achei"})
    assert "não consegui" in txt.lower()
    assert "404" in txt


def test_resposta_vazia_nao_quebra():
    assert formatar_contas({}).strip()
