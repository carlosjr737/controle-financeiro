# controle_financeiro/sheets/realizado_writer.py
from typing import Callable
from controle_financeiro.fechamento import gerar_linhas_realizado

def escrever_realizado(sessao, mes: str,
                       escritor: Callable[[str, list], int],
                       realizado_externo: dict | None = None) -> int:
    """Gera as linhas do realizado e delega a escrita a um `escritor(aba, linhas)`.
    Em produção, o escritor é um adaptador da Google Sheets API que cria/atualiza
    a aba 'Realizado <mes>'. Nos testes é injetado um fake.
    `realizado_externo` é a soma por linha da aba Fatura — sem ela o realizado sai
    do banco, que é o que zerava a aba em produção."""
    linhas = gerar_linhas_realizado(sessao, mes, realizado_externo=realizado_externo)
    return escritor(f"Realizado {mes}", linhas)
