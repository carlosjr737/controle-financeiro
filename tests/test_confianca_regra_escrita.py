"""Regra escrita pelo dono vale como certeza, mesmo casando por pedaco do nome.

Sem isto a automacao nao poupa trabalho: a regra acerta a categoria, mas o
lancamento sai com confianca 0.7 e CONTINUA na fila de classificacao, pedindo
confirmacao de novo. Regra que uma pessoa escreveu na aba significa "sempre que
o nome contiver isto, e esta categoria".

Regra aprendida sozinha do historico continua com confianca baixa: ela e
palpite, nao conhecimento.
"""
from controle_financeiro.db import criar_engine, criar_sessao, Base
from controle_financeiro.models import Categoria, Regra
from controle_financeiro.classificador import Classificador
from controle_financeiro.regras_sync import PRIORIDADE_PLANILHA


def _sessao_com(padrao, nome, prioridade, origem):
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); s = criar_sessao(e)
    cat = Categoria(nome=nome); s.add(cat); s.flush()
    s.add(Regra(padrao=padrao, categoria_id=cat.id, prioridade=prioridade,
                origem=origem))
    s.commit()
    return s


def test_regra_da_aba_sai_com_certeza_e_some_da_fila():
    s = _sessao_com("FULANO SILVA", "Reembolso Empresa", PRIORIDADE_PLANILHA,
                    "planilha")
    r = Classificador(s).classificar("Pix enviado para Fulano Silva")
    assert r.categoria_nome == "Reembolso Empresa"
    assert r.confianca == 1.0          # sai da fila


def test_correcao_do_dono_tambem_vale_como_certeza():
    s = _sessao_com("BELTRANO SOUZA", "Reembolso Empresa", 200, "correcao")
    assert Classificador(s).classificar("Pix para Beltrano Souza").confianca == 1.0


def test_regra_aprendida_do_historico_continua_sendo_palpite():
    s = _sessao_com("PADARIA", "Alimentação", 100, "bootstrap")
    r = Classificador(s).classificar("PADARIA DO ZE")
    assert r.categoria_nome == "Alimentação"
    assert r.confianca == 0.7          # fica na fila pra conferir
