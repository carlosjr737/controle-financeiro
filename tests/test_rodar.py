"""/rodar: dispara a rodada diaria na hora, sem esperar as 8h.

Nao da pra chamar a rota do cron na mao: ela exige o CRON_SECRET, que na Vercel
e write-only. E o painel nao documenta botao de disparo manual. Entao o gatilho
vem pelo Telegram, igual aos outros comandos (so o dono).
"""
from controle_financeiro.contas import formatar_resultado_ciclo


def test_mostra_quantos_entraram_do_cartao_e_da_conta():
    r = {"ingestao": {"recebidas": 30, "novas": 4, "duplicadas": 26},
         "ingestao_extra": {"conta": {"recebidas": 100, "novas": 97,
                                      "duplicadas": 3}}}
    txt = formatar_resultado_ciclo(r)
    assert "cartão" in txt.lower() and "4" in txt
    assert "conta" in txt.lower() and "97" in txt


def test_diz_que_a_planilha_nao_foi_tocada_quando_o_mes_esta_protegido():
    r = {"fatura": "2026-12 protegido (fatura importada) — não sobrescreve"}
    assert "protegido" in formatar_resultado_ciclo(r)


def test_mostra_o_que_foi_escrito_na_planilha():
    r = {"fatura": {"2026-12": {"anexadas": 7, "atualizadas": 2}}}
    txt = formatar_resultado_ciclo(r)
    assert "7" in txt and "2" in txt


def test_mostra_quantos_foram_pra_classificar():
    assert "12" in formatar_resultado_ciclo({"revisao_enviada": 12})


def test_avisos_aparecem_em_vez_de_sumir():
    r = {"orcamento_aviso": "sync falhou: timeout", "fatura_aviso": "deu ruim"}
    txt = formatar_resultado_ciclo(r)
    assert "timeout" in txt and "deu ruim" in txt


def test_resultado_vazio_nao_quebra():
    assert formatar_resultado_ciclo({}).strip()


def test_mostra_quantas_regras_entraram_e_quantos_foram_reclassificados():
    """Sem isso ninguem ve se a aba Regras esta funcionando: a resposta do
    /rodar nao mostrava nem as regras lidas nem o efeito delas."""
    txt = formatar_resultado_ciclo({"regras": 72, "reclassificados": 38})
    assert "72" in txt and "38" in txt


def test_mostra_quantos_ainda_faltam_na_fila():
    txt = formatar_resultado_ciclo({"fila": 9})
    assert "9" in txt and "fila" in txt.lower()


def test_fila_vazia_e_dito_com_todas_as_letras():
    assert "nada" in formatar_resultado_ciclo({"fila": 0}).lower()
