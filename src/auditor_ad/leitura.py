"""Leitura do CSV exportado do Active Directory.

Aceita os nomes de coluna que o script de exportação gera e também os
nomes crus do PowerShell (Name, SamAccountName, Enabled etc.), pra
funcionar com exportação feita na mão.

Datas aceitas: ISO (2026-12-01), com hora, e formato brasileiro
(01/12/2026). Campo vazio vira None, nunca quebra a leitura.
"""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

from .modelos import Account

# nome interno -> possíveis nomes de coluna no CSV (minúsculos)
COLUMN_ALIASES = {
    "name": ["nome", "name", "displayname"],
    "login": ["login", "samaccountname", "usuario", "usuário"],
    "email": ["email", "e-mail", "mail", "userprincipalname"],
    "department": ["departamento", "department"],
    "enabled": ["ativo", "enabled", "habilitado"],
    "last_logon": ["ultimo_logon", "último_logon", "lastlogondate", "last_logon"],
    "created": ["criacao", "criação", "whencreated", "created"],
    "password_never_expires": [
        "senha_nunca_expira",
        "passwordneverexpires",
    ],
    "password_last_set": [
        "ultima_troca_senha",
        "última_troca_senha",
        "passwordlastset",
    ],
    "groups": ["grupos", "groups", "memberof"],
}

TRUE_VALUES = {"true", "1", "sim", "yes", "verdadeiro"}
DATE_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M:%S",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y",
)


def parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None or value.strip() == "":
        return default
    return value.strip().lower() in TRUE_VALUES


def parse_date(value: str | None) -> datetime | None:
    if value is None or value.strip() == "":
        return None
    text = value.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def parse_groups(value: str | None) -> list[str]:
    """Grupos vêm separados por ';'. Se vier DN completo do AD
    (CN=Domain Admins,OU=...), fica só o nome do grupo."""
    if not value or value.strip() == "":
        return []
    groups = []
    for part in value.split(";"):
        part = part.strip()
        if not part:
            continue
        if part.upper().startswith("CN="):
            part = part[3:].split(",")[0].strip()
        groups.append(part)
    return groups


def _map_columns(fieldnames: list[str]) -> dict[str, str]:
    lowered = {name.strip().lower(): name for name in fieldnames if name}
    mapping = {}
    for internal, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in lowered:
                mapping[internal] = lowered[alias]
                break
    return mapping


def read_accounts(csv_path: str | Path) -> list[Account]:
    path = Path(csv_path)
    # utf-8-sig lê CSV do Excel/PowerShell com BOM sem sujar a 1ª coluna
    with path.open(newline="", encoding="utf-8-sig") as handle:
        sample = handle.read(4096)
        handle.seek(0)
        delimiter = ";" if sample.count(";") > sample.count(",") else ","
        reader = csv.DictReader(handle, delimiter=delimiter)
        if not reader.fieldnames:
            raise ValueError("CSV vazio ou sem cabeçalho.")
        mapping = _map_columns(reader.fieldnames)
        if "login" not in mapping:
            raise ValueError(
                "Não achei a coluna de login (login ou SamAccountName) no CSV."
            )

        accounts = []
        for row in reader:
            def get(field_name: str) -> str:
                column = mapping.get(field_name)
                return (row.get(column) or "").strip() if column else ""

            login = get("login")
            if not login:
                continue
            accounts.append(
                Account(
                    name=get("name") or login,
                    login=login,
                    email=get("email"),
                    department=get("department"),
                    enabled=parse_bool(get("enabled"), default=True),
                    last_logon=parse_date(get("last_logon")),
                    created=parse_date(get("created")),
                    password_never_expires=parse_bool(
                        get("password_never_expires")
                    ),
                    password_last_set=parse_date(get("password_last_set")),
                    groups=parse_groups(get("groups")),
                )
            )
    return accounts
