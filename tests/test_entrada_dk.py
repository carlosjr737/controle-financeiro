# -*- coding: utf-8 -*-
"""O robo nao pode adivinhar o que e uma entrada de dinheiro do DK.

O bug: o DK mandou um valor e o Pix voltou no mesmo dia. O criterio em uso era
"entrada do DK acima de dez mil e distribuicao de lucro", entao a devolucao
entrou na DRE do mes como lucro e inflou a receita. Nenhuma dessas
classificacoes passou pelo dono. Pior: uma regra generica "DK STUDIO" na aba
Regras carimbava toda entrada do DK com a mesma categoria.

O que estes cenarios travam: valor so classifica quando cai numa faixa que o
dono conferiu. Fora delas o robo devolve pendente, que vira pergunta no
Telegram.

Os valores aqui sao INVENTADOS de proposito. As faixas de verdade moram na aba
"Valores DK" da planilha, porque salario de familia nao entra em repositorio
publico. Se um numero destes parecer com a vida real, e coincidencia.
"""
import pytest
from controle_financeiro.entrada_dk import (Faixa, classificar_entrada_dk,
                                            eh_do_dk)

SALARIO = "Entrada do dono"
REEMBOLSO = "Reembolso DK"

# a mesma forma da aba: especificas primeiro, a mais ampla por ultimo
FAIXAS = (
    Faixa(de=1000.00, ate=1000.00, categoria=SALARIO, nota="salario do dono"),
    Faixa(de=200.00, ate=250.00, categoria=SALARIO, nota="faixa de um salario"),
    Faixa(de=0.00, ate=500.00, categoria=REEMBOLSO, nota="custo no cartao"),
)


def test_devolucao_grande_nao_vira_lucro():
    """O lancamento que furou a DRE: entrou e voltou no mesmo dia."""
    cat, motivo = classificar_entrada_dk(1234.56, FAIXAS)
    assert cat is None
    assert "lucro" in motivo


@pytest.mark.parametrize("valor", [501.00, 999.99, 1000.01, 9999.00])
def test_valor_fora_das_faixas_sempre_pergunta(valor):
    assert classificar_entrada_dk(valor, FAIXAS)[0] is None


def test_valor_fixo_e_faixa_passam_sem_perguntar():
    assert classificar_entrada_dk(1000.00, FAIXAS)[0] == SALARIO
    assert classificar_entrada_dk(225.00, FAIXAS)[0] == SALARIO
    assert classificar_entrada_dk(499.00, FAIXAS)[0] == REEMBOLSO


def test_a_primeira_faixa_que_casa_vence():
    """225 cai na faixa do salario E no teto do reembolso. Ganha a de cima.

    Se a ordem invertesse, a faixa ampla engoliria as especificas e todo
    salario viraria reembolso.
    """
    assert classificar_entrada_dk(225.00, FAIXAS)[0] == SALARIO
    invertida = tuple(reversed(FAIXAS))
    assert classificar_entrada_dk(225.00, invertida)[0] == REEMBOLSO


def test_centavo_de_folga_nas_pontas():
    assert classificar_entrada_dk(1000.004, FAIXAS)[0] == SALARIO
    assert classificar_entrada_dk(1000.10, FAIXAS)[0] is None


def test_valor_negativo_e_a_mesma_entrada():
    """Entrada e gravada com o sinal trocado."""
    assert classificar_entrada_dk(-1000.00, FAIXAS)[0] == SALARIO
    assert classificar_entrada_dk(-9999.00, FAIXAS)[0] is None


def test_sem_faixa_nenhuma_pergunta_tudo():
    """Aba vazia nao pode virar chute: o lado seguro e perguntar."""
    cat, motivo = classificar_entrada_dk(1000.00, ())
    assert cat is None
    assert "vazia" in motivo


def test_as_razoes_sociais_sao_o_mesmo_dk():
    assert eh_do_dk("Pix recebido de Dk Studio Ltda")
    assert eh_do_dk("Pix recebido de Dk Studio Producoes Ltda")
    assert eh_do_dk("Pix recebido de Dk Studio de Danca")
    assert not eh_do_dk("Pix recebido de Fulano de Tal")
    assert not eh_do_dk(None)


def test_regra_generica_de_dk_nao_carimba_entrada_fora_das_faixas():
    """O cenario que o modulo existe para impedir.

    Com uma regra "DK STUDIO" -> Reembolso DK na aba, TODA entrada do DK caia
    nessa categoria sem ninguem olhar, inclusive distribuicao de lucro e
    devolucao. Agora, fora das faixas conferidas, o lancamento fica pendente e
    vai pros botoes do Telegram.
    """
    from controle_financeiro.db import criar_engine, criar_sessao, Base
    from controle_financeiro.models import Categoria, Regra
    from controle_financeiro.classificador import Classificador
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); s = criar_sessao(e)
    reemb = Categoria(nome=REEMBOLSO); s.add(reemb); s.flush()
    s.add(Regra(padrao="DK STUDIO", categoria_id=reemb.id, prioridade=150,
                origem="planilha"))
    s.commit()
    c = Classificador(s, faixas_dk=FAIXAS)
    desc = "Pix recebido de Dk Studio Producoes Ltda"

    fora = c.classificar(desc, -9999.00)
    assert fora.categoria_nome is None
    assert fora.origem == "pendente"

    # dentro da faixa segue automatico, sem encher o dono de pergunta
    dentro = c.classificar(desc, -400.00)
    assert dentro.categoria_nome == REEMBOLSO

    # saida PARA o DK (valor positivo) continua caindo na regra da aba
    assert c.classificar("Pix enviado para Dk Studio Ltda", 400.00).categoria_nome == REEMBOLSO

    # sem valor informado, nada muda: o resto do sistema segue igual
    assert c.classificar(desc).categoria_nome == REEMBOLSO


def test_sem_a_aba_o_robo_pergunta_toda_entrada_do_dk():
    """Faixas vazias (aba ausente) nao podem reabrir o carimbo automatico."""
    from controle_financeiro.db import criar_engine, criar_sessao, Base
    from controle_financeiro.models import Categoria, Regra
    from controle_financeiro.classificador import Classificador
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); s = criar_sessao(e)
    reemb = Categoria(nome=REEMBOLSO); s.add(reemb); s.flush()
    s.add(Regra(padrao="DK STUDIO", categoria_id=reemb.id, prioridade=150,
                origem="planilha"))
    s.commit()
    c = Classificador(s)            # sem faixas
    r = c.classificar("Pix recebido de Dk Studio Ltda", -400.00)
    assert r.categoria_nome is None
    assert r.origem == "pendente"
