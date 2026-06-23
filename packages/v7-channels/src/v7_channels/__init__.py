"""v7 Channels 包。"""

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
from v7_channels.http_server import create_app
from v7_channels.tui import (
    ChatScreen,
    StatusScreen,
    TasksScreen,
    TUIState,
)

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
    # TUI
    "TUIState",
    "ChatScreen",
    "StatusScreen",
    "TasksScreen",
]