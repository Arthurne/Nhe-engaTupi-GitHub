"""Prepara o ambiente e executa o Nhe’engaTupi (somente Python).

Uso, dentro da pasta src:
    python executar.py            # instala as dependências (1ª vez) e abre a aplicação
    python executar.py testes     # instala as dependências (1ª vez) e roda os testes
"""
import subprocess
import sys
import venv
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
VENV = RAIZ / ".venv"
REQUISITOS = RAIZ / "requirements.txt"
MARCADOR = VENV / ".dependencias_instaladas"


def python_do_venv() -> Path:
    return VENV / ("Scripts/python.exe" if sys.platform.startswith("win") else "bin/python")


def preparar_ambiente() -> Path:
    python = python_do_venv()
    if not python.exists():
        print("Criando ambiente virtual (.venv)...")
        venv.create(VENV, with_pip=True)
    if not MARCADOR.exists() or MARCADOR.stat().st_mtime < REQUISITOS.stat().st_mtime:
        print("Instalando dependências (só na primeira vez)...")
        subprocess.check_call([str(python), "-m", "pip", "install", "-q", "-r", str(REQUISITOS)])
        MARCADOR.touch()
    return python


def main(argumentos: list[str]) -> int:
    if sys.version_info < (3, 10):
        print("É necessário Python 3.10 ou superior.")
        return 1
    modo = argumentos[0] if argumentos else "app"
    if modo not in ("app", "testes"):
        print(__doc__)
        return 1

    python = preparar_ambiente()
    if modo == "testes":
        comando = [str(python), "-m", "pytest", "-q"]
    else:
        print("Abrindo a aplicação em http://localhost:8501 (Ctrl+C para encerrar)")
        comando = [str(python), "-m", "streamlit", "run", "app.py"]
    try:
        # stdin desligado evita a pergunta de e-mail do Streamlit na primeira execução.
        return subprocess.run(comando, cwd=RAIZ, stdin=subprocess.DEVNULL).returncode
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
