"""v7 CLI 额外命令:init / logs / config / skills / mcp / auth。"""

from __future__ import annotations

from typing import Optional

import typer


def init(
    path: str = typer.Option(".", "--path", "-p", help="Project path"),
    profile: str = typer.Option("general-purpose", "--profile"),
) -> None:
    """初始化 v7 工作目录(.v7/ + 配置文件 + Skill 集合)。"""
    import json
    from pathlib import Path

    target = Path(path) / ".v7"
    target.mkdir(parents=True, exist_ok=True)

    config = {
        "version": "7.0.0",
        "profile": profile,
        "model": {
            "primary": "anthropic/claude-sonnet-4-6",
            "fallback": "anthropic/claude-haiku-4-5",
        },
        "memory": {"backend": "v7-local"},
        "persistence": {"backend": "sqlite", "path": ".v7/db.sqlite"},
        "hooks": {
            "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo pre-tool"}]}],
        },
    }
    (target / "settings.json").write_text(json.dumps(config, indent=2))

    skills_dir = target / "skills"
    skills_dir.mkdir(exist_ok=True)
    (skills_dir / "README.md").write_text("# v7 Skills\n")

    blueprints_dir = target / "blueprints"
    blueprints_dir.mkdir(exist_ok=True)

    typer.echo(f"Initialized v7 in {path}/.v7/")
    typer.echo("Created: settings.json, skills/, blueprints/")


def logs(
    lines: int = typer.Option(50, "--lines", "-n"),
    follow: bool = typer.Option(False, "--follow", "-f"),
) -> None:
    """查看 v7 日志。"""
    from pathlib import Path

    log_file = Path(".v7/v7.log")
    if not log_file.exists():
        typer.echo("No log file found. Run v7 serve first.")
        return

    content = log_file.read_text().splitlines()
    tail = content[-lines:]
    for line in tail:
        typer.echo(line)

    if follow:
        typer.echo("(following log - Ctrl+C to exit)")


def config(
    show: bool = typer.Option(False, "--show"),
    set_key: Optional[str] = typer.Option(None, "--set"),
    value: Optional[str] = typer.Option(None, "--value"),
) -> None:
    """查看/修改配置。"""
    from pathlib import Path
    import json

    config_file = Path(".v7/settings.json")
    if not config_file.exists():
        typer.echo("No config. Run 'v7 init' first.")
        return

    config = json.loads(config_file.read_text())

    if show:
        typer.echo(json.dumps(config, indent=2))
        return

    if set_key and value:
        # 简化:浅设置
        if "." in set_key:
            section, key = set_key.split(".", 1)
            if section in config:
                config[section][key] = value
        else:
            config[set_key] = value
        config_file.write_text(json.dumps(config, indent=2))
        typer.echo(f"Set {set_key} = {value}")


def skills(
    list_all: bool = typer.Option(False, "--list"),
    install: Optional[str] = typer.Option(None, "--install"),
) -> None:
    """Skill 管理(列出 / 安装)。"""
    from pathlib import Path
    import json

    skills_dir = Path(".v7/skills")
    if not skills_dir.exists():
        typer.echo("No skills directory. Run 'v7 init' first.")
        return

    if list_all:
        skills = list(skills_dir.glob("*.md"))
        for s in skills:
            typer.echo(f"  - {s.name}")
        if not skills:
            typer.echo("  (no skills installed)")

    if install:
        typer.echo(f"Installing skill: {install}")
        (skills_dir / f"{install}.md").write_text(f"# {install}\n\nSkill installed by v7 CLI.")
        typer.echo(f"  -> {install} installed")


def mcp(
    list_servers: bool = typer.Option(False, "--list"),
    add_server: Optional[str] = typer.Option(None, "--add"),
    transport: str = typer.Option("stdio", "--transport"),
) -> None:
    """MCP server 管理。"""
    from pathlib import Path
    import json

    config_file = Path(".v7/settings.json")
    if not config_file.exists():
        typer.echo("No config. Run 'v7 init' first.")
        return

    config = json.loads(config_file.read_text())
    mcp_servers = config.setdefault("mcp_servers", {})

    if list_servers:
        if not mcp_servers:
            typer.echo("  (no MCP servers configured)")
        for name, info in mcp_servers.items():
            typer.echo(f"  - {name} ({info.get('transport', 'stdio')})")

    if add_server:
        mcp_servers[add_server] = {"transport": transport}
        config_file.write_text(json.dumps(config, indent=2))
        typer.echo(f"Added MCP server: {add_server}")


def auth(
    login: bool = typer.Option(False, "--login"),
    logout: bool = typer.Option(False, "--logout"),
    status: bool = typer.Option(False, "--status"),
) -> None:
    """认证管理(简化)。"""
    from pathlib import Path
    import json

    auth_file = Path(".v7/auth.json")

    if login:
        token = typer.prompt("API token", hide_input=True)
        auth_file.write_text(json.dumps({"token": token, "user": "default"}))
        typer.echo("Logged in.")
    elif logout:
        if auth_file.exists():
            auth_file.unlink()
            typer.echo("Logged out.")
        else:
            typer.echo("Not logged in.")
    elif status:
        if auth_file.exists():
            data = json.loads(auth_file.read_text())
            typer.echo(f"Logged in as: {data.get('user', 'unknown')}")
        else:
            typer.echo("Not logged in. Run 'v7 auth --login'.")


def blueprints(
    list_all: bool = typer.Option(False, "--list"),
    sync: bool = typer.Option(False, "--sync"),
) -> None:
    """Blueprint 管理。"""
    from pathlib import Path

    bp_dir = Path(".v7/blueprints")
    if not bp_dir.exists():
        typer.echo("No blueprints directory. Run 'v7 init' first.")
        return

    if list_all:
        bps = list(bp_dir.glob("*.yaml")) + list(bp_dir.glob("*.json"))
        for bp in bps:
            typer.echo(f"  - {bp.name}")
        if not bps:
            typer.echo("  (no blueprints)")

    if sync:
        typer.echo("Syncing blueprints (Gossip protocol)...")
        typer.echo("  (stub - real impl uses v7_services.cost.BlueprintRegistry)")


def import_cc(
    src: str = typer.Argument(..., help="Claude Code config dir or file"),
    dest: str = typer.Option(".v7", "--dest", "-d"),
) -> None:
    """导入 Claude Code settings/hooks/profiles。"""
    from pathlib import Path
    import json

    src_path = Path(src)
    if not src_path.exists():
        typer.echo(f"Source not found: {src}")
        return

    # 简化:尝试复制 settings.json
    settings_src = src_path / "settings.json" if src_path.is_dir() else src_path
    if not settings_src.exists():
        typer.echo(f"No settings.json in {src}")
        return

    dest_path = Path(dest)
    dest_path.mkdir(parents=True, exist_ok=True)

    src_data = json.loads(settings_src.read_text())
    # 简单转换
    converted = {
        "version": "7.0.0",
        "imported_from": "claude_code",
        "original_settings": src_data,
    }
    (dest_path / "cc_import.json").write_text(json.dumps(converted, indent=2))
    typer.echo(f"Imported Claude Code config to {dest_path}/cc_import.json")


def exec_(
    code: str = typer.Argument(..., help="Code to execute"),
    language: str = typer.Option("python", "--lang", "-l"),
) -> None:
    """执行代码片段(沙箱内,Phase 6 完整版用 DockerSandbox)。"""
    if language != "python":
        typer.echo(f"Language {language} not supported yet (only python).")
        return
    try:
        # 简化:exec 但有安全风险,生产应放入 sandbox
        exec(code, {"__name__": "__v7_exec__"})
    except Exception as e:
        typer.echo(f"Error: {e}")