#!/usr/bin/env python3
"""VibeFlow — agent container manager."""

import os
import re
import subprocess
from pathlib import Path

import typer
import yaml

app = typer.Typer(help="Manage the AI agent dev container.", add_completion=False)

ROOT = Path(__file__).parent
CONFIG_FILE = ROOT / "config.yaml"
COMPOSE_OUT = ROOT / ".compose.yml"

CONFIG_TEMPLATE = """\
project: ~/projects/my-project

resources:
  memory_gb: 8.0
  cpu_cores: 4
  agent_home_gb: 2.0  # tmpfs size for the agent's home directory

# ports:
#   - 8888  # binds to 127.0.0.1:<port>:<port>

mounts:
  - host_path: ~/datasets/my-dataset
    container_path: /data/my-dataset
    # readonly: true  # optional, defaults to true

env:
  ANTHROPIC_API_KEY: ${ANTHROPIC_API_KEY}
"""


def load_config(path: Path) -> dict:
    if not path.exists():
        typer.echo(f"Config not found: {path}", err=True)
        typer.echo("Run 'python ctl.py create-config-template' to generate one.", err=True)
        raise typer.Exit(1)
    with open(path) as f:
        return yaml.safe_load(f)


def expand_env(value: str) -> str:
    return re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), ""), str(value))


def build_compose(cfg: dict) -> dict:
    project_path = Path(cfg["project"]).expanduser().resolve()
    if not project_path.exists():
        typer.echo(f"Project path does not exist: {project_path}", err=True)
        raise typer.Exit(1)

    res = cfg.get("resources", {})
    memory_gb = float(res.get("memory_gb", 8.0))
    cpu_cores = res.get("cpu_cores", 4)
    home_gb = float(res.get("agent_home_gb", 2.0))

    git_cfg = (ROOT / ".devcontainer" / "gitconfig").resolve()
    if not git_cfg.exists():
        typer.echo(f"Git config not found: {git_cfg}", err=True)
        raise typer.Exit(1)

    env = {
        k: expand_env(str(v))
        for k, v in cfg.get("env", {}).items()
        if expand_env(str(v))
    }

    extra_mounts = []
    for m in cfg.get("mounts") or []:
        src = Path(m["host_path"]).expanduser().resolve()
        if not src.exists():
            typer.echo(f"Mount source does not exist: {src}", err=True)
            raise typer.Exit(1)
        mode = "ro" if m.get("readonly", True) else "rw"
        extra_mounts.append(f"{src}:{m['container_path']}:{mode}")

    ports = [f"127.0.0.1:{p}:{p}" for p in cfg.get("ports") or []]

    service: dict = {
        "build": str(ROOT),
        "volumes": [
            f"{project_path}:/workspace:rw",
            f"{git_cfg}:/home/agent/.gitconfig:ro",
            *extra_mounts,
        ],
        "read_only": True,
        "tmpfs": [
            "/tmp:size=512m,mode=1777",
            "/run:size=10m",
            f"/home/agent:size={int(home_gb * 1024)}m,mode=0700,uid=999,gid=999,exec",
        ],
        "mem_limit": f"{memory_gb}g",
        "cpus": str(cpu_cores),
        "security_opt": ["no-new-privileges:true"],
        "cap_drop": ["ALL"],
    }

    if ports:
        service["ports"] = ports
    if env:
        service["environment"] = env

    return {"services": {"agent": service}}


def write_compose(compose: dict) -> None:
    with open(COMPOSE_OUT, "w") as f:
        yaml.dump(compose, f, default_flow_style=False, allow_unicode=True, sort_keys=False)


def compose_cmd(*args: str) -> None:
    result = subprocess.run(["docker", "compose", "-f", str(COMPOSE_OUT), *args])
    if result.returncode != 0:
        raise typer.Exit(result.returncode)


@app.command()
def up(
    config: Path = typer.Option(CONFIG_FILE, "--config", "-c", help="Path to config.yaml"),
):
    """Build compose file and start the container."""
    cfg = load_config(config)
    compose = build_compose(cfg)
    write_compose(compose)

    res = cfg.get("resources", {})
    typer.echo(f"Project : {cfg['project']}")
    typer.echo(f"CPU     : {res.get('cpu_cores', 4)}  |  RAM: {res.get('memory_gb', 8.0)} GB")
    typer.echo("Starting container...")
    compose_cmd("up", "-d", "--build")
    typer.echo("\nContainer is up.")
    typer.echo("  VS Code  : Dev Containers → Reopen in Container")
    typer.echo(f"  Terminal : docker compose -f {COMPOSE_OUT.name} exec agent bash")


@app.command()
def down():
    """Stop and remove the container."""
    if not COMPOSE_OUT.exists():
        typer.echo("No active compose file found. Run 'up' first.", err=True)
        raise typer.Exit(1)
    compose_cmd("down")


@app.command()
def status():
    """Show container status."""
    if not COMPOSE_OUT.exists():
        typer.echo("No active compose file found. Run 'up' first.", err=True)
        raise typer.Exit(1)
    compose_cmd("ps", "-a")


@app.command()
def create_config_template(
    output: Path = typer.Option(CONFIG_FILE, "--output", "-o", help="Where to write the config"),
    force: bool = typer.Option(False, "--force", "-f", help="Overwrite if exists"),
):
    """Generate a config.yaml template."""
    if output.exists() and not force:
        typer.echo(f"{output} already exists. Use --force to overwrite.", err=True)
        raise typer.Exit(1)
    output.write_text(CONFIG_TEMPLATE)
    typer.echo(f"Template written to {output}")
    typer.echo("Edit it, then run: python ctl.py up")


if __name__ == "__main__":
    app()
