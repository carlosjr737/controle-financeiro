"""/pendentes tem que mostrar a fila REAL de classificacao.

28/12: entraram 104 lancamentos da conta e o comando respondeu "Nenhum
pendente". Ele so contava status == "pendente" (o que o robo nao palpitou
nada). O que ele palpita com pouca confianca vira "sugerida" — e e isso que
cai na fila dos botoes. O dono via botoes chegando e o comando dizendo que
nao havia nada.
"""
from controle_financeiro.db import criar_engine, criar_sessao, Base
from controle_financeiro.models import Categoria, Transacao
from controle_financeiro.consultas import pendentes_texto


def _sessao():
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); return criar_sessao(e)


def _tx(s, nome, valor, status, confianca, cat=None):
    s.add(Transacao(estabelecimento=nome, valor=valor, data="2026-12-03",
                    mes_competencia="2026-12", status_classificacao=status,
                    confianca=confianca, categoria_id=cat))


def test_mostra_o_palpite_fraco_que_esta_na_fila():
    s = _sessao()
    outros = Categoria(nome="Outros"); s.add(outros); s.flush()
    _tx(s, "PIX ENVIADO PARA FULANO", 198.0, "sugerida", 0.4, outros.id)
    s.commit()
    txt = pendentes_texto(s, "2026-12")
    assert "FULANO" in txt
    assert "Outros" in txt          # mostra o palpite, pra ele conferir
    assert "Nenhum pendente" not in txt


def test_conta_a_fila_inteira_mesmo_mostrando_so_uma_parte():
    s = _sessao()
    for i in range(50):
        _tx(s, f"PIX {i}", 10.0 + i, "pendente", 0.0)
    s.commit()
    txt = pendentes_texto(s, "2026-12", limite=10)
    assert "50" in txt              # o tamanho real da fila
    assert txt.count("PIX ") == 10  # mas so 10 linhas


def test_o_que_o_robo_tem_certeza_fica_fora_da_fila():
    s = _sessao()
    luz = Categoria(nome="Energia Elétrica"); s.add(luz); s.flush()
    _tx(s, "CEMIG", 261.0, "sugerida", 1.0, luz.id)
    s.commit()
    assert "Nenhum pendente" in pendentes_texto(s, "2026-12")


def test_fila_vazia_continua_comemorando():
    assert "Nenhum pendente" in pendentes_texto(_sessao(), "2026-12")
