# Demonstração em `teste.opero.com.pt` e Peco limpo em `peco.opero.com.pt`

> Desenho curto, de 2026-12-27. Aprovado em conversa pelo TM: «base completamente nova», para partilhar com o sócio.

## Intenção

- `teste.opero.com.pt`: uma **base de dados nova e separada**, cheia de dados inventados, para o TM e o sócio mostrarem o Opero a quem quiserem. Pode ser apagada e refeita a qualquer momento.
- `peco.opero.com.pt`: o grupo real do cliente piloto, **vazio**, só para mostrar que o endereço já existe. Fica na base real (`opero`).

## Objetivos

- Os dados reais do Peco (trabalhadores, vendas) nunca partilham base com contas de palavra-passe conhecida.
- Repor a demonstração é um comando, com datas frescas (as vendas sintéticas vão «do dia 1 do mês passado até ontem» e envelhecem).
- Uma atualização de código chega às duas instâncias.

## Fora do âmbito

- Reposição automática por temporizador (só o TM e o sócio usam; repõe-se à mão quando precisar).
- Backups da base de demonstração (refaz-se do zero).
- Domínio próprio do cliente, página pública por empresa, outros endereços de demonstração.

## Alternativas consideradas

| Via | Porque não |
|---|---|
| Mesmo PostgreSQL e mesma base, grupo `teste` à parte | Não é uma base nova, e uma conta com palavra-passe pública ficava ao lado dos dados reais do Peco |
| Escolher a base conforme o endereço, dentro do Django | Mexe em migrações, sessões e cache; arriscado para o que traz |
| Outra VPS | Cerca de 20 € por mês para uma coisa que se refaz do zero |
| **Escolhida: segunda base e segundo serviço na mesma VPS** | Mesma máquina, mesmo código, isolamento completo dos dados |

## Desenho

1. **Base** `opero_demo` no mesmo PostgreSQL, com o seu utilizador (`opero_demo`) e a sua palavra-passe. O `migrate` cria também a tabela da cache.
2. **Serviço** `opero-demo.service`: o mesmo código (`/srv/opero/app`), a escutar em `127.0.0.1:8001`, com um `.env.demo` próprio, escolhido por `OPERO_ENV_FILE` para o `.env` real nunca se ler (`DATABASE_URL` da base nova, `DJANGO_SECRET_KEY` diferente da real, o resto igual). As sessões ficam separadas.
3. **Caddy**: `teste.opero.com.pt` vai para a porta 8001; o resto fica na 8000. O certificado wildcard já cobre o nome.
4. **Comando `repor_demo`** (novo, em `core/management/commands/`): só corre com `DATABASE_URL` a apontar para uma base cujo nome acaba em `_demo` (recusa-se a correr na `opero`); apaga os dados da base (o esquema fica, o `migrate` é à parte), limpa a cache e chama o `demo`; recusa também um `DATABASE_URL` com `dbname` ou `service` nas opções. O `demo` passa a criar o grupo com o endereço `teste` e o nome «Grupo Tasca» (hoje o endereço sai do nome da casa).
5. **Palavra-passe das contas de demonstração:** o repositório é público, por isso `demo1234` não pode ser a palavra-passe de um endereço público. Com um endereço, o `admin@tasca.pt` deixa de ser superutilizador. O `demo` lê `OPERO_DEMO_PASSWORD` do ambiente; sem ela, gera uma e imprime-a no fim. (Decisão minha; o dev e os testes continuam com `demo1234` por omissão.)
6. **Peco:** no admin da plataforma (`opero.com.pt/admin/`, base real), criar o Grupo com o endereço `peco` e as casas «Peco no Mercado» e «Peco no Foco», mais a conta de Admin do grupo. O grupo `teste` que hoje está na base real é desativado ou apagado (está vazio).
7. **Documentação:** nova secção no `docs/deploy.md` («Demonstração») com estes passos e o comando de reposição; a regra «nunca correr o `demo` na base `opero`» mantém-se.
8. **Atualizar** (`deploy.md`, secção 9): além de `systemctl restart opero`, também `opero-demo`, e o `migrate` corre nas duas bases.

## O que fica ao critério de quem constrói

- Pormenores do `repor_demo` (como apagar: `flush` ou recriar a base).
- Se o superutilizador de demonstração se mantém (na base de demonstração não vê dados reais, por isso é inofensivo).
- Nomes exatos dos ficheiros de serviço.

## Riscos

- Um `repor_demo` na base errada apagava dados reais: por isso a recusa pelo nome da base, e o teste que a cobre.
- A porta 8001 só escuta em `127.0.0.1`, nunca aberta no `ufw`.
