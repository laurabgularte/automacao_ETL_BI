# Automação ETL: API para PostgreSQL (Power BI)

> ⚠️ **Projeto de exemplo:** feito para demonstrar um pipeline ETL, sem uso em produção. A configuração sugerida usa a [JSONPlaceholder](https://jsonplaceholder.typicode.com), uma API pública com dados fictícios.

Este repositório contém um script em Python estruturado para automatizar o fluxo de **ETL (Extração, Transformação e Carga)**. O objetivo é buscar dados atualizados de uma API, realizar o tratamento e a limpeza utilizando a biblioteca `pandas`, e persistir os dados consolidados em um banco de dados **PostgreSQL**, servindo de fonte otimizada para relatórios do **Power BI**.

---

## 🛠️ Tecnologias Utilizadas

- **Python 3.11**
- **Pandas** (Manipulação e tratamento de dados)
- **Requests** (Requisições HTTP para a API)
- **SQLAlchemy & Psycopg2** (Conexão e carga no PostgreSQL)

---

## ⚙️ Pré-requisitos e Instalação

1. Clone este repositório:

   ```bash
   git clone https://github.com/laurabgularte/automacao_ETL_BI.git
   cd automacao_ETL_BI
   ```

2. Instale as dependências necessárias executando:
   ```bash
   pip install -r requirements.txt
   ```

---

## 🚀 Como Configurar e Executar

1. Copie `.env.example` para `.env`.
2. Preencha no `.env` as credenciais do PostgreSQL. A URL da API de exemplo já vem pronta, e o `API_TOKEN` pode ter qualquer texto, pois essa API não o utiliza.
3. O `.env` está no `.gitignore`: nunca o envie para o GitHub.
4. Execute o script via terminal:
   ```bash
   python etl.py
   ```

---

## 📊 Integração com o Power BI

1. Abra o **Power BI Desktop**.
2. Clique em **Obter Dados** e selecione o conector **Banco de Dados PostgreSQL**.
3. Insira as credenciais do seu banco.
4. Selecione a tabela gerada pelo script (`tb_dados_api`). A coluna `data_atualizacao` é gravada com fuso horário (gerada em UTC); confira o horário exibido no relatório.

O script agenda apenas a carga no banco. No modo Importação, configure também a atualização do relatório no Power BI.

---

## ⏰ Agendamento (Automação)

Para manter o seu relatório sempre atualizado, você pode configurar este script para rodar de forma autônoma:

- No **Windows**: Utilize o _Agendador de Tarefas_.
- No **Linux/macOS**: Configure uma rotina no _Crontab_.

No agendamento, use o caminho completo do Python e do script, e defina a pasta do projeto como pasta inicial. O script termina com código `1` em caso de falha.

```bash
# crontab: todo dia às 6h
0 6 * * * cd /caminho/automacao_ETL_BI && /caminho/python etl.py >> etl.log 2>&1
```

---

## ⚠️ Comportamento da carga

- Cada execução substitui o conteúdo da tabela em uma única transação.
- Se a API não retornar registros, a tabela anterior é preservada e o script termina com erro.
- Se a API passar a enviar colunas novas ou tipos diferentes, ajuste a tabela (ou apague-a para ser recriada).
