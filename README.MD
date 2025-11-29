## Requisitos

- Python 3.8+
- Dependências Python listadas em `requirements.txt` (instale com pip)

## Instalação

1. Crie um ambiente virtual (recomendado):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Instale dependências:

```bash
pip install -r requirements.txt
```

## Como executar

- Rodar a interface web (Streamlit):

```bash
streamlit run app.py
```

- Executar testes/runner (simples):

```bash
python3 tester.py
```

---

Obs: abaixo há instruções equivalentes para Windows e macOS.

## Instalação (Linux / WSL)

1. Crie e ative um virtualenv:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

2. Instale dependências:

```bash
pip install -r requirements.txt
```

## Instalação (macOS)

1. Se não tiver o Python 3 instalado, instale via Homebrew ou o instalador oficial:

```bash
# com Homebrew
brew install python
```

2. Crie e ative um virtualenv (zsh/bash):

```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Instale dependências:

```bash
pip install -r requirements.txt
```

## Instalação (Windows - cmd / PowerShell)

1. Instale Python 3.8+ pelo instalador do site oficial e marque "Add Python to PATH".

2. Crie o virtualenv:

CMD (Prompt):

```cmd
python -m venv .venv
.\.venv\Scripts\activate
```

PowerShell (padrão):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
# Se a execução de scripts estiver bloqueada, execute (como Administrador ou ajustar escopo):
# Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

3. Instale dependências:

```powershell
pip install -r requirements.txt
```

## Como executar (todos OS)

- Rodar a interface web (Streamlit):

```bash
streamlit run app.py
```

- Executar testes/runner simples:

Linux / macOS:
```bash
python3 tester.py
```

Windows:
```powershell
python tester.py
```

--
