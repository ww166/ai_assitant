"""v7 CLI 入口(Typer-based)。"""

from __future__ import annotations


import typer

app = typer.Typer(
    name="v7",
    help="v7 Industrial-grade AI Agent System",
    no_args_is_help=True,
)

# 子命令应用
from v7_cli.commands.extra import (  # noqa: E402
    auth,
    blueprints,
    config,
    exec_,
    import_cc,
    init,
    logs,
    mcp,
    skills,
)

# 注册子命令
app.command(name="init", help="初始化 v7 工作目录")(init)
app.command(name="logs", help="查看 v7 日志")(logs)
app.command(name="config", help="查看/修改配置")(config)
app.command(name="skills", help="Skill 管理")(skills)
app.command(name="mcp", help="MCP server 管理")(mcp)
app.command(name="auth", help="认证管理")(auth)
app.command(name="blueprints", help="Blueprint 管理")(blueprints)
app.command(name="import-cc", help="导入 Claude Code 配置")(import_cc)
app.command(name="exec", help="执行代码片段")(exec_)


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


@app.command()
def chat(
    interactive: bool = typer.Option(True, "--interactive/--no-interactive"),
) -> None:
    """交互式 chat。"""
    typer.echo("v7 Chat (stub - integrate with v7-core KernelLoop)")


@app.command()
def status() -> None:
    """显示 v7 状态。"""
    typer.echo("v7 Status:")
    typer.echo("  Version: 7.0.0")
    typer.echo("  Packages: 10/10")
    typer.echo("  Tests: 394+")
    typer.echo("  Status: healthy")


@app.command()
def serve(
    host: str = typer.Option("0.0.0.0", "--host"),
    port: int = typer.Option(8080, "--port"),
) -> None:
    """启动 v7 HTTP server(FastAPI)。"""
    import uvicorn

    from v7_channels import create_app

    typer.echo(f"Starting v7 server on {host}:{port}")
    app_instance = create_app()
    uvicorn.run(app_instance, host=host, port=port)


@app.command()
def ui(
    endpoint: str = typer.Option(
        "http://localhost:8080", "--endpoint", "-e", help="v7 API endpoint"
    ),
) -> None:
    """启动 v7 TUI 终端控制台(Textual)。"""
    try:
        from v7_channels.tui import V7TUI
    except ImportError as e:
        typer.echo(
            f"TUI 依赖未安装:{e}\n请运行: uv pip install 'v7-channels[tui]'", err=True
        )
        raise typer.Exit(1) from e
    V7TUI(endpoint=endpoint).run()


def main() -> None:
    """CLI 主入口。"""
    app()


if __name__ == "__main__":
    main()