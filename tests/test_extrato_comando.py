"""Comando /extrato <id>: espia os ultimos lancamentos de uma conta.

Serve pra descobrir se duas contas do banco sao a MESMA conexao duplicada (o
mesmo lancamento com ids diferentes contaria em dobro) antes de ligar o extrato.
"""
from controle_financeiro.contas import formatar_contas, formatar_extrato

# A descricao do banco vem com prefixo ("PIX ENVIADO ..."). Desde 29/12/2026 a
# tela mostra o NOME, nao o prefixo: ele comia 17 dos 26 caracteres da linha e
# o dono nao reconhecia a pessoa (ver test_nome_na_tela).
TXS = [
    {"id": "a1", "description": "PIX ENVIADO ESCOLA INFANTIL DO PARQUE", "amount": "900",
     "date": "2026-12-20", "type": "DEBIT"},
    {"id": "a2", "description": "SALARIO ACME", "amount": "16000",
     "date": "2026-12-05", "type": "CREDIT"},
]


def test_mostra_data_descricao_valor_e_sinal():
    txt = formatar_extrato(TXS, "0559eda3")
    assert "0559eda3" in txt
    assert "ESCOLA INFANTIL" in txt and "900" in txt
    assert "PIX ENVIADO" not in txt            # o prefixo nao ocupa a tela
    assert "SALARIO ACME" in txt
    linha_entrada = [l for l in txt.splitlines() if "SALARIO" in l][0]
    assert linha_entrada.strip().startswith("+")      # entrada marcada
    linha_saida = [l for l in txt.splitlines() if "ESCOLA" in l][0]
    assert linha_saida.strip().startswith("-")        # saida marcada


def test_conta_quantos_lancamentos_vieram():
    assert "2 lançamento" in formatar_extrato(TXS, "x")


def test_conta_sem_movimento_avisa_em_vez_de_vir_vazio():
    txt = formatar_extrato([], "90477bd1")
    assert "90477bd1" in txt
    assert "nenhum lançamento" in txt.lower()


def test_limita_a_lista_pra_nao_estourar_a_mensagem():
    muitas = [dict(TXS[0], id=str(i)) for i in range(40)]
    txt = formatar_extrato(muitas, "x", limite=5)
    assert txt.count("ESCOLA INFANTIL") == 5
    assert "40 lançamento" in txt


def test_contas_mostra_numero_e_produto_quando_o_banco_manda():
    res = {"/accounts/list": [
        {"id": "aaa", "name": "XP", "type": "BANK", "number": "1234-5",
         "product": "Conta Corrente"},
        {"id": "bbb", "name": "XP", "type": "BANK"},
    ]}
    txt = formatar_contas(res)
    assert "1234-5" in txt and "Conta Corrente" in txt
    assert "aaa" in txt and "bbb" in txt
