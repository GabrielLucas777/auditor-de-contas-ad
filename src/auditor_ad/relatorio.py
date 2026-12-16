"""Saída da auditoria: CSV dos achados e HTML com resumo.

O HTML é um arquivo só, sem dependência externa, pra abrir em qualquer
navegador e mandar pro gestor sem instalar nada.
"""

from __future__ import annotations

import csv
import html
from collections import Counter
from datetime import datetime
from pathlib import Path

from .modelos import Account, Finding

SEVERITY_LABEL = {"alta": "Alta", "media": "Média", "baixa": "Baixa"}
SEVERITY_COLOR = {"alta": "#c0392b", "media": "#d4850a", "baixa": "#5d6d7e"}


def write_csv(findings: list[Finding], path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, delimiter=";")
        writer.writerow(
            ["severidade", "regra", "login", "nome", "detalhe", "recomendacao"]
        )
        for finding in findings:
            writer.writerow(
                [
                    SEVERITY_LABEL[finding.severity],
                    finding.rule,
                    finding.login,
                    finding.name,
                    finding.detail,
                    finding.recommendation,
                ]
            )
    return path


def write_html(
    accounts: list[Account],
    findings: list[Finding],
    path: str | Path,
    now: datetime | None = None,
) -> Path:
    now = now or datetime.now()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)

    by_severity = Counter(f.severity for f in findings)
    enabled = sum(1 for a in accounts if a.enabled)
    disabled = len(accounts) - enabled

    rows = []
    for finding in findings:
        color = SEVERITY_COLOR[finding.severity]
        rows.append(
            "<tr>"
            f'<td><span class="sev" style="background:{color}">'
            f"{SEVERITY_LABEL[finding.severity]}</span></td>"
            f"<td>{html.escape(finding.login)}</td>"
            f"<td>{html.escape(finding.name)}</td>"
            f"<td>{html.escape(finding.detail)}</td>"
            f"<td>{html.escape(finding.recommendation)}</td>"
            "</tr>"
        )
    if not rows:
        rows.append('<tr><td colspan="5">Nenhum achado. Base limpa.</td></tr>')

    document = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Auditoria de contas do Active Directory</title>
<style>
  body {{ font-family: Segoe UI, Arial, sans-serif; margin: 32px; color: #1c2833; }}
  h1 {{ font-size: 22px; margin-bottom: 4px; }}
  .meta {{ color: #5d6d7e; margin-bottom: 24px; }}
  .cards {{ display: flex; gap: 12px; flex-wrap: wrap; margin-bottom: 24px; }}
  .card {{ border: 1px solid #d5dbdb; border-radius: 8px; padding: 12px 18px; min-width: 130px; }}
  .card b {{ font-size: 26px; display: block; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border-bottom: 1px solid #e5e8e8; padding: 8px 10px; text-align: left; vertical-align: top; }}
  th {{ background: #f2f4f4; }}
  .sev {{ color: #fff; border-radius: 4px; padding: 2px 8px; font-size: 12px; font-weight: 600; }}
</style>
</head>
<body>
<h1>Auditoria de contas do Active Directory</h1>
<p class="meta">Gerado em {now.strftime('%d/%m/%Y %H:%M')} · somente leitura, nenhuma conta foi alterada</p>
<div class="cards">
  <div class="card"><b>{len(accounts)}</b>contas analisadas</div>
  <div class="card"><b>{enabled}</b>ativas</div>
  <div class="card"><b>{disabled}</b>desativadas</div>
  <div class="card"><b>{len(findings)}</b>achados</div>
  <div class="card"><b>{by_severity.get('alta', 0)}</b>severidade alta</div>
  <div class="card"><b>{by_severity.get('media', 0)}</b>severidade média</div>
  <div class="card"><b>{by_severity.get('baixa', 0)}</b>severidade baixa</div>
</div>
<table>
<tr><th>Severidade</th><th>Login</th><th>Nome</th><th>Problema</th><th>O que fazer</th></tr>
{''.join(rows)}
</table>
</body>
</html>
"""
    path.write_text(document, encoding="utf-8")
    return path
