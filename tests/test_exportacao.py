"""/exportar: despeja o extrato cru numa aba, pra estudar o ano inteiro.

Estudar o extrato por print de Telegram nao funciona: nao cabe, e joga nome de
terceiro em imagem. Despejando numa aba da planilha, a analise acontece sobre
o dado completo e o dado pessoal nao sai do lugar onde ja mora.
"""
from controle_financeiro.exportacao import CABECALHO, linhas_do_extrato

TXS = [
    {"id": "a1", "date": "2026-12-20T10:00:00Z", "amount": "900.50",
     "description": "PIX ENVIADO PARA FULANO", "type": "DEBIT"},
    {"id": "a2", "date": "2026-12-05", "amount": 16000,
     "description": "SALARIO", "type": "CREDIT"},
]


def test_uma_linha_por_lancamento_com_as_colunas_do_cabecalho():
    linhas = linhas_do_extrato(TXS, conta="conta1")
    assert len(linhas) == 2
    assert len(linhas[0]) == len(CABECALHO)


def test_data_sai_so_com_o_dia():
    assert linhas_do_extrato(TXS)[0][0] == "2026-12-20"


def test_valor_sai_numero_e_o_sentido_vai_em_coluna_propria():
    saida, entrada = linhas_do_extrato(TXS)
    assert saida[2] == 900.50 and saida[3] == "saída"
    assert entrada[2] == 16000.0 and entrada[3] == "entrada"


def test_leva_o_id_pra_dar_pra_cruzar_depois():
    assert linhas_do_extrato(TXS)[0][4] == "a1"


def test_leva_a_conta_pra_separar_de_qual_veio():
    assert linhas_do_extrato(TXS, conta="conta1")[0][5] == "conta1"


def test_lancamento_sem_valor_nao_quebra_o_despejo():
    linhas = linhas_do_extrato([{"id": "x", "date": "2026-12-01",
                                 "description": "SEM VALOR"}])
    assert linhas[0][2] == 0.0


def test_lista_vazia_devolve_vazio():
    assert linhas_do_extrato([]) == []


# --- escrita na aba -----------------------------------------------------

class _WS:
    def __init__(self):
        self.linhas = []
        self.limpou = False
    def clear(self): self.limpou = True
    def append_rows(self, rows, value_input_option=None): self.linhas.extend(rows)


class _Pl:
    def __init__(self, ws=None):
        self._ws = ws
        self.criada = None
    def worksheet(self, aba):
        if self._ws is None:
            import gspread
            raise gspread.WorksheetNotFound(aba)
        return self._ws
    def add_worksheet(self, title, rows, cols):
        self.criada = title
        self._ws = _WS()
        return self._ws


def test_escreve_cabecalho_e_linhas_de_uma_vez():
    from deploy.sheets_adapter import criar_escritor_extrato_bruto
    ws = _WS()
    n = criar_escritor_extrato_bruto(planilha=_Pl(ws))(linhas_do_extrato(TXS))
    assert n == 2
    assert ws.linhas[0] == CABECALHO
    assert len(ws.linhas) == 3


def test_limpa_antes_pra_rodar_de_novo_nao_duplicar():
    from deploy.sheets_adapter import criar_escritor_extrato_bruto
    ws = _WS()
    criar_escritor_extrato_bruto(planilha=_Pl(ws))([])
    assert ws.limpou


def test_cria_a_aba_se_ainda_nao_existir():
    from deploy.sheets_adapter import criar_escritor_extrato_bruto
    pl = _Pl(None)
    criar_escritor_extrato_bruto(planilha=pl)(linhas_do_extrato(TXS))
    assert pl.criada == "Extrato bruto"
