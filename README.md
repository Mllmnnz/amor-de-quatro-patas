# Amor de quatro patas

Sistema desktop para uma ONG de resgate e adoção de animais, desenvolvido em Python com Tkinter e MySQL.

## Introdução

Todo animal merece cuidado, segurança e uma segunda chance. O **Amor de quatro patas** foi pensado para ajudar uma ONG de resgate a divulgar os animais que acolhe e a organizar o processo de adoção de forma simples e transparente.

O sistema conecta três públicos:

- **Visitantes** conhecem os animais resgatados (foto, nome e idade) sem precisar de cadastro.
- **Tutores** em potencial criam uma conta, conhecem a história completa de cada pet (estado de saúde, origem, personalidade) e entram na lista de espera de adoção.
- **Administradores** da ONG gerenciam os pets, acompanham os tutores cadastrados, organizam a fila de interessados por animal e consultam gráficos para entender a demanda.

O projeto foi desenvolvido como trabalho da disciplina de programação (Trabalho T2: Aplicação Tkinter com Banco de Dados MySQL) e segue o paradigma de Programação Orientada a Objetos.

## Funcionalidades

**Tela inicial (sem login)**
- Vitrine com os pets disponíveis para adoção.
- Botão de entrada para login e cadastro.

**Área do tutor**
- Cadastro e login com senha protegida por hash.
- Cards dos pets com foto, nome e idade.
- Detalhes completos: estado de saúde, origem, personalidade e história.
- Entrada e saída da lista de espera de adoção.
- Acompanhamento dos próprios interesses e da situação de cada um.

**Painel administrativo**
- Resumo com pets disponíveis, pets adotados, tutores cadastrados e pessoas aguardando adoção.
- CRUD completo de pets, com envio de foto.
- Gerenciamento de tutores (listar, ver interesses, alternar admin/tutor, excluir).
- Lista de espera por pet: aprovar (concluir adoção), recusar ou remover.
- Gráficos com matplotlib: pets por espécie, interessados por pet e pets por status.

**Geral**
- Registro de falhas no arquivo `error.log`.
- Banco, tabelas e dados de exemplo criados automaticamente na primeira execução.

## Tecnologias

| Tecnologia | Uso |
|---|---|
| Python 3.9+ | Linguagem principal |
| Tkinter / ttk | Interface gráfica |
| MySQL | Armazenamento dos dados |
| mysql-connector-python | Conexão com o MySQL |
| matplotlib | Gráficos do painel administrativo |
| Pillow | Carregamento e tratamento das fotos |

## Estrutura do projeto

```
amor_de_quatro_patas/
├── main.py            # Inicia a aplicação
├── config.py          # Configurações (banco, caminhos, admin padrão)
├── database.py        # Classe DatabaseManager: conexão e CRUD
├── gui.py             # Telas: TelaInicial, TelaLogin, TelaTutor, TelaAdmin, PetForm
├── logger.py          # Classe Logger: grava erros em error.log
├── schema.sql         # Criação das tabelas
├── seed.sql           # Pets de exemplo
├── requirements.txt   # Dependências
└── images/            # Fotos dos pets
```

## Como executar

### Pré-requisitos
- Python 3.9 ou superior, com Tkinter (já incluído no instalador do Windows; no Linux: `sudo apt install python3-tk`).
- MySQL Server instalado e em execução.

### Instalação
1. Clone o repositório e entre na pasta do projeto:
   ```
   git clone https://github.com/SEU_USUARIO/amor-de-quatro-patas.git
   cd amor-de-quatro-patas
   ```
2. Instale as dependências:
   ```
   pip install -r requirements.txt
   ```
   No Windows, se o comando `python` não for reconhecido, use `py -m pip install -r requirements.txt`.
3. Coloque as fotos dos pets na pasta `images/` (`spike.jpg`, `julieta.jpg`, `oswaldo.jpg`, `megie.jpg` e `gilbert.jpg`). Se alguma faltar, o sistema mostra uma imagem provisória com a inicial do nome.
4. Execute:
   ```
   python main.py
   ```
   (ou `py main.py` no Windows)

### Configuração do MySQL

Por padrão, o sistema tenta conectar em `localhost:3306` com o usuário `root`. Se o MySQL recusar a conexão, o programa abre uma janela com o erro e pede a senha para tentar novamente.

Para deixar a configuração fixa, edite `config.py` ou defina as variáveis de ambiente `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` e `DB_NAME`.

Na primeira execução, o banco `amor_de_quatro_patas` é criado automaticamente, junto com as tabelas e os cinco pets de exemplo.

### Primeiro acesso

Um administrador é criado automaticamente:

| E-mail | Senha |
|---|---|
| admin@ong.com | admin123 |

Tutores novos criam a própria conta na aba **Criar conta** da tela de login.

## Banco de dados

| Tabela | Descrição |
|---|---|
| `usuarios` | Tutores e administradores (senha armazenada com hash PBKDF2 e salt) |
| `pets` | Animais, com dados de saúde, origem, personalidade, história e status (`disponivel` ou `adotado`) |
| `lista_espera` | Interesse de um usuário em um pet, com situação (`aguardando`, `aprovado` ou `recusado`) |

## Organização do código (POO)

- `DatabaseManager`: concentra a conexão com o MySQL e todas as operações de leitura, criação, atualização e exclusão.
- `Logger`: registra as falhas no `error.log`.
- `TelaInicial`, `TelaLogin`, `TelaTutor`, `TelaAdmin` e `PetForm`: uma classe para cada janela.
- `JanelaLogada`: classe base das janelas após o login, com o visual compartilhado.

## Licença e uso

Projeto acadêmico, sem fins comerciais.

Alunas:
-Alana de Oliveira Mallmann
-Amanda Chiomentto