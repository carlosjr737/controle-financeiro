"""Fechamento mensal: fecha o mês anterior, escreve a aba 'Realizado <mes>' e
acrescenta a coluna do mês na aba 'Orçamentos'.

Roda na rota própria /api/fechar_mes (cron do dia 1º). Antes dividia o disparo
com o ciclo diário, e o resumo do Telegram saía primeiro — então um ciclo lento
derrubava o fechamento sem ninguém ficar sabendo.
"""
import datetime

from controle_financeiro.config import engine_from_env
from controle_financeiro.db import criar_sessao, Base
from controle_financeiro.fechamento import fechar_mes
from controle_financeiro.sheets.realizado_writer import escrever_realizado
from controle_financeiro.dre_fatura import MESES
from deploy.sheets_adapter import (criar_escritor_realizado, criar_anexar_coluna_mes,
                                   criar_leitor_fatura_totais)


def _mes_anterior(hoje: datetime.date) -> str:
    primeiro = hoje.replace(day=1)
    ultimo_mes_passado = primeiro - datetime.timedelta(days=1)
    return ultimo_mes_passado.strftime("%Y-%m")


def _label_mes(mes: str) -> str:
    ano, m = int(mes[:4]), int(mes[5:7])
    return f"{MESES[m - 1]}/{str(ano)[2:]}"


def rodar_fechamento(hoje: datetime.date | None = None,
                     mes: str | None = None) -> dict:
    """`mes` ('AAAA-MM') fecha um mês específico — serve pra repor um fechamento
    que falhou. Sem ele, fecha o mês anterior a `hoje`."""
    hoje = hoje or datetime.date.today()
    mes = mes or _mes_anterior(hoje)
    engine = engine_from_env(); Base.metadata.create_all(engine)
    s = criar_sessao(engine)
    try:
        # A soma por linha da aba Fatura é a MESMA fonte que o resumo diário usa.
        # Sem ela o realizado sai do banco — que é o que zerava a aba Realizado.
        totais, aviso = None, None
        try:
            totais = criar_leitor_fatura_totais()(mes)
        except Exception as e:  # noqa: BLE001
            aviso = f"não consegui ler os totais da aba Fatura: {e}"

        resumo = fechar_mes(s, mes, hoje=hoje.isoformat(), realizado_externo=totais)
        escrever_realizado(s, mes, criar_escritor_realizado(),
                           realizado_externo=totais)
        resumo["fonte_realizado"] = "planilha" if totais is not None else "banco"
        if aviso:
            resumo["totais_aviso"] = aviso

        # coluna do mês fechado na aba 'Orçamentos' (histórico p/ perseguir)
        if totais is not None:
            try:
                limpos = {k: v for k, v in totais.items()
                          if (k or "").strip().upper() != "PGTO FATURA"}
                resumo["orcamento_coluna"] = criar_anexar_coluna_mes()(
                    _label_mes(mes), limpos)
            except Exception as e:  # noqa: BLE001
                resumo["orcamento_coluna_aviso"] = str(e)
        return resumo
    finally:
        s.close(); engine.dispose()


if __name__ == "__main__":
    print(rodar_fechamento())
