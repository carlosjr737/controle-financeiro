"""Texto da lista de contas do banco (comando /contas do Telegram).

Lógica pura: recebe o que o probe devolveu e monta a mensagem. A chamada de rede
fica no adaptador (`deploy/probe_fatura.probar_contas`).
"""

def formatar_contas(resultado: dict, id_cartao: str | None = None) -> str:
    for itens in (resultado or {}).values():
        if not (isinstance(itens, list) and itens):
            continue
        linhas = ["Suas contas no banco:", ""]
        for a in itens:
            if not isinstance(a, dict):
                continue
            ident = a.get("id") or a.get("account_id") or "?"
            nome = (a.get("name") or a.get("product")
                    or a.get("institution") or "conta")
            tipo = a.get("type") or ""
            marca = "  <- é o cartão, já configurado" if (
                id_cartao and str(ident) == str(id_cartao)) else ""
            linhas.append(f"• {nome}" + (f" ({tipo})" if tipo else ""))
            detalhe = " · ".join(str(a[k]) for k in ("number", "product", "brand")
                                 if a.get(k))
            if detalhe:
                linhas.append(f"  {detalhe}")
            linhas.append(f"  {ident}{marca}")
        linhas += ["", "Pra ligar o extrato, copie o id da CONTA CORRENTE e ponha "
                   "em XP_ACCOUNT_IDS_CONTA nas variáveis da Vercel (tipo Config)."]
        return "\n".join(linhas)
    return ("Não consegui listar as contas. O que o banco respondeu:\n"
            + str(resultado)[:600])


def formatar_extrato(transacoes: list, conta: str, limite: int = 8) -> str:
    """Últimos lançamentos de uma conta, pra conferir o que ela traz — e pra
    comparar duas contas e ver se são a mesma conexão duplicada."""
    if not transacoes:
        return (f"Conta {conta}: nenhum lançamento no período.\n"
                "Pode ser conta sem movimento, ou uma conexão duplicada que não "
                "traz nada.")
    linhas = [f"Conta {conta}: {len(transacoes)} lançamento(s) no período.", ""]
    for t in transacoes[:limite]:
        entrada = (t.get("type") or "").upper() == "CREDIT"
        try:
            valor = abs(float(t.get("amount")))
        except (TypeError, ValueError):
            valor = 0.0
        data = str(t.get("date", ""))[:10]
        desc = (t.get("description") or "")[:34]
        linhas.append(f"{'+' if entrada else '-'} {data} {desc} R$ {valor:,.0f}")
    if len(transacoes) > limite:
        linhas.append(f"... e mais {len(transacoes) - limite}.")
    return "\n".join(linhas)
