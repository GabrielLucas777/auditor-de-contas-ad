"""Leitura do CSV: formato do script, formato cru do PowerShell e datas."""

import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from auditor_ad.leitura import parse_date, parse_groups, read_accounts

EXAMPLE = Path(__file__).resolve().parents[1] / "exemplos" / "contas-exemplo.csv"


def test_le_exemplo():
    accounts = read_accounts(EXAMPLE)
    assert len(accounts) == 6
    ana = accounts[0]
    assert ana.login == "ana.souza"
    assert ana.enabled is True
    assert ana.groups == ["Financeiro", "VPN"]
    assert ana.last_logon == datetime(2026, 12, 14, 9, 12)


def test_colunas_crus_powershell(tmp_path):
    csv_file = tmp_path / "cru.csv"
    csv_file.write_text(
        "Name,SamAccountName,Enabled,LastLogonDate,MemberOf\n"
        'Joao,joao.silva,True,2026-12-01 08:00:00,"CN=Domain Admins,OU=Grupos,DC=empresa,DC=local"\n',
        encoding="utf-8",
    )
    accounts = read_accounts(csv_file)
    assert accounts[0].login == "joao.silva"
    assert accounts[0].groups == ["Domain Admins"]


def test_datas_e_vazios():
    assert parse_date("01/12/2026") == datetime(2026, 12, 1)
    assert parse_date("") is None
    assert parse_date("lixo") is None
    assert parse_groups("") == []
