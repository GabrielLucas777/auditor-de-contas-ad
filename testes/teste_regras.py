"""Um teste por regra, mais os casos que NÃO podem gerar achado."""

import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from auditor_ad.modelos import Account
from auditor_ad.regras import Limits, audit

NOW = datetime(2026, 12, 16, 12, 0, 0)
LIMITS = Limits(inactive_days=90, password_age_days=180)


def conta(**kwargs) -> Account:
    base = dict(
        name="Pessoa Teste",
        login="pessoa.teste",
        email="pessoa@empresa.local",
        department="TI",
        enabled=True,
        last_logon=NOW - timedelta(days=1),
        created=NOW - timedelta(days=365),
        password_never_expires=False,
        password_last_set=NOW - timedelta(days=10),
        groups=["TI"],
    )
    base.update(kwargs)
    return Account(**base)


def regras(accounts):
    return {f.rule for f in audit(accounts, now=NOW, limits=LIMITS)}


def test_conta_limpa_sem_achado():
    assert regras([conta()]) == set()


def test_conta_inativa():
    assert "conta_inativa" in regras([conta(last_logon=NOW - timedelta(days=120))])


def test_conta_nunca_usada():
    assert "conta_nunca_usada" in regras(
        [conta(last_logon=None, created=NOW - timedelta(days=200))]
    )


def test_conta_nova_sem_logon_nao_marca():
    assert "conta_nunca_usada" not in regras(
        [conta(last_logon=None, created=NOW - timedelta(days=10))]
    )


def test_desativada_em_grupo():
    assert "desativada_em_grupo" in regras([conta(enabled=False)])


def test_desativada_sem_grupo_nao_marca():
    assert regras([conta(enabled=False, groups=[])]) == set()


def test_senha_nunca_expira():
    achados = audit([conta(password_never_expires=True)], now=NOW, limits=LIMITS)
    assert achados[0].rule == "senha_nunca_expira"
    assert achados[0].severity == "alta"


def test_senha_antiga():
    assert "senha_antiga" in regras(
        [conta(password_last_set=NOW - timedelta(days=300))]
    )


def test_grupo_privilegiado():
    assert "grupo_privilegiado" in regras([conta(groups=["TI", "Domain Admins"])])


def test_cadastro_incompleto():
    assert "cadastro_incompleto" in regras([conta(department="", email="")])


def test_limite_configuravel():
    conta_parada = conta(last_logon=NOW - timedelta(days=45))
    assert "conta_inativa" not in regras([conta_parada])
    achados = audit(
        [conta_parada], now=NOW, limits=Limits(inactive_days=30, password_age_days=180)
    )
    assert {f.rule for f in achados} == {"conta_inativa"}
