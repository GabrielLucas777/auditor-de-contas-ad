"""Linha de comando do auditor.

Uso:
    python -m auditor_ad contas.csv
    python -m auditor_ad contas.csv --inativo-dias 60 --senha-dias 90
"""

from __future__ import annotations

import argparse
import logging
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from .leitura import read_accounts
from .relatorio import write_csv, write_html
from .regras import Limits, audit


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ad-auditor",
        description="Audita contas do Active Directory a partir de um CSV exportado. Somente leitura.",
    )
    parser.add_argument("csv", help="CSV exportado do AD (ver scripts_exportacao/Exportar-ContasAD.ps1)")
    parser.add_argument(
        "--saida",
        default="reports",
        help="Pasta dos relatórios CSV e HTML (padrão: reports)",
    )
    parser.add_argument(
        "--inativo-dias",
        type=int,
        default=90,
        help="Dias sem logon para marcar conta inativa (padrão: 90)",
    )
    parser.add_argument(
        "--senha-dias",
        type=int,
        default=180,
        help="Dias sem trocar a senha para marcar senha antiga (padrão: 180)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    now = datetime.now()
    stamp = now.strftime("%Y%m%d-%H%M%S")
    out_dir = Path(args.saida)
    out_dir.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[
            logging.FileHandler(out_dir / f"auditoria-{stamp}.log", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    log = logging.getLogger("ad-auditor")

    csv_path = Path(args.csv)
    if not csv_path.exists():
        log.error("Arquivo não encontrado: %s", csv_path)
        return 1

    try:
        accounts = read_accounts(csv_path)
    except ValueError as error:
        log.error("Erro lendo o CSV: %s", error)
        return 1

    limits = Limits(
        inactive_days=args.inativo_dias,
        password_age_days=args.senha_dias,
    )
    findings = audit(accounts, now=now, limits=limits)

    csv_out = write_csv(findings, out_dir / f"achados-{stamp}.csv")
    html_out = write_html(accounts, findings, out_dir / f"relatorio-{stamp}.html", now=now)

    by_severity = Counter(f.severity for f in findings)
    log.info("Contas analisadas: %d", len(accounts))
    log.info(
        "Achados: %d (alta: %d, média: %d, baixa: %d)",
        len(findings),
        by_severity.get("alta", 0),
        by_severity.get("media", 0),
        by_severity.get("baixa", 0),
    )
    log.info("CSV: %s", csv_out)
    log.info("HTML: %s", html_out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
