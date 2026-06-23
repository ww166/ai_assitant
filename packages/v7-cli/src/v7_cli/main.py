"""v7 CLI 入口(Typer-based)。"""

from __future__ import annotations

import sys
from typing import Optional

import typer

app = typer.Typer(
    name="v7",
    help="v7 Industrial-grade AI Agent System",
    no_args_is_help=True,
)


@app.command()
def run(
    goal: str = typer.Option(..., "--goal", "-g", help="Goal description"),
    model: str = typer.Option("anthropic/claude-sonnet-4-6", "--model", "-m"),
    budget: float = typer.Option(10.0, "--budget", "-b", help="Cost budget USD"),
) -> None:
    """运行一个 Goal。"""
    typer.echo(f"Running goal: {goal}")
    typer.echo(f"Model: {model}")
    typer.echo(f"Budget: ${budget}")
    typer.echo("(stub — implementation pending)")


@app.command()
def chat(
    interactive: bool = typer.Option(True, "--interactive/--no-interactive"),
) -> None:
    """交互式 chat。"""
    typer.echo("v7 Chat (stub)")


@app.command()
def status() -> None:
    """显示 v7 状态。"""
    typer.echo("v7 Status:")
    typer.echo("  Version: 7.0.0")
    typer.echo("  Status: healthy")


@app.command()
def init(
    path: str = typer.Option(".", "--path", "-p"),
) -> None:
    """初始化 v7 工作目录。"""
    typer.echo(f"Initialized v7 in {path}")


@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", "--host"),
    port: int = typer.Option(8080, "--port"),
) -> None:
    """启动 v7 HTTP server。"""
    import uvicorn

    from v7_channels import create_app

    typer.echo(f"Starting v7 server on {host}:{port}")
    app_instance = create_app()
    uvicorn.run(app_instance, host=host, port=port)


@app.command()
def config(
    show: bool = typer.Option(False, "--show"),
) -> None:
    """查看/编辑配置。"""
    typer.echo("Config (stub)")


def main() -> None:
    """CLI 主入口。"""
    app()


if __name__ == "__main__":
    main()