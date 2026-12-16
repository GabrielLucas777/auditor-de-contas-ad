"""Modelos de dados do auditor.

Uma conta do AD vira um objeto Account. Um problema encontrado vira um
Finding, com severidade e recomendação direta do que fazer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class Account:
    name: str
    login: str
    email: str = ""
    department: str = ""
    enabled: bool = True
    last_logon: datetime | None = None
    created: datetime | None = None
    password_never_expires: bool = False
    password_last_set: datetime | None = None
    groups: list[str] = field(default_factory=list)


@dataclass
class Finding:
    rule: str
    severity: str  # alta, media ou baixa
    login: str
    name: str
    detail: str
    recommendation: str
