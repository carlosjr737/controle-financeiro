"""Aba 'Regras' da planilha: onde fica o conhecimento de classificacao.

O dono explicou o que e cada pagador (um prestador cujo servico a empresa
reembolsa, a seguradora do plano de saude...). Esse conhecimento nao pode viver so no Telegram, um botao
por vez: vira linha numa aba que o robo le a cada rodada. Assim da pra escrever
em lote, revisar, e desfazer apagando a linha.

Prioridade: correcao do dono pelo botao (200) > regra da planilha (150) >
regra aprendida do historico (100).
Nomes e valores aqui sao ficticios: este repositorio e publico, e quem o
dono paga e dado de terceiro.
"""
from controle_financeiro.db import criar_engine, criar_sessao, Base
from controle_financeiro.models import Categoria, Regra, Transacao
from controle_financeiro.classificador import Classificador
from controle_financeiro.regras_sync import sincronizar_regras, PRIORIDADE_PLANILHA
from controle_financeiro.revisao import reclassificar_fila


def _sessao():
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); return criar_sessao(e)


def test_cria_regra_e_categoria_que_ainda_nao_existem():
    s = _sessao()
    n = sincronizar_regras(s, [{"padrao": "Fulano Silva", "classificacao": "Reembolso Empresa"}])
    assert n == 1
    regra = s.query(Regra).one()
    assert regra.padrao == "FULANO SILVA"          # normalizado
    assert regra.prioridade == PRIORIDADE_PLANILHA
    assert s.query(Categoria).filter_by(nome="Reembolso Empresa").one()


def test_rodar_de_novo_nao_duplica():
    s = _sessao()
    linhas = [{"padrao": "Beltrano Souza", "classificacao": "Reembolso Empresa"}]
    sincronizar_regras(s, linhas)
    sincronizar_regras(s, linhas)
    assert s.query(Regra).count() == 1


def test_trocar_a_classificacao_na_aba_troca_a_regra():
    s = _sessao()
    sincronizar_regras(s, [{"padrao": "Cicrano", "classificacao": "Ajuda Pais"}])
    sincronizar_regras(s, [{"padrao": "Cicrano", "classificacao": "Lazer"}])
    regra = s.query(Regra).one()
    assert s.get(Categoria, regra.categoria_id).nome == "Lazer"


def test_apagar_a_linha_da_aba_apaga_a_regra():
    s = _sessao()
    sincronizar_regras(s, [{"padrao": "Temporario", "classificacao": "Outros"}])
    sincronizar_regras(s, [])
    assert s.query(Regra).count() == 0


def test_nao_mexe_na_regra_que_o_dono_criou_pelo_botao():
    s = _sessao()
    cat = Categoria(nome="Lazer"); s.add(cat); s.flush()
    s.add(Regra(padrao="CICRANO", categoria_id=cat.id, prioridade=200,
                origem="correcao"))
    s.commit()
    sincronizar_regras(s, [])
    assert s.query(Regra).count() == 1          # a do botao sobreviveu


def test_linha_incompleta_e_ignorada():
    s = _sessao()
    assert sincronizar_regras(s, [{"padrao": "", "classificacao": "Outros"},
                                  {"padrao": "X", "classificacao": ""}]) == 0


def test_a_fila_e_reclassificada_com_as_regras_novas():
    s = _sessao()
    s.add(Transacao(estabelecimento="Pix enviado para Fulano Silva", valor=1000.0,
                    mes_competencia="2026-12", status_classificacao="sugerida",
                    confianca=0.7))
    s.commit()
    sincronizar_regras(s, [{"padrao": "Fulano Silva", "classificacao": "Reembolso Empresa"}])
    n = reclassificar_fila(s, Classificador(s), "2026-12")
    assert n == 1
    t = s.query(Transacao).one()
    assert s.get(Categoria, t.categoria_id).nome == "Reembolso Empresa"


def test_reclassificar_nao_toca_no_que_o_dono_ja_confirmou():
    s = _sessao()
    cat = Categoria(nome="Ajuda Pais"); s.add(cat); s.flush()
    s.add(Transacao(estabelecimento="Pix enviado para Fulano Silva", valor=1000.0,
                    mes_competencia="2026-12", status_classificacao="confirmada",
                    confianca=1.0, categoria_id=cat.id))
    s.commit()
    sincronizar_regras(s, [{"padrao": "Fulano Silva", "classificacao": "Reembolso Empresa"}])
    assert reclassificar_fila(s, Classificador(s), "2026-12") == 0
    assert s.get(Categoria, s.query(Transacao).one().categoria_id).nome == "Ajuda Pais"


# --- leitura da aba -----------------------------------------------------

class _WS:
    def __init__(self, values): self._values = values
    def get_all_values(self): return self._values


class _Pl:
    def __init__(self, ws=None): self._ws = ws
    def worksheet(self, aba):
        if self._ws is None:
            import gspread
            raise gspread.WorksheetNotFound(aba)
        return self._ws


def test_leitor_acha_as_colunas_pelo_nome():
    from deploy.sheets_adapter import criar_leitor_regras
    ws = _WS([["Padrão", "Classificação", "Observação"],
              ["Fulano Silva", "Reembolso Empresa", "servico que a empresa reembolsa"],
              ["SEGURADORA XPTO", "Plano de Saúde", ""],
              ["", "", ""]])
    linhas = criar_leitor_regras(planilha=_Pl(ws))()
    assert len(linhas) == 2
    assert linhas[0] == {"padrao": "Fulano Silva", "classificacao": "Reembolso Empresa"}


def test_sem_a_aba_nao_quebra_a_rodada():
    from deploy.sheets_adapter import criar_leitor_regras
    assert criar_leitor_regras(planilha=_Pl(None))() == []
