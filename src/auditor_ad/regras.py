"""Regras de auditoria.

Cada regra é uma função que recebe a conta, a data de referência e os
limites, e devolve um Finding ou None. Limite é configurável pela CLI,
nada de número mágico escondido no código.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from .modelos import Account, Finding

PRIVILEGED_GROUPS = {
    "domain admins",
    "enterprise admins",
    "schema admins",
    "administrators",
    "account operators",
    "backup operators",
    "server operators",
}


@dataclass
class Limits:
    inactive_days: int = 90
    password_age_days: int = 180


def _days_between(start: datetime, end: datetime) -> int:
    return (end - start).days


def rule_inactive(account: Account, now: datetime, limits: Limits) -> Finding | None:
    if not account.enabled or account.last_logon is None:
        return None
    days = _days_between(account.last_logon, now)
    if days <= limits.inactive_days:
        return None
    return Finding(
        rule="conta_inativa",
        severity="media",
        login=account.login,
        name=account.name,
        detail=f"Conta ativa sem logon há {days} dias (limite: {limits.inactive_days}).",
        recommendation="Confirmar se a pessoa ainda usa a conta. Se não usa, desativar.",
    )


def rule_never_used(account: Account, now: datetime, limits: Limits) -> Finding | None:
    if account.last_logon is not None or account.created is None:
        return None
    days = _days_between(account.created, now)
    if days <= limits.inactive_days:
        return None
    return Finding(
        rule="conta_nunca_usada",
        severity="media",
        login=account.login,
        name=account.name,
        detail=f"Conta criada há {days} dias e nunca fez logon.",
        recommendation="Se não é conta de serviço conhecida, desativar ou apagar.",
    )


def rule_disabled_in_group(account: Account, now: datetime, limits: Limits) -> Finding | None:
    if account.enabled or not account.groups:
        return None
    return Finding(
        rule="desativada_em_grupo",
        severity="baixa",
        login=account.login,
        name=account.name,
        detail=f"Conta desativada ainda em {len(account.groups)} grupo(s): {', '.join(account.groups)}.",
        recommendation="Remover dos grupos. Se a conta voltar, o acesso antigo volta junto.",
    )


def rule_password_never_expires(account: Account, now: datetime, limits: Limits) -> Finding | None:
    if not account.enabled or not account.password_never_expires:
        return None
    return Finding(
        rule="senha_nunca_expira",
        severity="alta",
        login=account.login,
        name=account.name,
        detail="Senha configurada para nunca expirar.",
        recommendation="Tirar a exceção e deixar a política de senha valer, ou documentar o motivo.",
    )


def rule_old_password(account: Account, now: datetime, limits: Limits) -> Finding | None:
    if not account.enabled or account.password_last_set is None:
        return None
    days = _days_between(account.password_last_set, now)
    if days <= limits.password_age_days:
        return None
    return Finding(
        rule="senha_antiga",
        severity="media",
        login=account.login,
        name=account.name,
        detail=f"Senha sem trocar há {days} dias (limite: {limits.password_age_days}).",
        recommendation="Forçar troca no próximo logon e conferir se a conta é de pessoa ou de serviço.",
    )


def rule_privileged_group(account: Account, now: datetime, limits: Limits) -> Finding | None:
    if not account.enabled:
        return None
    privileged = [g for g in account.groups if g.strip().lower() in PRIVILEGED_GROUPS]
    if not privileged:
        return None
    return Finding(
        rule="grupo_privilegiado",
        severity="alta",
        login=account.login,
        name=account.name,
        detail=f"Conta ativa em grupo privilegiado: {', '.join(privileged)}.",
        recommendation="Confirmar se precisa mesmo desse acesso. Privilégio parado é risco parado.",
    )


def rule_missing_info(account: Account, now: datetime, limits: Limits) -> Finding | None:
    if not account.enabled:
        return None
    missing = []
    if not account.department:
        missing.append("departamento")
    if not account.email:
        missing.append("e-mail")
    if not missing:
        return None
    return Finding(
        rule="cadastro_incompleto",
        severity="baixa",
        login=account.login,
        name=account.name,
        detail=f"Conta ativa sem {' e '.join(missing)} no cadastro.",
        recommendation="Completar o cadastro. Sem departamento, ninguém sabe de quem é a conta.",
    )


RULES = [
    rule_inactive,
    rule_never_used,
    rule_disabled_in_group,
    rule_password_never_expires,
    rule_old_password,
    rule_privileged_group,
    rule_missing_info,
]

SEVERITY_ORDER = {"alta": 0, "media": 1, "baixa": 2}


def audit(
    accounts: list[Account],
    now: datetime | None = None,
    limits: Limits | None = None,
) -> list[Finding]:
    now = now or datetime.now()
    limits = limits or Limits()
    findings: list[Finding] = []
    for account in accounts:
        for rule in RULES:
            finding = rule(account, now, limits)
            if finding is not None:
                findings.append(finding)
    findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.login, f.rule))
    return findings
