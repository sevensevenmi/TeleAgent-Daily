<div align="center">

# 🛰️ TeleAgent Daily

**Recompensa diária de login do TeleAgent · várias contas · status → claim → status / points**

[简体中文](../README.md) · [English](README.en.md) · [繁體中文](README.zh-Hant.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Português (BR)](README.pt-BR.md)

</div>

> [!IMPORTANT]
> Este projeto é gratuito. É proibido revender, colocar atrás de pagamento,
> cobrar por implantação, fingir ser o autor ou remover avisos de copyright.
> Consulte [NOTICE.md](../NOTICE.md).

## Função

TeleAgent Daily verifica a tarefa diária, envia um único claim quando disponível
e confirma o resultado com uma nova leitura do status e do saldo de pontos.

| Item | Descrição |
| :--- | :--- |
| Entrada | `TELEAGENT_ACCOUNTS` ou variáveis de uma conta |
| Saída | JSON por conta e um JSON final de resumo |
| Ambiente | Python 3.9+ com `requests` |
| Implantação | Windows, Linux, Qinglong, GitHub Actions |
| Sucesso | `claimed_today=true` e aumento do saldo quando o prêmio for > 0 |

## Fluxo

```text
GET checkDayTask
  ├─ claimed_today=true  -> ALREADY_CLAIMED
  └─ claimed_today=false -> GET points/detail
                            -> GET checkTask?type=daily_login
                            -> GET checkDayTask
                            -> GET points/detail
```

HTTP 200 ou um claim bem-sucedido isolado não é sucesso.

## Credenciais

Formato de várias contas:

```text
label|userId|operationToken|operToken
```

`operToken` pode ficar vazio, mas o separador final deve permanecer.

| Variável | Obrigatório | Significado |
| :--- | :---: | :--- |
| `TELEAGENT_USER_ID` | Sim | Header `userId` do portal |
| `TELEAGENT_OPERATION_TOKEN` | Sim | Cookie `operationToken` e `X-Token` |
| `TELEAGENT_OPER_TOKEN` | Não | Cookie `operToken` |

Nunca envie userIds, Tokens, Cookies, relatórios ou screenshots reais ao Git.

## Execução Local

```bash
python -m pip install -r requirements.txt
export TELEAGENT_USER_ID='v1_public_123456'
export TELEAGENT_OPERATION_TOKEN='<operationToken>'
export TELEAGENT_OPER_TOKEN='<operToken>'
python teleagent_daily.py
```

Somente status:

```bash
python teleagent_daily.py --query
```

## Qinglong

1. Instale `requests`.
2. Envie `teleagent_daily.py`.
3. Configure `TELEAGENT_ACCOUNTS` ou as três variáveis de uma conta.
4. Crie uma tarefa com `task teleagent_daily.py`.
5. Execute uma vez por dia às 08:17 de Pequim.

## GitHub Actions

O workflow testa cada push para `main`. A execução diária faz o claim e envia um
relatório JSON. Sem credenciais, o claim agendado é ignorado com um notice.

| Secret | Obrigatório | Valor |
| :--- | :---: | :--- |
| `TELEAGENT_ACCOUNTS` | Um dos dois | Credenciais de várias contas |
| `TELEAGENT_USER_ID` | Um dos dois | userId de uma conta |
| `TELEAGENT_OPERATION_TOKEN` | Um dos dois | operationToken de uma conta |
| `TELEAGENT_OPER_TOKEN` | Não | operToken de uma conta |

O cron é `17 0 * * *` UTC, 08:17 no horário de Pequim.

## Critérios de Sucesso

- `ALREADY_CLAIMED`: `claimed_today=true` antes da execução.
- `CLAIMED`: `claimed_today=true` depois do claim.
- Prêmio > 0 também exige aumento do saldo de pontos.
- `CLAIM_NOT_APPLIED`, `CREDIT_UNCONFIRMED` e `INACTIVE` são falhas.

## Testes

```bash
python -m unittest discover -s tests -v
python -m compileall -q .
python -m ruff check teleagent_daily.py tests
```

Os testes usam fake sessions e não acessam o serviço real.

## Privacidade

O repositório não armazena credenciais nem dados pessoais. Relatórios, Cookies,
arquivos de autenticação e logs são ignorados pelo Git.

## Aviso

Use apenas para automação pessoal lícita. Regras, interfaces, elegibilidade e
saldos são controlados pelo provedor do serviço.

---

[README chinês](../README.md) · [Política de uso](../NOTICE.md) · [Doação e Star History](../README.md#star-trail)
