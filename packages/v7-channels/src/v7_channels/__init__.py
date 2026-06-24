"""v7 Channels 包。

包含:
- Channel adapter 协议 + Gateway
- 外部 channel(Slack / Discord / Telegram / WebSocket / SSE)
- HTTP server(完整 v7 API,~60 端点)
- TUI 终端控制台(需要装 ``v7-channels[tui]`` extra,导入方式见下)

TUI 不是 package-level import(避免 textual 依赖传到所有 caller),用时:
    from v7_channels.tui import V7TUI
"""

from v7_channels.adapter import (
    ChannelAdapter,
    ChannelMessage,
    CLIChannel,
    Gateway,
    HTTPChannel,
)
from v7_channels.external import (
    DiscordChannel,
    SSEChannel,
    SlackChannel,
    TelegramChannel,
    WebSocketChannel,
)
from v7_channels.http_server import create_app, create_legacy_app

__all__ = [
    # Base
    "ChannelMessage",
    "ChannelAdapter",
    "Gateway",
    "CLIChannel",
    "HTTPChannel",
    # External channels
    "SlackChannel",
    "DiscordChannel",
    "TelegramChannel",
    "WebSocketChannel",
    "SSEChannel",
    # HTTP server
    "create_app",
    "create_legacy_app",
    # TUI is lazy-imported; see v7_channels.tui.V7TUI
]
