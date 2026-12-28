"""Regressão: o fechamento do mês escrevia 'Realizado = 0' em tudo.

Causa: `fechar_mes` caía no caminho do banco (categoria x transação) enquanto o
resumo diário usa a soma da aba Fatura. O robô já lia esse total da planilha pra
montar a coluna da aba Orçamentos — só não usava no Realizado.
Efeito real: abas 'Realizado 2026-06/08/09' zeradas na DRE da Família.
"""
import json
from pathlib import Path

from controle_financeiro.db import criar_engine, criar_sessao, Base
from controle_financeiro.models import Categoria, Orcamento, FechamentoMensal
from controle_financeiro.fechamento import fechar_mes, gerar_linhas_realizado
from controle_financeiro.sheets.realizado_writer import escrever_realizado

RAIZ = Path(__file__).resolve().parent.parent


def _sessao_com_orcamento(mes: str = "2026-10"):
    """Orçamento do mês e categoria existentes, mas NENHUMA transação no banco —
    exatamente o estado que produzia Realizado zerado em produção."""
    e = criar_engine("sqlite://"); Base.metadata.create_all(e); s = criar_sessao(e)
    s.add(Categoria(nome="Uber", grupo="Transporte"))
    s.add(Orcamento(mes=mes, grupo="Transporte", linha="Uber", valor_meta=450.0))
    s.commit()
    return s


def test_realizado_vem_da_planilha_sem_transacao_no_banco():
    s = _sessao_com_orcamento()
    linhas = gerar_linhas_realizado(s, "2026-10", realizado_externo={"Uber": 380.0})
    assert linhas == [{"grupo": "Transporte", "linha": "Uber", "meta": 450.0,
                       "realizado": 380.0, "diferenca": 70.0}]


def test_fechar_mes_usa_total_da_planilha():
    s = _sessao_com_orcamento()
    resumo = fechar_mes(s, "2026-10", hoje="2026-11-01",
                        realizado_externo={"Uber": 380.0})
    assert resumo["realizado_total"] == 380.0
    assert resumo["economia_vs_orcado"] == 70.0
    guardado = json.loads(s.query(FechamentoMensal).filter_by(mes="2026-10")
                          .one().totais_json)
    assert guardado["realizado_total"] == 380.0


def test_escrever_realizado_repassa_total_da_planilha():
    s = _sessao_com_orcamento()
    capturado = {}

    def escritor(aba, linhas):
        capturado.update(aba=aba, linhas=linhas)
        return len(linhas)

    escrever_realizado(s, "2026-10", escritor, realizado_externo={"Uber": 380.0})
    assert capturado["aba"] == "Realizado 2026-10"
    assert capturado["linhas"][0]["realizado"] == 380.0


def test_sem_planilha_continua_somando_o_banco():
    """O caminho antigo não pode sumir: sem total externo, soma o banco."""
    from controle_financeiro.models import Transacao
    s = _sessao_com_orcamento()
    cat = s.query(Categoria).filter_by(nome="Uber").one()
    s.add(Transacao(estabelecimento="UBER", valor=100.0, categoria_id=cat.id,
                    mes_competencia="2026-10"))
    s.commit()
    assert fechar_mes(s, "2026-10", hoje="2026-11-01")["realizado_total"] == 100.0


# --- o fechamento não pode morrer junto com o ciclo diário -------------------

def test_cron_diario_nao_dispara_o_fechamento():
    """No dia 1º os dois rodavam no MESMO disparo e o resumo do Telegram saía
    antes: se estourasse o tempo da Vercel, o fechamento morria calado."""
    fonte = (RAIZ / "api" / "cron_diario.py").read_text(encoding="utf-8")
    assert "rodar_fechamento" not in fonte


def test_vercel_agenda_o_fechamento_em_rota_propria():
    cfg = json.loads((RAIZ / "vercel.json").read_text(encoding="utf-8"))
    rotas = [c["path"] for c in cfg["crons"]]
    assert "/api/cron_diario" in rotas
    assert "/api/fechar_mes" in rotas


def test_endpoint_do_fechamento_existe_e_importa():
    import importlib
    mod = importlib.import_module("api.fechar_mes")
    assert hasattr(mod, "handler")
