"""Extrato completo da conta corrente: Pix, boleto e dinheiro que ENTRA.

Antes: a ingestão da conta descartava toda entrada (`type == CREDIT`) e a
escrita na planilha filtrava só cartão — por isso os Pix eram digitados na mão
e os depósitos nunca apareciam.
Convenção de sinal (igual à do pagamento de fatura): gasto é positivo, entrada
é negativa. Assim nada que entra é somado como gasto por engano.
"""
from controle_financeiro.db import criar_engine, criar_sessao, Base
from controle_financeiro.models import Transacao, Categoria, Orcamento
from controle_financeiro.classificador import Classificador
from controle_financeiro.fontes.banco_mcp import BancoMcpFonte
from controle_financeiro.ingestao import ingerir
from controle_financeiro.dre_fatura import linhas_para_fatura, linhas_para_receita
from controle_financeiro.comparador import comparar_orcamento
from controle_financeiro.telegram.resumo import montar_resumo_diario


def _sessao():
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); return criar_sessao(e)


def _extrato(*itens):
    def transporte(_caminho, _body):
        return {"result": {"results": list(itens)}}
    return transporte


FAXINA = {"id": "d1", "description": "FAXINA", "amount": "1280",
          "date": "2026-12-10", "type": "DEBIT"}
PIX_ESCOLA = {"id": "d2", "description": "PIX ENVIADO ESCOLA", "amount": "900",
              "date": "2026-12-11", "type": "DEBIT"}
BOLETO = {"id": "d3", "description": "PAGAMENTO BOLETO CEMIG", "amount": "261",
          "date": "2026-12-12", "type": "DEBIT"}
SALARIO = {"id": "c1", "description": "SALARIO ACME", "amount": "16000",
           "date": "2026-12-05", "type": "CREDIT"}
REEMBOLSO = {"id": "c2", "description": "PIX RECEBIDO REEMBOLSO", "amount": "450",
             "date": "2026-12-06", "type": "CREDIT"}
PGTO_CARTAO = {"id": "p1", "description": "Pagamento para Banco XP S.A",
               "amount": "5000", "date": "2026-12-10", "type": "DEBIT"}


def _ingerir_extrato(s, *itens, dia_fechamento=7):
    fonte = BancoMcpFonte(transporte=_extrato(*itens), account_id="conta1")
    return ingerir(s, fonte, Classificador(s), "2026-12-01", "2026-12-31",
                   portador="Carlos", tipo="conta", dia_fechamento=dia_fechamento)


def test_entrada_da_conta_entra_como_valor_negativo():
    s = _sessao()
    _ingerir_extrato(s, SALARIO, REEMBOLSO)
    entradas = {t.estabelecimento: t.valor for t in s.query(Transacao).all()}
    assert entradas == {"SALARIO ACME": -16000.0, "PIX RECEBIDO REEMBOLSO": -450.0}


def test_pix_e_boleto_da_conta_entram_como_gasto():
    s = _sessao()
    _ingerir_extrato(s, FAXINA, PIX_ESCOLA, BOLETO)
    valores = {t.estabelecimento: t.valor for t in s.query(Transacao).all()}
    assert valores == {"FAXINA": 1280.0, "PIX ENVIADO ESCOLA": 900.0,
                       "PAGAMENTO BOLETO CEMIG": 261.0}


def test_pagamento_do_cartao_continua_fora():
    """Sai da conta pra pagar o cartão: contar isso dobraria o gasto."""
    s = _sessao()
    _ingerir_extrato(s, FAXINA, PGTO_CARTAO)
    assert {t.estabelecimento for t in s.query(Transacao).all()} == {"FAXINA"}


def test_entrada_fica_pendente_pra_classificar_no_telegram():
    s = _sessao()
    _ingerir_extrato(s, SALARIO)
    t = s.query(Transacao).filter_by(id_externo="c1").one()
    assert t.status_classificacao == "pendente"   # aparece nos botões


def test_planilha_so_recebe_conta_quando_ligado():
    s = _sessao()
    _ingerir_extrato(s, FAXINA)
    assert linhas_para_fatura(s, "2026-12") == []            # desligado: nada
    nomes = [l["estabelecimento"] for l in
             linhas_para_fatura(s, "2026-12", incluir_conta=True)]
    assert nomes == ["FAXINA"]


def test_entrada_nunca_vai_pra_aba_de_gasto():
    s = _sessao()
    _ingerir_extrato(s, FAXINA, SALARIO)
    nomes = [l["estabelecimento"] for l in
             linhas_para_fatura(s, "2026-12", incluir_conta=True)]
    assert nomes == ["FAXINA"]


def test_linhas_para_receita_devolve_as_entradas_com_valor_positivo():
    s = _sessao()
    _ingerir_extrato(s, FAXINA, SALARIO, REEMBOLSO)
    receitas = {l["estabelecimento"]: l["valor"] for l in
                linhas_para_receita(s, "2026-12")}
    assert receitas == {"SALARIO ACME": 16000.0, "PIX RECEBIDO REEMBOLSO": 450.0}


def test_entrada_nao_conta_como_gasto_no_orcamento():
    """Se a entrada cair numa categoria orçada, ela não pode virar gasto."""
    s = _sessao()
    cat = Categoria(nome="Reembolso DK", grupo="Outros"); s.add(cat); s.flush()
    s.add(Orcamento(mes="2026-12", grupo="Outros", linha="Reembolso DK",
                    valor_meta=0.0))
    s.add(Transacao(estabelecimento="PIX RECEBIDO REEMBOLSO", valor=-450.0,
                    tipo="conta", categoria_id=cat.id, mes_competencia="2026-12",
                    status_classificacao="sugerida"))
    s.commit()
    linha = comparar_orcamento(s, "2026-12")[0]
    assert linha["realizado"] == 0.0


def test_resumo_separa_o_que_entrou_do_que_saiu():
    s = _sessao()
    _ingerir_extrato(s, FAXINA, SALARIO)
    texto = montar_resumo_diario(s, "2026-12", "2026-12-10")
    assert "FAXINA" in texto
    assert "Entrou hoje" not in texto          # o salário é do dia 05
    texto5 = montar_resumo_diario(s, "2026-12", "2026-12-05")
    assert "Entrou hoje" in texto5 and "16000" in texto5.replace(".", "")


def test_estorno_de_cartao_continua_abatendo_na_planilha():
    """Compra devolvida vem negativa igual a uma entrada. Ela NÃO é entrada:
    é cartão, e precisa continuar indo pra aba Fatura pra abater o mês.
    (Travado depois de uma versão minha que filtrava 'valor > 0' e sumia com ela.)
    """
    s = _sessao()
    s.add(Transacao(id_externo="e1", estabelecimento="LOJA X DEVOLUCAO",
                    valor=-300.0, data="2026-12-10", tipo="cartao",
                    mes_competencia="2026-12", status_classificacao="sugerida"))
    s.commit()
    linhas = linhas_para_fatura(s, "2026-12", incluir_conta=True)
    assert [(l["estabelecimento"], l["valor"]) for l in linhas] == \
        [("LOJA X DEVOLUCAO", -300.0)]
    assert linhas_para_receita(s, "2026-12") == []   # não é receita
