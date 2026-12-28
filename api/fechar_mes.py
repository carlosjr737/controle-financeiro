"""Rota do fechamento mensal (cron do dia 1º), separada do ciclo diário.

GET /api/fechar_mes            -> fecha o mês anterior
GET /api/fechar_mes?mes=2026-10 -> repõe um fechamento que falhou
Protegida por CRON_SECRET (Authorization: Bearer). Se falhar, avisa no Telegram
em vez de morrer calado.
"""
import os, sys, json
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from deploy.runner import cron_autorizado
from deploy.fechar_mes_main import rodar_fechamento


def _avisar_dono(texto: str) -> None:
    """Melhor esforço: o aviso de falha vai só pro dono, não pros destinos extras."""
    try:
        from deploy.telegram_envio import avisar_dono
        avisar_dono(texto)
    except Exception:  # noqa: BLE001
        pass


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if not cron_autorizado(self.headers.get("Authorization"),
                               os.environ.get("CRON_SECRET")):
            return self._responder(401, {"ok": False, "erro": "nao autorizado"})
        mes = (parse_qs(urlparse(self.path).query).get("mes") or [None])[0]
        try:
            resumo = rodar_fechamento(mes=mes)
            if resumo.get("fonte_realizado") == "banco":
                _avisar_dono(
                    f"⚠️ Fechamento de {resumo['mes']} usou o banco, não a aba "
                    f"Fatura — confira o Realizado. {resumo.get('totais_aviso','')}")
            self._responder(200, {"ok": True, "fechamento": resumo})
        except Exception as e:  # noqa: BLE001
            _avisar_dono(f"⚠️ O fechamento do mês falhou: {e}")
            self._responder(500, {"ok": False, "erro": str(e)})

    def _responder(self, code, payload):
        body = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)
