"""
Limpeza agendada de SFTP (versão demonstrativa).

Remove os arquivos antigos de uma pasta em um servidor SFTP. Foi pensado
para rodar de forma agendada (por exemplo, à meia-noite pelo Agendador de
Tarefas do Windows ou pelo cron no Linux), depois que outro processo já
copiou os arquivos importantes para um local seguro.

Proteções:
- DRY_RUN=true apenas lista o que seria excluído, sem apagar nada.
- IDADE_MINIMA_DIAS evita excluir arquivos recentes.
- Subpastas nunca são removidas.
- Cada execução gera um log diário com o resumo.

Todas as configurações sensíveis ficam em variáveis de ambiente.
Veja o arquivo .env.example.
"""

import logging
import os
import stat
import time
from datetime import datetime

import paramiko
from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------

load_dotenv()

SFTP_HOST = os.getenv("SFTP_HOST")
SFTP_PORT = int(os.getenv("SFTP_PORT", "22"))
SFTP_USER = os.getenv("SFTP_USER")
SFTP_PASSWORD = os.getenv("SFTP_PASSWORD")
SFTP_PATH = os.getenv("SFTP_PATH", "/")

# true = só simula e registra no log, sem excluir nenhum arquivo
DRY_RUN = os.getenv("DRY_RUN", "true").lower() in ("1", "true", "sim")

# Só exclui arquivos com pelo menos esta idade (em dias)
IDADE_MINIMA_DIAS = float(os.getenv("IDADE_MINIMA_DIAS", "1"))

# ---------------------------------------------------------------------------
# Log diário
# ---------------------------------------------------------------------------

os.makedirs("logs", exist_ok=True)
arquivo_log = os.path.join(
    "logs", f"limpeza_sftp_{datetime.now().strftime('%Y-%m-%d')}.log"
)
logging.basicConfig(
    filename=arquivo_log,
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    encoding="utf-8",
)
logger = logging.getLogger(__name__)


def validar_configuracao() -> None:
    obrigatorias = {
        "SFTP_HOST": SFTP_HOST,
        "SFTP_USER": SFTP_USER,
        "SFTP_PASSWORD": SFTP_PASSWORD,
    }
    faltando = [nome for nome, valor in obrigatorias.items() if not valor]
    if faltando:
        raise ValueError(
            "Variáveis de ambiente faltando: " + ", ".join(faltando)
        )


# ---------------------------------------------------------------------------
# Limpeza
# ---------------------------------------------------------------------------

def limpar_sftp() -> bool:
    validar_configuracao()

    modo = "SIMULAÇÃO (nada será excluído)" if DRY_RUN else "EXCLUSÃO REAL"
    logger.info("=" * 60)
    logger.info("INICIANDO LIMPEZA DO SFTP | modo: %s | idade mínima: %s dia(s)",
                modo, IDADE_MINIMA_DIAS)
    print(f"\nLimpeza do SFTP | modo: {modo}")

    ssh = None
    sftp = None
    excluidos = 0
    ignorados = 0
    erros = 0

    try:
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        ssh.connect(
            hostname=SFTP_HOST,
            port=SFTP_PORT,
            username=SFTP_USER,
            password=SFTP_PASSWORD,
            timeout=30,
        )
        sftp = ssh.open_sftp()
        sftp.chdir(SFTP_PATH)
        logger.info("Conectado. Pasta acessada: %s", SFTP_PATH)

        itens = sftp.listdir_attr()
        logger.info("Itens encontrados: %d", len(itens))
        agora = time.time()
        idade_minima_segundos = IDADE_MINIMA_DIAS * 24 * 60 * 60

        for item in itens:
            nome = item.filename

            if stat.S_ISDIR(item.st_mode):
                logger.info("Ignorado (pasta): %s", nome)
                ignorados += 1
                continue

            idade = agora - item.st_mtime
            if idade < idade_minima_segundos:
                logger.info(
                    "Ignorado (recente, %.1f dia(s)): %s",
                    idade / 86400, nome,
                )
                ignorados += 1
                continue

            try:
                if DRY_RUN:
                    logger.info("[SIMULAÇÃO] Excluiria: %s", nome)
                    print(f"[SIMULAÇÃO] Excluiria: {nome}")
                else:
                    sftp.remove(nome)
                    logger.info("Excluído: %s", nome)
                    print(f"Excluído: {nome}")
                excluidos += 1
            except Exception as erro:
                erros += 1
                logger.error("Erro ao excluir %s: %s", nome, erro)
                print(f"ERRO ao excluir {nome}: {erro}")

        logger.info(
            "Resumo: %d excluído(s), %d ignorado(s), %d erro(s).",
            excluidos, ignorados, erros,
        )
        print(
            f"\nResumo: {excluidos} excluído(s), "
            f"{ignorados} ignorado(s), {erros} erro(s)."
        )
        return erros == 0

    except Exception as erro:
        logger.exception("Erro geral durante a limpeza: %s", erro)
        print(f"\nERRO GERAL: {erro}")
        return False

    finally:
        if sftp:
            sftp.close()
        if ssh:
            ssh.close()
        logger.info("=" * 60)


if __name__ == "__main__":
    sucesso = limpar_sftp()
    raise SystemExit(0 if sucesso else 1)
