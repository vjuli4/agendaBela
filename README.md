# AgendaBela

Aplicação web de agendamento desenvolvida com Python e Django para profissionais
que oferecem atendimento por horário. O projeto permite que o prestador configure
serviços, disponibilidade e bloqueios, enquanto o cliente realiza o agendamento
em uma página pública personalizada.

A principal proposta do produto é permitir que o profissional tenha sua própria
landing page com identidade visual, catálogo de serviços e horários disponíveis.
Com um único endereço público, o cliente conhece o negócio, escolhe o atendimento
desejado e solicita uma vaga sem precisar trocar mensagens para encontrar horários.

Neste estágio, a interface foi pensada inicialmente para profissionais de beleza,
mas a arquitetura já separa serviços, horários e agendamentos em modelos reutilizáveis.
O próximo objetivo é tornar o sistema verdadeiramente horizontal, atendendo negócios
como barbearias, clínicas, consultorias e outros estabelecimentos por serviço e horário.

> Projeto em evolução, desenvolvido como estudo prático de desenvolvimento backend
> com Django, modelagem de dados, regras de negócio e interface responsiva.

## Telas

As imagens abaixo usam dados fictícios criados apenas para demonstração.

### Landing page pública e horários disponíveis

![Landing page de agendamento da AgendaBela](docs/screenshots/landingpage.png)

### Painel da profissional

![Dashboard de gestão da AgendaBela](docs/screenshots/telaprofissional.png)

## Por que este projeto?

A ideia surgiu para reduzir um processo que costuma acontecer diretamente pelo
WhatsApp ou Instagram: procurar horários disponíveis, confirmar a duração do
serviço, informar um profissional e evitar conflitos.

A aplicação oferece uma alternativa simples: o cliente visualiza apenas os horários
compatíveis com o serviço escolhido e envia um pedido. A profissional gerencia os
pedidos em um painel próprio e pode aprovar ou recusar a solicitação.

A landing page é criada a partir das informações cadastradas no painel. Nome,
apresentação, foto, cor principal, serviços e horários passam a compor um endereço
próprio que pode ser compartilhado na bio das redes sociais ou em outros canais.

## Stack principal

- **Python**
- **Django**
- **SQLite** para desenvolvimento
- **HTML, CSS e JavaScript**
- **HTMX** para atualização parcial da agenda
- **Django Forms** para validação
- **django-ratelimit** para proteção básica contra abuso
- **WhiteNoise** para arquivos estáticos em produção
- **Gunicorn** para execução WSGI

## Destaques técnicos

- Modelagem separada de profissionais, serviços, horários, bloqueios e agendamentos.
- Páginas públicas isoladas por slug exclusivo.
- Rotas e consultas protegidas contra acesso a dados de outros profissionais.
- Cálculo de disponibilidade baseado na duração do serviço e no intervalo configurado.
- Verificação de conflitos com agendamentos pendentes, agendamentos confirmados e bloqueios.
- Validação de disponibilidade no servidor antes da confirmação do agendamento.
- Transação com trava do profissional para reduzir reservas simultâneas.
- Cadastro de usuários e perfis profissionais em uma única operação transacional.
- Validação de WhatsApp, fotos, preços, durações e configurações do perfil.
- Limite de requisições nas rotas públicas mais sensíveis.
- Interface construída com templates e componentes server-side.

## Ideia do projeto

1. A profissional cria um endereço público único, por exemplo:
   `https://seu-dominio.com/maria-nails/`.
2. O link é divulgado na bio ou em anúncios.
3. A cliente seleciona o atendimento e visualiza somente horários realmente disponíveis.
4. O pedido é enviado para o painel da profissional.
5. A profissional confirma ou recusa o pedido.
6. A ação abre uma conversa no WhatsApp com uma mensagem pronta.

## Funcionalidades

### Página pública

- Landing page pública criada com base no perfil e nas configurações do profissional.
- Endereço único no formato `/{slug}/`, compartilhável em redes sociais e mensagens.
- Identidade visual configurável pelo profissional.
- Apresentação do negócio com nome, foto e biografia.
- Catálogo de serviços ativos, com preço, descrição, duração e foto.
- Dias apresentados de acordo com os horários cadastrados.
- Agenda limitada por uma quantidade configurável de dias futuros.
- Horários carregados dinamicamente com HTMX.
- Respeito à duração do serviço, ao intervalo entre horários e à antecedência mínima.
- Bloqueio de horários conflitantes com agendamentos ou folgas.
- Verificação de disponibilidade novamente no momento da criação do agendamento.
- Proteção contra cadastro duplicado durante concorrência.
- Máscara de telefone e consentimento para uso dos dados no WhatsApp.
- Limite de requisições para a consulta de horários e o envio de pedidos.

### Painel da profissional

- Cadastro e autenticação com e-mail e senha.
- Dashboard com pedidos pendentes, atendimentos do dia e da semana.
- Total previsto no mês com base nos atendimentos confirmados.
- Listas separadas para pendentes, confirmados e histórico.
- Aprovação, recusa e cancelamento de agendamentos.
- Cadastro, edição, ativação e pausa de serviços.
- Definição de várias faixas de atendimento por dia da semana.
- Bloqueio de dias inteiros, períodos de férias ou horários específicos.
- Personalização do nome do negócio, biografia, WhatsApp, foto e cor principal.
- Configuração da antecedência, da quantidade de dias futuros e do intervalo dos horários.
- Geração de links diretos para conversar com a cliente pelo WhatsApp.

## Estados de um agendamento

| Estado | Significado |
|---|---|
| Pendente | Pedido criado pela cliente e aguardando resposta |
| Confirmado | Horário aprovado pela profissional |
| Recusado | Pedido recusado pela profissional |
| Cancelado | Atendimento confirmado que foi cancelado |

Horários pendentes ou confirmados continuam ocupados até serem recusados ou
cancelados. Horários recusados não passam a ocupar a agenda.

## Fluxo da aplicação

### 1. Cadastro da profissional

O usuário acessa `/conta/cadastro/`, informa o nome do negócio, endereço público,
WhatsApp, e-mail e senha. O formulário cria, em uma única transação:

- um usuário do Django;
- o perfil `Profissional`;
- a relação entre os dois.

O slug é normalizado, validado contra uma lista de palavras reservadas e deve ser único.

### 2. Configuração inicial

No `/painel/`, a profissional configura:

- serviços;
- faixas de horário por dia da semana;
- folgas e bloqueios;
- dados públicos do perfil.

O dashboard mostra uma lista de primeiros passos até que exista pelo menos um
serviço e um horário configurado.

### 3. Consulta da página pública

As páginas públicas seguem o padrão `/{slug}/`. A landing page consulta os serviços
ativos e os dias que possuem horários cadastrados.

Ao escolher serviço e dia, o navegador chama `/horarios/` por HTMX. A operação
`horarios_livres()` gera os horários possíveis considerando:

- duração do serviço;
- intervalo configurado;
- faixa de atendimento;
- antecedência mínima;
- limite de dias futuros;
- agendamentos pendentes ou confirmados;
- bloqueios.

### 4. Criação do agendamento

A página pública envia o formulário para `/agendar/`. Antes de salvar, o servidor:

1. identifica o profissional pelo slug;
2. valida o serviço ativo;
3. valida nome, WhatsApp e consentimento;
4. confirma novamente que o horário está disponível;
5. cria o agendamento em uma transação;
6. define início, fim e estado inicial pendente.

Uma trava pessimista no registro do profissional reduz colisões quando várias
clientes tentam reservar o mesmo horário ao mesmo tempo.

### 5. Resposta no painel

Os pedidos aparecem no painel conforme seu estado. Ao aprovar, recusar ou cancelar,
a aplicação altera o status e redireciona para o WhatsApp com uma mensagem pronta.

Todas as consultas do painel são filtradas pelo profissional autenticado.

## Principais modelos

### `contas.Profissional`

Guarda o usuário associado, nome do negócio, slug público, contato, apresentação,
foto, cor, intervalo dos horários, antecedência e período máximo de agenda.

### `agenda.Servico`

Guarda nome, descrição, foto, preço, duração e situação ativa de cada serviço.

### `agenda.HorarioTrabalho`

Representa uma faixa de atendimento de um dia da semana, por exemplo
segunda-feira das 9:00 às 12:00.

### `agenda.Bloqueio`

Representa um período indisponível, como folga, feriado, almoço ou compromisso
pessoal.

### `agenda.Agendamento`

Relaciona profissional, serviço e cliente. Guarda nome, WhatsApp, início, fim,
estado e data de criação.

## Estrutura do projeto

```text
agendaDelas/
├── agenda/
│   ├── forms.py             # formulário público
│   ├── forms_painel.py      # formulários da área administrativa
│   ├── models.py            # serviços, horários, bloqueios e agendamentos
│   ├── services.py          # cálculo de disponibilidade e criação segura
│   ├── utils.py             # geração de links do WhatsApp
│   ├── views_publico.py     # páginas da cliente
│   └── views_painel.py      # operações da profissional
├── contas/
│   ├── forms.py             # login e cadastro
│   ├── models.py            # perfil Profissional
│   └── views.py             # autenticação
├── config/
│   ├── settings.py          # configuração ativa do Django
│   └── urls.py              # rotas principais
├── templates/               # templates HTML do público e do painel
├── static/
│   ├── css/app.css          # estilos
│   └── js/app.js            # máscara, HTMX, cópia e feedback da interface
├── .github/workflows/       # execução automatizada de checks e testes
├── .env.example             # exemplo de configuração local
└── requirements.txt         # dependências Python
```

## Arquitetura e decisões

O projeto utiliza a arquitetura tradicional do Django, separando responsabilidades
entre modelos, formulários, serviços e views.

- **Models:** representam o domínio e os relacionamentos persistidos.
- **Forms:** concentram validações específicas dos formulários públicos e do painel.
- **Services:** isolam o cálculo de disponibilidade e a criação de agendamentos.
- **Views:** coordenam autenticação, consulta de dados e respostas HTTP.
- **Templates:** renderizam as páginas públicas e o painel no servidor.
- **HTMX:** atualiza o bloco de horários sem introduzir uma aplicação frontend separada.

A entidade `Profissional` funciona como proprietário da maior parte dos recursos.
Serviços, horários, bloqueios e agendamentos possuem a chave dessa entidade. Essa
decisão evita que o painel ou o painel público misture dados entre profissionais.

O cálculo de disponibilidade é executado no backend e não depende apenas da interface.
Além disso, a disponibilidade é recalculada no momento da criação do pedido, evitando
que horários exibidos em um momento anterior sejam aceitos indiscriminadamente.

## Tecnologias

- Python
- Django
- SQLite para desenvolvimento
- HTMX para consulta dinâmica de horários
- JavaScript sem framework
- CSS puro
- Pillow para imagens
- django-ratelimit para limite de requisições
- WhiteNoise para arquivos estáticos em implantação
- Gunicorn para implantação WSGI

## Requisitos

- Python 3.13 (versão usada no CI)
- Pip
- Ambiente virtual recomendado

As dependências principais estão em `requirements.txt`.

## Configuração local

Crie um arquivo `.env` local a partir do exemplo:

```powershell
Copy-Item .env.example .env
```

Gere uma chave secreta e configure o resultado em `DJANGO_SECRET_KEY` no arquivo
`.env`:

```powershell
py -c "import secrets; print(secrets.token_urlsafe(50))"
```

O arquivo `.env` não deve ser enviado ao Git. Para produção, configure também
`DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, os hosts confiáveis para CSRF quando
necessário e as credenciais do PostgreSQL. O Django não inicia em modo de produção
sem a chave secreta, os hosts e os dados obrigatórios do banco.

## Executando localmente no Windows

Antes de iniciar o servidor, faça a [configuração local](#configuração-local).

### 1. Criar e ativar o ambiente virtual

Na raiz do projeto:

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Se a Política de Execução do PowerShell bloquear o comando anterior, use o prompt
de comando:

```bat
.venv\Scripts\activate.bat
```

### 2. Instalar as dependências

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Preparar o banco

```powershell
python manage.py migrate
```

### 4. Criar um administrador opcional

```powershell
python manage.py createsuperuser
```

### 5. Iniciar o servidor

```powershell
python manage.py runserver
```

O endereço padrão é `http://127.0.0.1:8000/`. Ao abrir a raiz, o projeto redireciona
para a tela de cadastro.

## Rotas principais

| Rota | Descrição |
|---|---|
| `/conta/cadastro/` | Cadastro da profissional |
| `/conta/entrar/` | Login |
| `/conta/sair/` | Logout |
| `/painel/` | Dashboard |
| `/painel/agendamentos/` | Gestão dos pedidos |
| `/painel/servicos/` | Serviços |
| `/painel/horarios/` | Horários de atendimento |
| `/painel/bloqueios/` | Folgas e bloqueios |
| `/painel/perfil/` | Dados públicos e preferências |
| `/admin/` | Administração do Django |
| `/{slug}/` | Página pública da profissional |

## Banco de dados e arquivos enviados

O projeto utiliza SQLite por padrão em desenvolvimento; `db.sqlite3` é local e não
deve ser enviado ao Git. A configuração também suporta PostgreSQL por variáveis de
ambiente para ambientes de produção.

As fotos enviadas são armazenadas em `media/fotos/` e `media/servicos/`. Durante o
desenvolvimento, o Django entrega essas URLs automaticamente por meio da configuração
em `config/settings.py`.

## Testes

Execute os testes com:

```powershell
python manage.py test
```

> A suíte cobre cadastro, validação de slug/e-mail e regras centrais de
> disponibilidade, bloqueios e criação de agendamentos. Permissões, interface e
> concorrência em PostgreSQL ainda precisam de cobertura adicional.

O GitHub Actions executa os checks do Django, verifica migrações e roda os testes em
pushes e pull requests.






