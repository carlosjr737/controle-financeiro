"""Texto da lista de contas do banco (comando /contas do Telegram).

Lógica pura: recebe o que o probe devolveu e monta a mensagem. A chamada de rede
fica no adaptador (`deploy/probe_fatura.probar_contas`).
"""
from controle_financeiro.apresentacao import nome_para_tela

def _saldo(conta: dict):
    """Saldo da conta, se o banco mandar. O nome do campo varia (balance,
    currentBalance, availableBalance, saldo) e o valor às vezes vem aninhado
    como {"amount": 1, "currency": "BRL"}."""
    for chave, valor in (conta or {}).items():
        k = str(chave).lower()
        if "balance" not in k and "saldo" not in k:
            continue
        if isinstance(valor, bool):
            continue
        if isinstance(valor, (int, float)):
            return float(valor)
        if isinstance(valor, dict):
            for interna in ("amount", "value", "valor"):
                v = valor.get(interna)
                if isinstance(v, (int, float)) and not isinstance(v, bool):
                    return float(v)
    return None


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
            partes = [str(a[k]) for k in ("number", "product", "brand") if a.get(k)]
            saldo = _saldo(a)
            if saldo is not None:
                partes.append(f"saldo R$ {saldo:,.2f}".replace(",", "@")
                              .replace(".", ",").replace("@", "."))
            if partes:
                linhas.append("  " + " · ".join(partes))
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
        desc = nome_para_tela(t.get("description") or "", 34)
        linhas.append(f"{'+' if entrada else '-'} {data} {desc} R$ {valor:,.0f}")
    if len(transacoes) > limite:
        linhas.append(f"... e mais {len(transacoes) - limite}.")
    return "\n".join(linhas)


def resumir_historico(transacoes: list) -> str:
    """Quanto extrato o banco realmente entrega, mês a mês.

    Serve pra saber se dá pra importar o ano inteiro: quem decide a janela de
    histórico é o banco, não o robô.
    """
    if not transacoes:
        return ("Nenhum lançamento no período pedido. O banco pode não guardar "
                "histórico tão antigo nessa conexão.")
    meses = {}
    mais_antigo = None
    for t in transacoes:
        data = str(t.get("date", ""))[:10]
        if len(data) < 7:
            continue
        try:
            valor = abs(float(t.get("amount")))
        except (TypeError, ValueError):
            valor = 0.0
        entrada = (t.get("type") or "").upper() == "CREDIT"
        m = meses.setdefault(data[:7], {"n": 0, "entrou": 0.0, "saiu": 0.0})
        m["n"] += 1
        m["entrou" if entrada else "saiu"] += valor
        if mais_antigo is None or data < mais_antigo:
            mais_antigo = data
    linhas = [f"Extrato disponível: {len(meses)} mes(es), "
              f"{len(transacoes)} lançamentos.",
              f"Mais antigo: {mais_antigo}", ""]
    for mes in sorted(meses, reverse=True):
        d = meses[mes]
        linhas.append(f"{mes}: {d['n']:>3} lanç.  "
                      f"saiu R$ {d['saiu']:,.0f}  entrou R$ {d['entrou']:,.0f}"
                      .replace(",", "."))
    return "\n".join(linhas)


def formatar_resultado_ciclo(resultado: dict) -> str:
    """Resumo do que a rodada fez, pra responder o /rodar no Telegram."""
    r = resultado or {}
    linhas = ["Rodada concluída."]

    cartao = r.get("ingestao") or {}
    if cartao:
        linhas.append(f"Cartão: {cartao.get('novas', 0)} novo(s) "
                      f"de {cartao.get('recebidas', 0)} lido(s).")
    for tipo, d in (r.get("ingestao_extra") or {}).items():
        linhas.append(f"Conta ({tipo}): {d.get('novas', 0)} novo(s) "
                      f"de {d.get('recebidas', 0)} lido(s).")

    fatura = r.get("fatura")
    if isinstance(fatura, str):
        linhas.append(f"Planilha: {fatura}")
    elif isinstance(fatura, dict):
        for mes, d in fatura.items():
            if isinstance(d, dict):
                linhas.append(f"Planilha {mes}: {d.get('anexadas', 0)} linha(s) "
                              f"nova(s), {d.get('atualizadas', 0)} atualizada(s).")

    # efeito das regras: sem isso ninguém vê se a aba Regras está funcionando
    if r.get("regras") is not None:
        linhas.append(f"Regras lidas da planilha: {r['regras']}.")
    if r.get("reclassificados"):
        linhas.append(f"Reclassificados com as regras: {r['reclassificados']}.")
    if r.get("revisao_enviada") is not None:
        linhas.append(f"Mandei {r['revisao_enviada']} pra você classificar.")
    fila = r.get("fila")
    if fila:
        linhas.append(f"Ainda na fila, no total: {fila}.")
    elif fila == 0:
        linhas.append("Fila zerada: nada esperando classificação. 🎉")

    avisos = [f"{k}: {v}" for k, v in r.items() if k.endswith("_aviso")]
    if avisos:
        linhas.append("")
        linhas.append("Avisos:")
        linhas += [f"  - {a}" for a in avisos]

    if len(linhas) == 1:
        linhas.append("Nada novo pra registrar.")
    return "\n".join(linhas)
