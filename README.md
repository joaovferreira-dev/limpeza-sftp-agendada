# Limpeza Agendada de SFTP

Automação em Python que limpa, de forma agendada, os arquivos antigos de
uma pasta em um servidor SFTP. No meu uso, ela roda à meia-noite, depois
que outro robô já copiou os arquivos importantes para um local seguro.

> Versão demonstrativa para portfólio: dados de acesso são exemplos
> genéricos e nenhum dado real acompanha este repositório.

## Proteções

Excluir arquivo é irreversível, então o robô tem travas:

- **Modo simulação (`DRY_RUN`)**: lista no log o que seria excluído, sem
  apagar nada. É o padrão: comece por ele e confira o log antes de ligar
  a exclusão real.
- **Idade mínima configurável**: só exclui arquivos com pelo menos X dias,
  para nunca apagar algo que acabou de chegar.
- **Subpastas são ignoradas**: só arquivos da pasta configurada são
  tratados.
- **Log diário**: cada execução registra o que foi excluído, ignorado e
  os erros, com resumo no final.

## Tecnologias

- Python 3
- Paramiko (conexão SFTP)
- python-dotenv (configuração por variáveis de ambiente)

## Como rodar

1. Instale as dependências:

   ```bash
   pip install -r requirements.txt
   ```

2. Copie o arquivo de exemplo e preencha com seus dados:

   ```bash
   cp .env.example .env
   ```

3. Rode primeiro em modo simulação e confira o log em `logs/`:

   ```bash
   python main.py
   ```

4. Estando tudo certo, mude `DRY_RUN=false` no `.env` e agende a
   execução diária no Agendador de Tarefas do Windows ou no cron do
   Linux.

## Segurança

- Credenciais ficam só no arquivo `.env`, nunca no código
- O `.gitignore` bloqueia `.env` e logs
