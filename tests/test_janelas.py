"""Buscar em janelas: o teto de 500 por consulta escondia historico.

O /historico e o /exportar devolveram exatamente 500 lancamentos — numero
redondo demais pra ser coincidencia. E o teto de uma pagina, nao o fim do
extrato do banco. Quebrando o periodo em janelas menores, cada consulta volta
abaixo do teto e nada se perde.
"""
from controle_financeiro.exportacao import buscar_em_janelas


class _FonteFake:
    """Devolve `por_dia` lancamentos por dia do intervalo, ate o teto."""
    def __init__(self, por_dia=3, cap=500):
        self.por_dia, self.cap, self.chamadas = por_dia, cap, []

    def buscar_transacoes(self, desde, ate):
        import datetime as dt
        self.chamadas.append((desde, ate))
        d0 = dt.date.fromisoformat(desde)
        d1 = dt.date.fromisoformat(ate)
        dias = (d1 - d0).days + 1
        tudo = [{"id": f"{d0 + dt.timedelta(days=i)}-{j}", "date": str(d0 + dt.timedelta(days=i))}
                for i in range(dias) for j in range(self.por_dia)]
        return tudo[:self.cap]          # o banco corta na pagina


def test_janela_menor_traz_o_que_a_consulta_unica_perdia():
    fonte = _FonteFake(por_dia=3)       # 400 dias x 3 = 1200, teto 500
    unica = fonte.buscar_transacoes("2026-01-01", "2026-12-31")
    assert len(unica) == 500            # o teto cortando
    todas = buscar_em_janelas(fonte, "2026-01-01", "2026-12-31", dias=60)
    assert len(todas) > 500             # em janelas, vem tudo


def test_nao_repete_lancamento_entre_janelas():
    fonte = _FonteFake(por_dia=2)
    todas = buscar_em_janelas(fonte, "2026-01-01", "2026-03-31", dias=30)
    ids = [t["id"] for t in todas]
    assert len(ids) == len(set(ids))


def test_janela_que_ainda_bate_no_teto_e_dividida_de_novo():
    fonte = _FonteFake(por_dia=40)      # 60 dias x 40 = 2400, muito acima
    todas = buscar_em_janelas(fonte, "2026-01-01", "2026-02-28", dias=60)
    assert len(fonte.chamadas) > 1      # dividiu sozinho
    assert len(todas) > 500


def test_periodo_curto_faz_uma_consulta_so():
    fonte = _FonteFake(por_dia=1)
    buscar_em_janelas(fonte, "2026-12-01", "2026-12-10", dias=60)
    assert len(fonte.chamadas) == 1


def test_sem_movimento_devolve_vazio():
    fonte = _FonteFake(por_dia=0)
    assert buscar_em_janelas(fonte, "2026-01-01", "2026-12-31", dias=60) == []
