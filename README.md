# VibeFlow

Изолированный Docker-контейнер для AI-разработки с Claude Code CLI. Идея: запускаешь контейнер, открываешь проект через VS Code Dev Containers — и работаешь с агентом внутри изолированной среды, не засоряя хост-машину.

## Что внутри контейнера

- Python 3.11
- Node.js 22 + Claude Code CLI
- Рабочий пользователь `agent` (без root)
- Файловая система read-only — агент может писать только в `/home/agent` (tmpfs) и `/workspace` (твой проект)

## Требования

- [VS Code](https://code.visualstudio.com/) с расширениями:
  - [Dev Containers](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers)
  - [Claude Code](https://marketplace.visualstudio.com/items?itemName=anthropic.claude-code)
- Python 3.9+ на хосте (для `vibeflow.py`)

## Подготовка

Перед первым запуском необходимо создать папку `.devcontainer` и положи туда рабочий git-конфиг:

```bash
mkdir .devcontainer
cp devcontainer.example.json .devcontainer/devcontainer.json
cat > .devcontainer/gitconfig << 'EOF'
[user]
    name = Имя Фамилия
    email = work@example.com
[init]
    defaultBranch = main
EOF
```

## Быстрый старт

```bash
pip install -r requirements.txt
python vibeflow.py create-config-template
# отредактировать config.yaml
python vibeflow.py up
```

После этого в VS Code: **Dev Containers: Reopen in Container**.

Или в терминале:

```bash
docker compose -f .compose.yml exec agent bash
claude  # запустить агента
```

## Конфиг

```yaml
project: ~/projects/my-project       # путь до проекта, монтируется в /workspace

resources:
  memory_gb: 8.0                      # лимит RAM
  cpu_cores: 4                        # лимит CPU
  agent_home_gb: 2.0                  # размер tmpfs для /home/agent (VS Code Server, кеши)

mounts:                               # дополнительные маунты с хоста (опционально)
  - host_path: ~/datasets/librispeech
    container_path: /data/librispeech
    readonly: true                    # по умолчанию true

env:
  ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}   # читается из окружения
```

## Команды

| Команда | Что делает |
|---|---|
| `python vibeflow.py up` | Генерирует `.compose.yml` и поднимает контейнер |
| `python vibeflow.py down` | Останавливает контейнер |
| `python vibeflow.py status` | Показывает статус контейнера |
| `python vibeflow.py create-config-template` | Создаёт шаблон `config.yaml` |

Флаг `--config`/`-c` позволяет использовать произвольный конфиг:

```bash
python vibeflow.py up -c ~/other-project.yaml
```

## Аутентификация Claude Code

API-ключ передавать необязательно. При первом запуске `claude` внутри контейнера VS Code откроет браузер на хосте для входа через claude.ai — после этого в контейнере создаётся одноразовая сессия. Она живёт до остановки контейнера, при следующем запуске нужно залогиниться снова.

Если всё же хочется использовать API-ключ напрямую (например, для автономного запуска без VS Code), раскомментируй секцию `env` в `config.yaml`.

## Безопасность

Контейнер намеренно ограничен: read-only filesystem, сброшены все Linux capabilities, `no-new-privileges`. Агент не может повлиять на хост-машину за пределами примонтированных директорий.

## VS Code Dev Containers

После `python vibeflow.py up` нужно открыть эту папку в VS Code и выбрать **Dev Containers: Reopen in Container**. Расширения (Python, Pylance, Jupyter, Ruff, Claude Code) установятся автоматически. Claude Code запустится в терминале.
