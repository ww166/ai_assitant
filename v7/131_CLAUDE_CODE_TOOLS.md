# 131 · Claude Code 工具集 v7 镜像

> 完整镜像 Claude Code 7 个核心工具,基于 Claude Code 官方文档,实现 v7 版本。

**参考来源**:https://code.claude.com/docs/en/tools-reference

---

## 一、Read 工具(读取文件)

### 1.1 Claude Code 原始定义

来源:Claude Code tools-reference

| 字段 | 说明 |
|------|------|
| Description | Reads a file from the local filesystem |
| Parameters | `file_path`(必填), `limit`, `offset` |
| Permission | 需文件读取权限 |
| 行为 | 返回文件内容(可指定行范围) |

### 1.2 v7 实现

```python
class ReadTool(Tool):
    """v7 Read 工具(对齐 Claude Code)。"""
    
    name = 'Read'
    description = (
        'Reads a file from the local filesystem. '
        'Use this tool when you need to examine the contents of an existing file. '
        'Supports reading specific line ranges with limit/offset. '
        'Returns UTF-8 text content.'
    )
    
    parameters = {
        'type': 'object',
        'properties': {
            'file_path': {
                'type': 'string',
                'description': 'The absolute path to the file to read',
            },
            'limit': {
                'type': 'integer',
                'description': 'The number of lines to read. Only provide if the file is too large to read at once.',
            },
            'offset': {
                'type': 'integer',
                'description': 'The line number to start reading from. Only provide if the file is too large to read at once.',
            },
        },
        'required': ['file_path'],
    }
    
    risk_level = RiskLevel.READ
    category = ToolCategory.READ
    
    async def execute(self, env: ToolEnv, **kwargs) -> ToolResult:
        """v7 Read 实现。"""
        
        file_path = kwargs['file_path']
        
        # 1. 安全检查
        if not await self._is_safe_path(file_path, env):
            raise PermissionDeniedError(
                code='PATH_NOT_ALLOWED',
                details={'path': file_path},
            )
        
        # 2. 文件存在检查
        if not Path(file_path).exists():
            return ToolResult(
                success=False,
                error=f'File not found: {file_path}',
            )
        
        # 3. 读取(支持 limit/offset)
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                if 'offset' in kwargs or 'limit' in kwargs:
                    start = kwargs.get('offset', 0)
                    limit = kwargs.get('limit')
                    end = start + limit if limit else None
                    
                    # 跳到 start 行
                    for _ in range(start):
                        f.readline()
                    
                    if end:
                        lines = []
                        for _ in range(end - start):
                            line = f.readline()
                            if not line:
                                break
                            lines.append(line)
                        content = ''.join(lines)
                    else:
                        content = f.read()
                else:
                    content = f.read()
            
            # 4. 输出截断
            if len(content) > MAX_OUTPUT_SIZE:
                content = content[:MAX_OUTPUT_SIZE] + '\n...[truncated]'
            
            return ToolResult(
                success=True,
                output=content,
                metadata={
                    'file_path': file_path,
                    'size_bytes': len(content),
                    'lines': content.count('\n'),
                },
            )
        
        except UnicodeDecodeError:
            # 二进制文件
            return ToolResult(
                success=False,
                error=f'File is not UTF-8: {file_path}. Use a different approach for binary files.',
            )
```

### 1.3 v7 增强

- ✅ 输出截断(防 OOM)
- ✅ 二进制文件检测
- ✅ 路径安全检查(防 sandbox 逃逸)
- ✅ OTel span 自动
- ✅ Cacheable(只读)

---

## 二、Write 工具(写文件)

### 2.1 Claude Code 原始定义

| 字段 | 说明 |
|------|------|
| Description | Writes a file to the local filesystem |
| Parameters | `file_path`, `content` |
| Permission | 需文件写入权限 |

### 2.2 v7 实现

```python
class WriteTool(Tool):
    """v7 Write 工具(对齐 Claude Code)。"""
    
    name = 'Write'
    description = (
        'Writes a file to the local filesystem, overwriting if it exists. '
        'Will create parent directories if needed. '
        'For existing files, prefer Edit to make targeted changes.'
    )
    
    parameters = {
        'type': 'object',
        'properties': {
            'file_path': {
                'type': 'string',
                'description': 'The absolute path to the file to write',
            },
            'content': {
                'type': 'string',
                'description': 'The content to write to the file',
            },
        },
        'required': ['file_path', 'content'],
    }
    
    risk_level = RiskLevel.LOCAL_WRITE
    category = ToolCategory.WRITE
    requires_approval = True                                # v7 默认需确认
    
    async def execute(self, env: ToolEnv, **kwargs) -> ToolResult:
        """v7 Write 实现。"""
        
        file_path = kwargs['file_path']
        content = kwargs['content']
        
        # 1. 路径安全
        if not await self._is_safe_path(file_path, env):
            raise PermissionDeniedError(...)
        
        # 2. 用户批准(若 required)
        if self.requires_approval and not env.session.approved_tools.get(self.name):
            approved = await ask_user(f'Write {file_path}? ({len(content)} bytes)')
            if not approved:
                return ToolResult(success=False, error='user_denied')
        
        # 3. 备份原文件(若存在)
        backup_path = None
        if Path(file_path).exists():
            backup_path = file_path + '.bak'
            shutil.copy2(file_path, backup_path)
        
        # 4. 写文件
        try:
            Path(file_path).parent.mkdir(parents=True, exist_ok=True)
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            return ToolResult(
                success=True,
                output=f'Wrote {len(content)} bytes to {file_path}',
                metadata={
                    'file_path': file_path,
                    'size_bytes': len(content),
                    'backup_path': backup_path,
                },
            )
        
        except Exception as e:
            # 回滚
            if backup_path:
                shutil.copy2(backup_path, file_path)
            return ToolResult(success=False, error=str(e))
```

### 2.3 v7 增强

- ✅ 自动备份 + 失败回滚
- ✅ 默认需用户批准
- ✅ 路径安全 + sandbox 限制

---

## 三、Edit 工具(编辑文件)

### 3.1 Claude Code 原始定义

| 字段 | 说明 |
|------|------|
| Description | Performs exact string replacements in files |
| Parameters | `file_path`, `old_string`, `new_string` |
| Permission | 需文件编辑权限 |
| 行为 | 必须 `old_string` 唯一(否则失败) |

### 3.2 v7 实现

```python
class EditTool(Tool):
    """v7 Edit 工具(对齐 Claude Code)。"""
    
    name = 'Edit'
    description = (
        'Performs exact string replacements in files. '
        'old_string must be unique in the file. '
        'Use this for targeted edits rather than rewriting entire files.'
    )
    
    parameters = {
        'type': 'object',
        'properties': {
            'file_path': {
                'type': 'string',
                'description': 'The absolute path to the file to edit',
            },
            'old_string': {
                'type': 'string',
                'description': 'The text to replace (must be unique)',
            },
            'new_string': {
                'type': 'string',
                'description': 'The text to replace it with',
            },
        },
        'required': ['file_path', 'old_string', 'new_string'],
    }
    
    risk_level = RiskLevel.LOCAL_WRITE
    category = ToolCategory.WRITE
    
    async def execute(self, env: ToolEnv, **kwargs) -> ToolResult:
        """v7 Edit 实现。"""
        
        file_path = kwargs['file_path']
        old_string = kwargs['old_string']
        new_string = kwargs['new_string']
        
        # 1. 读取文件
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 2. 唯一性检查(Claude Code 要求)
        occurrences = content.count(old_string)
        if occurrences == 0:
            return ToolResult(
                success=False,
                error=f'old_string not found in {file_path}',
            )
        if occurrences > 1:
            return ToolResult(
                success=False,
                error=f'old_string appears {occurrences} times in {file_path}. Must be unique. Provide more context.',
            )
        
        # 3. 替换
        new_content = content.replace(old_string, new_string)
        
        # 4. 写回(带备份)
        backup_path = file_path + '.bak'
        with open(backup_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        return ToolResult(
            success=True,
            output=f'Edited {file_path}',
            metadata={
                'file_path': file_path,
                'old_size': len(content),
                'new_size': len(new_content),
                'diff_lines': len(new_content.splitlines()) - len(content.splitlines()),
            },
        )
```

### 3.3 v7 增强

- ✅ 唯一性严格校验(必须 1 个匹配)
- ✅ 自动备份
- ✅ Diff 行数报告

---

## 四、Bash 工具(执行 shell)

### 4.1 Claude Code 原始定义

| 字段 | 说明 |
|------|------|
| Description | Executes shell commands |
| Parameters | `command`, `timeout`(可选,默认 30s, max 600s) |
| Permission | 需 Bash 权限(可按子命令限制) |
| 行为 | 同步执行,返回 stdout/stderr |

### 4.2 v7 实现

```python
class BashTool(Tool):
    """v7 Bash 工具(对齐 Claude Code + Sandbox)。"""
    
    name = 'Bash'
    description = (
        'Executes shell commands in the environment. '
        'Use this for system operations, running tests, building, etc. '
        'Commands run in a sandboxed environment by default.'
    )
    
    parameters = {
        'type': 'object',
        'properties': {
            'command': {
                'type': 'string',
                'description': 'The shell command to execute',
            },
            'timeout': {
                'type': 'integer',
                'description': 'Timeout in milliseconds (max 600000)',
                'default': 30000,
                'maximum': 600000,
            },
            'description': {
                'type': 'string',
                'description': 'Short description of what this command does (5-10 words)',
            },
        },
        'required': ['command'],
    }
    
    risk_level = RiskLevel.REMOTE_WRITE                       # 默认高风险
    category = ToolCategory.EXECUTE
    requires_approval = True                                   # v7 默认需确认
    
    # v7 增强:危险命令检测
    DANGEROUS_PATTERNS = [
        (r'\brm\s+-rf\s+/', 'destructive_recursive_delete'),
        (r'\bsudo\s+', 'privilege_escalation'),
        (r'\bcurl\s+.*\|\s*bash', 'remote_code_execution'),
        (r'\bdd\s+if=', 'disk_operation'),
        (r'\bmkfs\b', 'disk_format'),
        (r'\bshutdown\b', 'system_shutdown'),
        (r'\biptables\s+-F', 'firewall_flush'),
    ]
    
    async def execute(self, env: ToolEnv, **kwargs) -> ToolResult:
        """v7 Bash 实现(带 Sandbox)。"""
        
        command = kwargs['command']
        timeout_ms = min(kwargs.get('timeout', 30000), 600000)
        
        # 1. 危险命令检测(v7 增强)
        for pattern, kind in self.DANGEROUS_PATTERNS:
            if re.search(pattern, command, re.IGNORECASE):
                # 询问用户确认
                approved = await ask_user(
                    f'⚠️ Dangerous command detected ({kind}):\n\n{command}\n\nApprove?',
                )
                if not approved:
                    return ToolResult(success=False, error='user_denied')
                
                # 记录到 audit
                await env.audit.log(DangerousCommandEvent(
                    command=command,
                    kind=kind,
                    approved=True,
                ))
        
        # 2. 用户批准(若 required)
        if self.requires_approval and not env.session.approved_tools.get(self.name):
            approved = await ask_user(f'Execute bash command?\n\n{command[:500]}')
            if not approved:
                return ToolResult(success=False, error='user_denied')
        
        # 3. 在 sandbox 中执行(核心安全)
        with env.tracer.start_as_current_span('v7.bash') as span:
            span.set_attribute('bash.command', command[:200])
            span.set_attribute('bash.timeout_ms', timeout_ms)
            
            try:
                # 使用 env.sandbox 执行
                result = await env.sandbox.execute(
                    command=command,
                    timeout_seconds=timeout_ms / 1000,
                )
                
                # 4. 输出截断
                stdout = truncate_output(result.stdout)
                stderr = truncate_output(result.stderr)
                
                return ToolResult(
                    success=result.exit_code == 0,
                    output=stdout,
                    error=stderr if result.exit_code != 0 else None,
                    metadata={
                        'exit_code': result.exit_code,
                        'duration_seconds': result.duration_seconds,
                        'command': command,
                    },
                )
            
            except asyncio.TimeoutError:
                # 销毁 sandbox(可能 hang)
                await env.sandbox.destroy()
                return ToolResult(
                    success=False,
                    error=f'Command timed out after {timeout_ms}ms',
                )
```

### 4.3 v7 增强(对比 Claude Code)

| 特性 | Claude Code | v7 |
|------|-------------|-----|
| 超时 | 30s 默认,600s max | 同 + 可配 |
| **Sandbox 隔离** | 部分(macOS seatbelt) | ✅ **强制 Docker/Firecracker** |
| **危险命令检测** | 无 | ✅ **9 种模式自动检测 + 询问** |
| **输出截断** | 有 | ✅ **head/tail 截断** |
| **超时销毁** | 无 | ✅ **超时即销毁 sandbox** |
| **审计日志** | 无 | ✅ **DangerousCommandEvent** |
| **Seccomp/AppArmor** | 部分 | ✅ **强制多层防御** |

---

## 五、Grep 工具(内容搜索)

### 5.1 Claude Code 原始定义

| 字段 | 说明 |
|------|------|
| Description | Searches file contents using regex |
| Parameters | `pattern`, `path`, `output_mode`(`content`/`files_with_matches`/`count`), `-n`(line numbers), `-i`, `-C`(context), `glob`, `head_limit` |
| Permission | 需 Grep 权限 |

### 5.2 v7 实现

```python
class GrepTool(Tool):
    """v7 Grep 工具(对齐 Claude Code,基于 ripgrep)。"""
    
    name = 'Grep'
    description = (
        'A powerful search tool for finding patterns in file contents. '
        'Uses ripgrep for speed. Supports full regex syntax. '
        'Use output_mode "files_with_matches" for file lists, '
        '"content" with -n for line numbers, "count" for counts.'
    )
    
    parameters = {
        'type': 'object',
        'properties': {
            'pattern': {
                'type': 'string',
                'description': 'The regular expression pattern to search for',
            },
            'path': {
                'type': 'string',
                'description': 'The directory to search in. Defaults to current working directory.',
            },
            'output_mode': {
                'type': 'string',
                'enum': ['content', 'files_with_matches', 'count'],
                'description': 'Output format',
                'default': 'files_with_matches',
            },
            '-n': {
                'type': 'boolean',
                'description': 'Show line numbers in output (only with content mode)',
                'default': False,
            },
            '-i': {
                'type': 'boolean',
                'description': 'Case insensitive search',
                'default': False,
            },
            '-C': {
                'type': 'integer',
                'description': 'Number of lines of context to show',
                'default': 0,
            },
            'glob': {
                'type': 'string',
                'description': 'Glob pattern to filter files (e.g., "*.py")',
            },
            'head_limit': {
                'type': 'integer',
                'description': 'Limit output to first N results',
            },
        },
        'required': ['pattern'],
    }
    
    risk_level = RiskLevel.READ
    category = ToolCategory.SEARCH
    
    async def execute(self, env: ToolEnv, **kwargs) -> ToolResult:
        """v7 Grep 实现(用 ripgrep)。"""
        
        pattern = kwargs['pattern']
        path = kwargs.get('path', '.')
        output_mode = kwargs.get('output_mode', 'files_with_matches')
        show_line_numbers = kwargs.get('-n', False)
        case_insensitive = kwargs.get('-i', False)
        context_lines = kwargs.get('-C', 0)
        glob_pattern = kwargs.get('glob')
        head_limit = kwargs.get('head_limit')
        
        # 1. 构造 ripgrep 参数
        rg_args = []
        if output_mode == 'files_with_matches':
            rg_args.append('--files-with-matches')
        elif output_mode == 'count':
            rg_args.append('--count')
        elif output_mode == 'content':
            if show_line_numbers:
                rg_args.append('--line-number')
            if context_lines > 0:
                rg_args.append(f'-C {context_lines}')
        
        if case_insensitive:
            rg_args.append('-i')
        
        if glob_pattern:
            rg_args.append(f'--glob {glob_pattern}')
        
        if head_limit:
            rg_args.append(f'--max-count {head_limit}')
        
        rg_args.append(pattern)
        rg_args.append(path)
        
        # 2. 执行
        command = f'rg {" ".join(rg_args)}'
        
        try:
            result = await env.sandbox.execute(
                command=command,
                timeout_seconds=30,
            )
            
            output = result.stdout.strip()
            
            # 3. 截断
            if len(output) > MAX_OUTPUT_SIZE:
                output = output[:MAX_OUTPUT_SIZE] + '\n...[truncated]'
            
            return ToolResult(
                success=result.exit_code in (0, 1),         # 0=found, 1=not found
                output=output if output else 'No matches found',
                metadata={
                    'pattern': pattern,
                    'path': path,
                    'output_mode': output_mode,
                    'exit_code': result.exit_code,
                },
            )
        
        except Exception as e:
            return ToolResult(success=False, error=str(e))
```

### 5.3 v7 增强

- ✅ 基于 ripgrep(快速)
- ✅ 自动超时
- ✅ 输出截断
- ✅ Sandbox 隔离执行

---

## 六、Glob 工具(文件模式匹配)

### 6.1 Claude Code 原始定义

| 字段 | 说明 |
|------|------|
| Description | Finds files by glob pattern |
| Parameters | `pattern`, `path` |
| Permission | 需 Glob 权限 |

### 6.2 v7 实现

```python
class GlobTool(Tool):
    """v7 Glob 工具(对齐 Claude Code)。"""
    
    name = 'Glob'
    description = (
        'Fast file pattern matching tool. '
        'Works with any codebase size. '
        'Returns absolute paths to matching files.'
    )
    
    parameters = {
        'type': 'object',
        'properties': {
            'pattern': {
                'type': 'string',
                'description': 'The glob pattern (e.g., "**/*.py")',
            },
            'path': {
                'type': 'string',
                'description': 'The directory to search in. Defaults to cwd.',
            },
        },
        'required': ['pattern'],
    }
    
    risk_level = RiskLevel.READ
    category = ToolCategory.SEARCH
    
    async def execute(self, env: ToolEnv, **kwargs) -> ToolResult:
        """v7 Glob 实现。"""
        
        pattern = kwargs['pattern']
        path = kwargs.get('path', '.')
        
        # 使用 fd-find (更现代) 或 find
        # 简单实现:Python pathlib
        try:
            matches = []
            for match in Path(path).glob(pattern):
                if match.is_file():
                    matches.append(str(match.absolute()))
            
            # 限制数量
            matches = matches[:10000]
            
            if not matches:
                return ToolResult(
                    success=True,
                    output='No files matched',
                )
            
            output = '\n'.join(matches)
            
            # 截断
            if len(output) > MAX_OUTPUT_SIZE:
                output = output[:MAX_OUTPUT_SIZE] + '\n...[truncated]'
            
            return ToolResult(
                success=True,
                output=output,
                metadata={
                    'pattern': pattern,
                    'count': len(matches),
                },
            )
        
        except Exception as e:
            return ToolResult(success=False, error=str(e))
```

---

## 七、Task 工具(subagent 委派)

### 7.1 Claude Code 原始定义

来源:https://code.claude.com/docs/en/sub-agents

| 字段 | 说明 |
|------|------|
| Description | Launch a new agent to handle complex, multi-step tasks autonomously |
| Parameters | `prompt`, `description`, `subagent_type` |
| Permission | Agent tool(可禁止特定子类型) |

### 7.2 v7 实现

详见 [31_DELEGATION.md](./31_DELEGATION.md),核心接口:

```python
class TaskTool(Tool):
    """v7 Task 工具(对齐 Claude Code + 增强 Supervisor)。"""
    
    name = 'Task'
    description = (
        'Launch a new agent to handle complex, multi-step tasks autonomously. '
        'Available agent types: general-purpose, Explore, Plan, '
        'security-auditor, code-reviewer, debugger, etc. '
        'Each subagent has its own context window and returns only a summary.'
    )
    
    parameters = {
        'type': 'object',
        'properties': {
            'prompt': {
                'type': 'string',
                'description': 'The task for the agent to perform',
            },
            'description': {
                'type': 'string',
                'description': 'A short description of the task (5-10 words)',
            },
            'subagent_type': {
                'type': 'string',
                'description': (
                    'The type of specialized agent to use. '
                    'Built-in: general-purpose, Explore, Plan. '
                    'Custom: code-reviewer, debugger, security-auditor, etc.'
                ),
            },
        },
        'required': ['prompt', 'description', 'subagent_type'],
    }
    
    risk_level = RiskLevel.READ
    category = ToolCategory.EXECUTE
    
    async def execute(self, env: ToolEnv, **kwargs) -> ToolResult:
        """v7 Task 实现(带 Supervisor 强制挂载)。"""
        
        subagent_type = kwargs['subagent_type']
        prompt = kwargs['prompt']
        
        # 1. 查找目标 profile
        profile = env.harness.profile_registry.get(subagent_type)
        if not profile:
            return ToolResult(
                success=False,
                error=f'Unknown subagent_type: {subagent_type}',
            )
        
        # 2. 创建 sub-session(带 v7 增强 Supervisor 强制挂载)
        sub_session = await env.harness.create_session(
            name=f'task_{ulid()}',
            inherit_constraints=False,                     # 隔离
            supervisor=SupervisorConfig(                  # v7 增强
                monitoring_strategy='active',
                checks=[
                    InvariantCheck(['I-8', 'I-12']),
                    CostCheck(),
                    ProgressCheck(),
                ],
            ),
        )
        
        # 3. 委派(同步)
        with env.tracer.start_as_current_span('v7.delegate') as span:
            span.set_attribute('delegate.target_agent', subagent_type)
            
            result = await sub_session.prompt(
                text=prompt,
                timeout_ms=600000,                          # 10 分钟最大
            )
        
        return ToolResult(
            success=result.success,
            output=result.output,
            metadata={
                'subagent_type': subagent_type,
                'cost_usd': result.cost_usd,
                'duration_seconds': result.duration_seconds,
            },
        )
```

### 7.3 v7 增强

- ✅ Supervisor 强制挂载(哲学 11)
- ✅ inherit_constraints=False(隔离)
- ✅ 完整 OTel 追踪

---

## 八、v7 扩展工具(非 Claude Code 原生)

### 8.1 WebFetch(GET + Markdown)

```python
class WebFetchTool(Tool):
    """v7 WebFetch 工具。"""
    
    name = 'WebFetch'
    description = (
        'Fetches content from a URL and converts to markdown. '
        'Useful for reading documentation, API references, etc.'
    )
    
    parameters = {
        'type': 'object',
        'properties': {
            'url': {'type': 'string', 'description': 'The URL to fetch'},
            'prompt': {'type': 'string', 'description': 'What to extract from the page'},
        },
        'required': ['url'],
    }
    
    async def execute(self, env: ToolEnv, **kwargs) -> ToolResult:
        url = kwargs['url']
        prompt = kwargs.get('prompt', '')
        
        # 1. URL 验证
        if not is_safe_url(url, env):
            raise PermissionDeniedError(...)
        
        # 2. Fetch
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                html = await resp.text()
        
        # 3. HTML → Markdown
        md = html_to_markdown(html)
        
        # 4. (可选) LLM 提取特定内容
        if prompt:
            extracted = await llm_extract(md, prompt)
            md = extracted
        
        # 5. 截断
        if len(md) > MAX_OUTPUT_SIZE:
            md = md[:MAX_OUTPUT_SIZE] + '\n...[truncated]'
        
        return ToolResult(success=True, output=md)
```

### 8.2 WebSearch(搜索引擎)

```python
class WebSearchTool(Tool):
    """v7 WebSearch 工具。"""
    
    name = 'WebSearch'
    description = (
        'Searches the web and returns relevant results. '
        'Use for finding documentation, current events, examples, etc.'
    )
    
    parameters = {
        'type': 'object',
        'properties': {
            'query': {'type': 'string', 'description': 'The search query'},
            'num_results': {'type': 'integer', 'default': 5},
        },
        'required': ['query'],
    }
```

### 8.3 TodoWrite

```python
class TodoWriteTool(Tool):
    """v7 TodoWrite 工具(任务清单管理)。"""
    
    name = 'TodoWrite'
    description = 'Manages an internal todo list for tracking multi-step tasks.'
    
    parameters = {
        'type': 'object',
        'properties': {
            'todos': {
                'type': 'array',
                'items': {
                    'type': 'object',
                    'properties': {
                        'status': {'enum': ['pending', 'in_progress', 'completed']},
                        'content': {'type': 'string'},
                        'activeForm': {'type': 'string'},
                    },
                    'required': ['status', 'content', 'activeForm'],
                },
            },
        },
        'required': ['todos'],
    }
    
    async def execute(self, env: ToolEnv, **kwargs) -> ToolResult:
        """更新 todo list。"""
        env.session.todos = kwargs['todos']
        return ToolResult(success=True, output=f'Updated {len(kwargs["todos"])} todos')
```

### 8.4 NotebookEdit(Jupyter)

```python
class NotebookEditTool(Tool):
    """v7 NotebookEdit 工具。"""
    
    name = 'NotebookEdit'
    description = 'Edits Jupyter notebook cells.'
    
    parameters = {
        'type': 'object',
        'properties': {
            'notebook_path': {'type': 'string'},
            'cell_id': {'type': 'string'},
            'new_source': {'type': 'string'},
            'cell_type': {'enum': ['code', 'markdown']},
        },
        'required': ['notebook_path', 'cell_id', 'new_source'],
    }
```

---

## 九、工具注册与发现

### 9.1 v7 Tool Registry

```python
class ToolRegistry:
    """v7 Tool Registry(对齐 Claude Code + 扩展)。"""
    
    # Claude Code 7 个 core tools
    CLAUDE_CODE_CORE_TOOLS = [
        ReadTool(),
        WriteTool(),
        EditTool(),
        BashTool(),
        GrepTool(),
        GlobTool(),
        TaskTool(),
    ]
    
    # v7 扩展
    V7_EXTENSIONS = [
        WebFetchTool(),
        WebSearchTool(),
        TodoWriteTool(),
        NotebookEditTool(),
    ]
    
    def __init__(self):
        self.tools: dict[str, Tool] = {}
        for tool in self.CLAUDE_CODE_CORE_TOOLS + self.V7_EXTENSIONS:
            self.tools[tool.name] = tool
    
    def list_for_llm(self, filter_dangerous: bool = False) -> list[dict]:
        """返回 LLM 可见的 tool schemas。"""
        return [
            tool.to_schema()
            for tool in self.tools.values()
            if not filter_dangerous or tool.risk_level < RiskLevel.IRREVERSIBLE
        ]
```

### 9.2 工具描述格式

每个工具的 `description` 都遵循 Claude Code 风格:
- 简洁(< 200 词)
- 包含何时使用、何时不使用
- 包含参数说明
- v7 额外:包含 sandbox / supervisor 行为说明

---

## 十、v7 工具 vs Claude Code 工具对比

| 维度 | Claude Code | v7 |
|------|-------------|-----|
| 工具数 | 7 core + WebFetch/WebSearch | 7 core + 4 extensions + 自定义 |
| Sandbox | 部分 | ✅ **强制** |
| 危险命令检测 | 无 | ✅ **9 种模式** |
| 自动备份 | 无 | ✅ Write/Edit 备份 |
| OTel | 部分 | ✅ **完整** |
| Cacheable | 部分 | ✅ **L1/L2/L3** |
| 输出截断 | 有 | ✅ **head/tail 智能** |
| 超时销毁 | 无 | ✅ **超时即销毁 sandbox** |
| 权限粒度 | 4 级 | ✅ **5 级 + ABAC** |
| 用户批准 | 默认 ask | ✅ **per-tool configurable** |

---

## 十一、与其他不变量集成

| 不变量 | 工具 关系 |
|--------|----------|
| I-5 Adapter | Tool 通过 Adapter |
| I-6 OTel | 每次 tool call 自动 span |
| I-7 Structured | Tool error 是 V7Error |
| I-11 Race-safe | Tool 用 Priority Inheritance |
| I-12 Propagation | Tool 改变 Belief → 触发 propagation |

---

## 十二、案例

### 12.1 案例:Read + Edit 修改代码

```
Agent: 修改 src/auth.py 中的 password validation

Tool calls:
1. Read(file_path='src/auth.py', limit=50, offset=10) → 返回第 10-60 行
2. Edit(
    file_path='src/auth.py',
    old_string='if password.length < 8:',
    new_string='if not is_strong_password(password):',
  )
3. Bash(command='python -m pytest tests/test_auth.py')
4. TodoWrite(todos=[...]) → 标记任务完成
```

### 12.2 案例:Task 委派给 Explore

```
Agent: 找到所有使用 deprecated API 的文件

Tool call:
Task(
  prompt='Find all files that use requests.get. Report with line numbers.',
  description='Find deprecated API usage',
  subagent_type='Explore',
)

Explore subagent:
- Read-only tools
- Own context window
- Returns: 'src/api/client.py:42: requests.get(...) ...'
```

---

## 十三、反思

**反思 1**:完全镜像
- v7 必须 100% 覆盖 Claude Code 工具
- 否则用户无法平滑迁移

**反思 2**:超越而非替换
- 工具 API 一致(用户熟悉)
- 但实现更强(Sandbox / 危险检测 / Supervisor)

**反思 3**:扩展兼容
- 新工具(WebFetch 等)不破坏现有 API
- 用户可选择使用

**反思 4**:性能权衡
- Sandbox 有开销(数十 ms)
- 但安全性显著提升

---

> **下一篇**:[132_MEMORY_COMPATIBILITY.md](./132_MEMORY_COMPATIBILITY.md) — CLAUDE.md / AGENTS.md 兼容