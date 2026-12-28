"""O /contas precisa mostrar o SALDO quando o banco manda.

O dono quer o dinheiro parado na XP (investimento) e no Inter alimentando a
linha Caixa Mensal da DRE. Antes de prometer isso, o robo tem que mostrar se o
banco entrega saldo — e ele estava descartando qualquer campo fora de uma lista
fixa (id, name, type, institution, product, number, brand).
"""
from controle_financeiro.contas import formatar_contas


def test_mostra_saldo_numero_direto():
    res = {"/accounts/list": [{"id": "a", "name": "XP", "balance": 7034.19}]}
    assert "7.034" in formatar_contas(res)


def test_mostra_saldo_aninhado_com_moeda():
    res = {"/accounts/list": [
        {"id": "a", "name": "Inter", "currentBalance": {"amount": 1250.5,
                                                        "currency": "BRL"}}]}
    assert "1.250" in formatar_contas(res)


def test_saldo_zero_aparece_em_vez_de_sumir():
    res = {"/accounts/list": [{"id": "a", "name": "XP", "balance": 0}]}
    assert "saldo" in formatar_contas(res).lower()


def test_sem_saldo_nao_inventa_linha():
    res = {"/accounts/list": [{"id": "a", "name": "XP", "type": "BANK"}]}
    assert "saldo" not in formatar_contas(res).lower()
