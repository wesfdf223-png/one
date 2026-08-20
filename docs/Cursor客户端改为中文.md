# 如何把 Cursor 客户端改成中文

Cursor 桌面客户端目前**没有官方完整中文界面**。能汉化的是继承自 VS Code 的编辑器外壳；Agent、Composer、Cursor Settings 等自有界面大多仍是英文。

官网文档有简体中文站（[cursor.com/cn](https://cursor.com/cn/docs)），那是**网站文档**语言，**不会**把桌面客户端改成中文。

---

## 1. 能改、不能改

| 部分 | 能否中文 | 做法 |
|------|----------|------|
| 菜单、资源管理器、终端、VS Code 设置面板等**编辑器外壳** | 可以（部分） | 安装 VS Code 简体中文语言包，再用 Configure Display Language |
| Agent / Chat、Composer、Cursor Settings（账号/订阅等） | 目前基本不能 | 官方仍为英文硬编码 |
| AI 对话回复语言 | 可以单独设 | User Rules，或直接用中文提问 |

官方员工说明：完整多语言 UI 在考虑中，没有时间表。当前权宜办法是继承 VS Code 语言包，因此会出现「一半中文、一半英文」。

---

## 2. 把界面改成简体中文（推荐）

### 方法 A：命令面板（最直接）

1. 打开命令面板
   - Windows / Linux：`Ctrl+Shift+P`
   - macOS：`Cmd+Shift+P`
2. 输入并选择 **`Configure Display Language`**
   （完整命令名常显示为 **`Preferences: Configure Display Language`**）
3. 在语言列表里选 **`zh-cn`（中文(简体) / Chinese (Simplified)）**
   - 若还没装语言包，Cursor 会提示安装 **Chinese (Simplified) 简体中文**
4. **重启 Cursor** 后生效

### 方法 B：先装语言包，再切换

1. 打开扩展面板
   - Windows / Linux：`Ctrl+Shift+X`
   - macOS：`Cmd+Shift+X`
2. 搜索：`Chinese` 或 `Chinese (Simplified)`
3. 安装微软官方包：
   **Chinese (Simplified) Language Pack for Visual Studio Code**
   - 发布者：**Microsoft**
   - 扩展 ID：`MS-CEINTL.vscode-language-pack-zh-hans`
4. 安装后若右下角弹出切换语言并重启，点确认
5. 没有提示就再用方法 A：`Configure Display Language` → `zh-cn` → 重启

**繁体中文**用另一个包：

- 扩展：Chinese (Traditional) Language Pack（`MS-CEINTL.vscode-language-pack-zh-hant`）
- 显示语言选 **`zh-tw`**

### 方法 C：手动改 `locale.json`（进阶）

`Configure Display Language` 实际会写入用户目录下的 `locale.json`。

| 系统 | 文件路径 |
|------|----------|
| Windows | `%APPDATA%\Cursor\User\locale.json` |
| macOS | `~/Library/Application Support/Cursor/User/locale.json` |
| Linux | `~/.config/Cursor/User/locale.json` |

内容示例：

```json
{
  "locale": "zh-cn"
}
```

保存后**必须重启** Cursor。语言包没装好的话，只改这个文件也不会完整汉化。

---

## 3. 注意点

- **必须重启**：语言切换后不重启，界面仍是英文。
- **只会汉化 VS Code 那一层**：文件/编辑/查看等菜单、资源管理器、搜索、终端、Problems、部分设置 UI、命令面板里的 VS Code 命令会变中文。
- **Cursor 自己的界面多半仍是英文**：Agent / Chat、Composer、Cursor Settings（`Ctrl/Cmd+Shift+J`）等。
- **扩展市场不是微软商店**：Cursor 走 Open VSX。微软语言包一般能搜到并安装；企业若开了扩展白名单，需放行 `MS-CEINTL.vscode-language-pack-zh-hans`。
- **从 VS Code 导入**：`Ctrl/Cmd+Shift+J` → General > Account → VS Code Import。若 VS Code 已设为 `zh-cn`，有可能一并带过来，但仍建议用 Configure Display Language 确认。
- **不要用来路不明的「汉化包」**：只用微软官方 Language Pack。第三方全界面汉化扩展可能过时、冲突，或带来安全风险。

---

## 4. 让 AI 用中文回复（和界面语言分开）

界面语言**不会**自动让 Agent 用中文回复。回复语言要单独设。

### 全局：User Rules（推荐）

1. 侧栏打开 **Customize**
2. 点 **Rules**
3. 加上：

```text
请始终使用简体中文回复。代码、标识符、提交信息和终端命令保持原样，不要翻译。
```

User Rules 会随 Cursor 账号同步。

### 仅当前项目

- 项目规则：`.cursor/rules/` 下的 `.mdc`，设为 Always Apply
- 或项目根目录 `AGENTS.md`

### 仅这一次对话

直接用中文提问，或在开头写「请用中文回答」。

### 限制

Rules 只作用于 Agent (Chat)，**不影响** Cursor Tab 补全、Inline Edit（`Ctrl/Cmd+K`）和 Bugbot PR review。

---

## 5. 最短操作清单

1. `Ctrl+Shift+P`（Mac：`Cmd+Shift+P`）
2. 运行 **Configure Display Language**
3. 选 **zh-cn**；没有就按提示安装 **Chinese (Simplified) Language Pack**（Microsoft）
4. **重启 Cursor**
5. 预期：菜单等变中文；Agent / Composer / Cursor 设置仍可能是英文——这是当前产品限制，不是你没设对
6. 若希望 AI 用中文：侧栏 **Customize → Rules**，加上「请始终使用简体中文回复」

中文文档入口：[cursor.com/cn/docs](https://cursor.com/cn/docs)
