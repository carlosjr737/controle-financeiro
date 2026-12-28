"""Reembolso: dinheiro que volta de fornecedor pago por fora NAO e ganho.

O dono paga alguns fornecedores pela conta pessoal e e reembolsado depois. As
duas pernas tem que se anular: a saida nao e gasto dele, a volta nao e receita.
Marcando as duas com uma categoria de reembolso (a DRE ja tem 'Reembolso DK'),
as duas vao pra aba Fatura com sinais opostos e a linha fecha em zero.
"""
from controle_financeiro.db import criar_engine, criar_sessao, Base
from controle_financeiro.models import Categoria, Transacao
from controle_financeiro.regras_negocio import eh_reembolso
from controle_financeiro.dre_fatura import linhas_para_fatura, linhas_para_receita


def _sessao():
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); return criar_sessao(e)


def _com_categorias(s):
    reemb = Categoria(nome="Reembolso DK"); s.add(reemb)
    merc = Categoria(nome="Supermercado"); s.add(merc)
    s.flush()
    return reemb, merc


def test_reconhece_a_categoria_de_reembolso():
    assert eh_reembolso("Reembolso DK")
    assert eh_reembolso("reembolso fornecedor")
    assert not eh_reembolso("Supermercado")
    assert not eh_reembolso(None)


def test_as_duas_pernas_do_reembolso_se_anulam_na_aba_fatura():
    s = _sessao()
    reemb, _ = _com_categorias(s)
    s.add(Transacao(id_externo="pago", estabelecimento="PIX FORNECEDOR", valor=1000.0,
                    tipo="conta", categoria_id=reemb.id, mes_competencia="2026-12",
                    status_classificacao="sugerida"))
    s.add(Transacao(id_externo="volta", estabelecimento="PIX RECEBIDO DK", valor=-1000.0,
                    tipo="conta", categoria_id=reemb.id, mes_competencia="2026-12",
                    status_classificacao="sugerida"))
    s.commit()
    linhas = linhas_para_fatura(s, "2026-12", incluir_conta=True)
    assert len(linhas) == 2
    assert sum(l["valor"] for l in linhas) == 0.0      # a linha da DRE fecha em zero


def test_reembolso_que_volta_nao_vira_receita():
    s = _sessao()
    reemb, _ = _com_categorias(s)
    s.add(Transacao(id_externo="volta", estabelecimento="PIX RECEBIDO DK", valor=-1000.0,
                    tipo="conta", categoria_id=reemb.id, mes_competencia="2026-12",
                    status_classificacao="sugerida"))
    s.add(Transacao(id_externo="sal", estabelecimento="SALARIO", valor=-16000.0,
                    tipo="conta", mes_competencia="2026-12",
                    status_classificacao="pendente"))
    s.commit()
    receitas = [l["estabelecimento"] for l in linhas_para_receita(s, "2026-12")]
    assert receitas == ["SALARIO"]            # o reembolso ficou de fora


def test_entrada_comum_continua_fora_da_aba_de_gasto():
    s = _sessao()
    s.add(Transacao(id_externo="sal", estabelecimento="SALARIO", valor=-16000.0,
                    tipo="conta", mes_competencia="2026-12",
                    status_classificacao="pendente"))
    s.commit()
    assert linhas_para_fatura(s, "2026-12", incluir_conta=True) == []
