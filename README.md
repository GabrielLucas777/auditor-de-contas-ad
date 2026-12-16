# Auditor de contas do Active Directory

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Somente leitura](https://img.shields.io/badge/modo-somente%20leitura-green)
![Testes](https://img.shields.io/badge/testes-14%20passando-brightgreen)

Conta de funcionário que saiu e continua ativa. Senha que nunca expira.
Gente em grupo de administrador sem ninguém lembrar por quê. Quem
trabalha com suporte conhece essa base: ela cresce sozinha e ninguém
revisa, porque revisar na mão, conta por conta, não escala.

Esse projeto faz a revisão em segundos. Ele lê um CSV exportado do
Active Directory e devolve um relatório com o que está errado, a
gravidade de cada problema e o que fazer com cada conta. Ele não
altera nada no AD: só lê, aponta e recomenda. Quem decide e executa
continua sendo a pessoa responsável pelo ambiente.

## O que ele encontra

- Conta ativa sem logon há mais de 90 dias
- Conta criada e nunca usada
- Conta desativada que continua dentro de grupo
- Senha configurada para nunca expirar
- Senha sem trocar há mais de 180 dias
- Conta ativa em grupo privilegiado, tipo Domain Admins
- Conta ativa sem departamento ou e-mail no cadastro

Os limites de dias são configuráveis na linha de comando.

## Como usar

1. Exporte as contas do AD com o script PowerShell incluído
   (somente leitura, roda com RSAT ou num controlador de domínio):

```powershell
.\scripts\Exportar-ContasAD.ps1 -Saida .\contas-ad.csv
```

2. Rode o auditor apontando para o CSV:

```bash
PYTHONPATH=src python -m auditor_ad contas-ad.csv
```

No Windows, o equivalente é:

```powershell
$env:PYTHONPATH = "src"
python -m auditor_ad contas-ad.csv
```

3. Abra o relatório HTML gerado na pasta `reports`. Junto dele sai
   um CSV com os achados, para filtrar e acompanhar a correção, e um
   log da execução.

Para testar sem AD, use os dados sintéticos de laboratório:

```bash
PYTHONPATH=src python -m auditor_ad exemplos/contas-exemplo.csv
```

## Exemplo de saída

Com as 6 contas sintéticas do exemplo, o auditor encontra 9 achados.
Um trecho do CSV gerado:

```csv
severidade;regra;login;nome;detalhe;recomendacao
Alta;senha_nunca_expira;carla.mendes;Carla Mendes;Senha configurada para nunca expirar.;Tirar a exceção e deixar a política de senha valer, ou documentar o motivo.
Alta;grupo_privilegiado;diego.rocha;Diego Rocha;Conta ativa em grupo privilegiado: Domain Admins.;Confirmar se precisa mesmo desse acesso. Privilégio parado é risco parado.
Média;conta_inativa;bruno.lima;Bruno Lima;Conta ativa sem logon há 188 dias (limite: 90).;Confirmar se a pessoa ainda usa a conta. Se não usa, desativar.
```

O HTML traz o resumo no topo (contas analisadas, ativas, desativadas
e achados por severidade) e a tabela completa embaixo.

## Estrutura

```text
src/auditor_ad/
  leitura.py   leitura do CSV exportado (aceita o formato do script e o cru do PowerShell)
  regras.py    as 7 regras de auditoria, uma função por regra
  relatorio.py   relatório em CSV e HTML
  linha_de_comando.py      linha de comando e log de execução
scripts_exportacao/
  Exportar-ContasAD.ps1   exportação somente leitura do AD
exemplos/
  contas-exemplo.csv      dados sintéticos de laboratório
testes/
  teste_regras.py           um teste por regra, incluindo o que não pode gerar achado
  teste_leitura.py          leitura de CSV, datas e grupos
```

## Testes

```bash
python -m pytest testes -q
```

## Limites honestos

- A v1 não conecta direto no AD. Ela trabalha sobre o CSV exportado,
  de propósito: assim dá para auditar sem dar acesso de escrita nem
  rodar código dentro do ambiente de produção.
- `LastLogonDate` do AD é replicado com atraso entre controladores.
  Para conta perto do limite de dias, vale confirmar antes de desativar.
- Conta de serviço pode cair em regra de senha antiga ou nunca usada.
  O relatório aponta, a decisão continua humana.

## Autor

Gabriel Santos
