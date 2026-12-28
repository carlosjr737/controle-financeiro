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
            linhas.append(f"  {ident}{marca}")
        linhas += ["", "Pra ligar o extrato, copie o id da CONTA CORRENTE e ponha "
                   "em XP_ACCOUNT_IDS_CONTA nas variáveis da Vercel (tipo Config)."]
        return "\n".join(linhas)
    return ("Não consegui listar as contas. O que o banco respondeu:\n"
            + str(resultado)[:600])
