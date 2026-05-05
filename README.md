<p align="center">
  <img src="https://img.shields.io/badge/Python-3.8+-blue.svg" alt="Python 3.8+" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="MIT License" />
  <img src="https://img.shields.io/badge/Dependencies-Zero-success.svg" alt="Zero Dependencies" />
  <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey.svg" alt="Cross Platform" />
</p>

<h1 align="center">TaskPilot</h1>

<p align="center">
  <strong>轻量级终端任务编排引擎</strong><br/>
  <em>YAML/JSON 驱动 · DAG 调度 · 并行执行 · 零外部依赖</em>
</p>

---

> **🌐 语言切换 / Language Switch**
>
> [简体中文](#简体中文) | [繁體中文](#繁體中文) | [English](#english)

---

<a id="简体中文"></a>

# 🇨🇳 简体中文

## 目录

- [🎉 项目介绍](#-项目介绍)
- [✨ 核心特性](#-核心特性)
- [🚀 快速开始](#-快速开始)
- [📖 详细使用指南](#-详细使用指南)
- [💡 设计思路与迭代规划](#-设计思路与迭代规划)
- [📦 打包与部署指南](#-打包与部署指南)
- [🤝 贡献指南](#-贡献指南)
- [📄 开源协议说明](#-开源协议说明)

---

## 🎉 项目介绍

**TaskPilot** 是一个轻量级的终端任务编排引擎 CLI 工具，专为开发者日常自动化场景而设计。无论是 CI/CD 流水线、本地开发环境初始化、批量数据处理，还是多步骤部署流程，TaskPilot 都能帮你用一份简洁的 YAML/JSON 配置文件，把复杂任务编排得井井有条。

### 为什么选择 TaskPilot？

- **零外部依赖** —— 仅使用 Python 标准库，自研轻量 YAML 解析器，安装即用，无需折腾环境
- **上手极快** —— YAML 配置直观易懂，5 分钟即可编排一条完整流水线
- **功能完备** —— DAG 调度、并行执行、条件分支、变量传递、重试机制、超时控制……该有的一个不少
- **结果可视** —— Unicode 表格摘要、甘特图时间线、JSON/Markdown 多格式报告导出
- **跨平台兼容** —— Linux、macOS、Windows 全平台支持，一处编写处处运行

> 💡 **一句话总结**：TaskPilot 就像是给你的终端装上了一个「任务自动驾驶仪」——告诉它要做什么，它自己搞定执行顺序、并行策略和错误处理。

---

## ✨ 核心特性

| 特性 | 说明 |
|:---|:---|
| 🔀 **DAG 任务编排** | 自动构建依赖图，拓扑排序执行，内置循环依赖检测 |
| ⚡ **并行执行** | 基于 `ThreadPoolExecutor`，支持 `max_parallel` 全局并发控制 |
| 🔀 **条件分支** | 支持 `{{var}} == "value"`、`{{var}} != "value"`、`exists {{var}}` 等条件表达式 |
| 🔄 **变量传递** | `{{var}}` 模板语法，支持全局变量、命令行覆盖、步骤间结果传递 |
| 🔁 **重试机制** | 可配置重试次数，内置指数退避等待策略 |
| ⏱️ **超时控制** | 每个步骤可设置独立超时，防止任务卡死 |
| 🛡️ **错误策略** | `stop`（遇错即停）、`continue`（继续执行）、`skip`（跳过失败依赖） |
| 📦 **零外部依赖** | 自研轻量 YAML 解析器，仅使用 Python 标准库 |
| 📊 **报告输出** | Unicode 表格摘要、甘特图时间线、JSON/Markdown 导出 |

---

## 🚀 快速开始

### 环境要求

- **Python** >= 3.8（推荐 3.9+）
- **操作系统**：Linux / macOS / Windows
- **其他依赖**：无（零外部依赖）

### 安装

```bash
# 通过 pip 安装（推荐）
pip install taskpilot

# 或者直接作为模块运行
python -m taskpilot.cli
```

> ⚠️ **注意**：TaskPilot 完全基于 Python 标准库，无需安装任何第三方包。如果你使用的是系统自带的 Python，确保版本不低于 3.8 即可。

### 30 秒体验

```bash
# 1. 创建示例管道
taskpilot init my-pipeline

# 2. 查看生成的配置文件
cat my-pipeline.yaml

# 3. 执行管道
taskpilot run my-pipeline.yaml

# 4. 查看执行结果摘要
# TaskPilot 会在终端输出 Unicode 表格摘要和甘特图时间线
```

### 第一个管道配置

创建 `pipeline.yaml`：

```yaml
name: hello-taskpilot
variables:
  greeting: Hello
  target: World
steps:
  - name: say-hello
    command: echo "{{greeting}}, {{target}}!"
  - name: show-date
    command: date
    depends_on: [say-hello]
  - name: list-files
    command: ls -la
    parallel: true
```

运行：

```bash
taskpilot run pipeline.yaml
```

输出示例：

```
╔══════════════════════════════════════════════════════════╗
║  TaskPilot - Pipeline Execution Summary                  ║
╠══════════════════════════════════════════════════════════╣
║  Pipeline: hello-taskpilot                               ║
║  Status: ✅ SUCCESS                                      ║
║  Total Steps: 3 / 3 passed                              ║
║  Duration: 1.23s                                        ║
╚══════════════════════════════════════════════════════════╝

┌─────────────┬──────────┬──────────┬─────────┐
│ Step        │ Status   │ Duration │ Retries │
├─────────────┼──────────┼──────────┼─────────┤
│ say-hello   │ ✅ PASS  │ 0.03s    │ 0       │
│ show-date   │ ✅ PASS  │ 0.05s    │ 0       │
│ list-files  │ ✅ PASS  │ 0.12s    │ 0       │
└─────────────┴──────────┴──────────┴─────────┘

Timeline (Gantt):
  say-hello   [0.00s ━━━━━━━━ 0.03s]
  show-date   [0.03s ━━━━━━━━ 0.08s]
  list-files  [0.00s ━━━━━━━━ 0.12s]
```

---

## 📖 详细使用指南

### CLI 命令一览

```bash
# 执行管道
taskpilot run <file>                    # 运行 YAML/JSON 管道配置
taskpilot run <file> --var key=value    # 覆盖全局变量
taskpilot run <file> --dry-run          # 预演模式，不实际执行
taskpilot run <file> --report json      # 输出 JSON 格式报告
taskpilot run <file> --report markdown  # 输出 Markdown 格式报告

# 校验管道配置
taskpilot validate <file>               # 检查配置语法和逻辑是否正确

# 初始化示例管道
taskpilot init [name]                   # 从模板创建示例管道文件
taskpilot init --template=ci-cd         # 指定模板类型

# 查看可用模板
taskpilot templates                     # 列出所有内置模板

# 版本信息
taskpilot version                       # 显示 TaskPilot 版本号
```

### YAML 配置完整参考

```yaml
# ===== 管道元信息 =====
name: my-pipeline                       # 管道名称（必填）
version: "1.0"                          # 管道版本（可选）
description: "我的第一个 TaskPilot 管道"  # 管道描述（可选）

# ===== 全局变量 =====
variables:
  project_dir: /tmp/project             # 字符串变量
  build_type: release                   # 构建类型
  max_retries: 3                        # 数值变量
  debug: true                           # 布尔变量

# ===== 全局配置 =====
on_error: continue                      # 错误策略：stop | continue | skip
max_parallel: 4                         # 最大并行数（默认：无限制）
timeout: 600                            # 全局超时时间（秒）
env:                                    # 全局环境变量
  NODE_ENV: production
  LANG: en_US.UTF-8

# ===== 步骤定义 =====
steps:
  # --- 基础步骤 ---
  - name: setup
    command: mkdir -p {{project_dir}}
    description: "创建项目目录"

  # --- 带依赖的步骤 ---
  - name: clone
    command: git clone https://github.com/example/repo {{project_dir}}
    depends_on: [setup]
    retry: 3                            # 失败重试次数
    timeout: 120                        # 单步超时（秒）

  # --- 带条件的步骤 ---
  - name: build
    command: cd {{project_dir}} && npm run build:{{build_type}}
    depends_on: [clone]
    condition: "{{install_result}}" == "success"

  # --- 并行步骤 ---
  - name: test
    command: cd {{project_dir}} && npm test
    depends_on: [install]
    parallel: true                      # 标记为可并行

  # --- 带环境变量的步骤 ---
  - name: deploy
    command: ./deploy.sh
    depends_on: [build, test]
    env:
      DEPLOY_ENV: staging
      API_KEY: "{{api_key}}"

  # --- 带工作目录的步骤 ---
  - name: lint
    command: npm run lint
    workdir: "{{project_dir}}"
    depends_on: [setup]
```

### 条件表达式语法

TaskPilot 支持以下条件表达式：

```yaml
steps:
  # 等值判断
  - name: deploy-prod
    command: ./deploy.sh production
    condition: "{{env}}" == "production"

  # 不等判断
  - name: deploy-staging
    command: ./deploy.sh staging
    condition: "{{env}}" != "production"

  # 变量存在性检查
  - name: optional-step
    command: echo "feature flag enabled"
    condition: "exists {{feature_flag}}"

  # 组合条件（使用 && 和 ||）
  - name: full-deploy
    command: ./deploy.sh --full
    condition: "{{env}}" == "production" && "{{test_result}}" == "passed"
```

### 变量系统详解

```yaml
name: variable-demo
variables:
  # 全局变量：在所有步骤中可用
  app_name: my-app
  version: "2.0"

steps:
  - name: set-version
    command: echo "Building {{app_name}} v{{version}}"

  - name: build
    command: |
      cd /tmp/{{app_name}}
      make build VERSION={{version}}
    depends_on: [set-version]

  - name: deploy
    # 步骤输出会自动注册为变量，可供后续步骤引用
    command: |
      VERSION=$(cat /tmp/{{app_name}}/version.txt)
      echo "Deploying version $VERSION"
    depends_on: [build]
```

**命令行覆盖变量：**

```bash
taskpilot run pipeline.yaml --var app_name=prod-app --var version=3.0
```

### 错误策略详解

```yaml
name: error-strategy-demo

# stop —— 遇错即停（默认行为）
# 任何步骤失败后，立即终止整个管道
on_error: stop

# continue —— 继续执行
# 步骤失败后标记为 FAILED，但继续执行后续步骤
on_error: continue

# skip —— 跳过失败依赖
# 如果某步骤依赖的步骤失败了，自动跳过该步骤
on_error: skip
```

### 重试与超时

```yaml
steps:
  - name: fetch-data
    command: curl -s https://api.example.com/data
    retry: 5                            # 最多重试 5 次
    retry_delay: 2                      # 初始重试延迟 2 秒（指数退避）
    timeout: 30                         # 超过 30 秒自动终止

  - name: long-running-task
    command: ./heavy-computation.sh
    timeout: 3600                       # 1 小时超时
    retry: 0                            # 不重试
```

### JSON 配置格式

除了 YAML，TaskPilot 同样支持 JSON 格式：

```json
{
  "name": "json-pipeline",
  "variables": {
    "project_dir": "/tmp/project"
  },
  "steps": [
    {
      "name": "setup",
      "command": "mkdir -p {{project_dir}}"
    },
    {
      "name": "build",
      "command": "cd {{project_dir}} && make",
      "depends_on": ["setup"],
      "retry": 3,
      "timeout": 300
    }
  ]
}
```

### 报告导出

```bash
# JSON 格式报告
taskpilot run pipeline.yaml --report json > report.json

# Markdown 格式报告
taskpilot run pipeline.yaml --report markdown > report.md

# 指定输出文件
taskpilot run pipeline.yaml --report json --output ./reports/latest.json
```

---

## 💡 设计思路与迭代规划

### 设计哲学

TaskPilot 的核心理念可以概括为三个词：**轻量、直观、可靠**。

1. **轻量优先** —— 拒绝依赖地狱。很多任务编排工具动辄依赖几十个第三方包，安装过程就是一场噩梦。TaskPilot 从第一天起就坚持零外部依赖，自研了轻量级 YAML 解析器，确保 `pip install` 一条命令就能搞定。

2. **配置即代码** —— YAML/JSON 配置文件就是你的「任务代码」。它应该像写文档一样自然，而不是像写程序一样复杂。`{{var}}` 模板语法简单直观，学习成本几乎为零。

3. **渐进增强** —— 简单任务简单配，复杂任务有支撑。一个两步串联的流水线和一个包含条件分支、并行执行、重试机制的复杂流程，使用的是同一套配置体系。

### 架构概览

```
┌─────────────────────────────────────────────────────┐
│                    CLI 入口层                        │
│         (argparse 命令行参数解析)                     │
├─────────────────────────────────────────────────────┤
│                  配置解析层                          │
│    (YAML/JSON 解析 → 变量注入 → 语法校验)            │
├─────────────────────────────────────────────────────┤
│                  DAG 调度层                          │
│  (依赖图构建 → 拓扑排序 → 循环检测 → 并行调度)       │
├─────────────────────────────────────────────────────┤
│                  执行引擎层                          │
│  (命令执行 → 超时控制 → 重试机制 → 错误处理)         │
├─────────────────────────────────────────────────────┤
│                  报告输出层                          │
│  (表格摘要 → 甘特图 → JSON/Markdown 导出)           │
└─────────────────────────────────────────────────────┘
```

### 迭代规划

| 阶段 | 版本 | 计划功能 |
|:---|:---|:---|
| 🟢 **已完成** | v1.0 | DAG 编排、并行执行、条件分支、变量系统、重试/超时、报告输出 |
| 🟡 **进行中** | v1.1 | 步骤输出捕获与变量注册、`workdir` 支持、更丰富的条件表达式 |
| 🔵 **规划中** | v1.2 | 管道嵌套引用（`include`）、内置函数（`timestamp()`、`env()`）、SSH 远程执行 |
| ⚪ **远期** | v2.0 | Web Dashboard、管道模板市场、插件系统、分布式执行 |

---

## 📦 打包与部署指南

### 本地开发安装

```bash
# 克隆仓库
git clone https://github.com/your-username/taskpilot.git
cd taskpilot

# 以开发模式安装（可编辑模式）
pip install -e .

# 验证安装
taskpilot version
```

### 构建发布包

```bash
# 安装构建工具
pip install build

# 构建 sdist 和 wheel
python -m build

# 构建产物位于 dist/ 目录
ls dist/
# taskpilot-1.0.0.tar.gz
# taskpilot-1.0.0-py3-none-any.whl
```

### 发布到 PyPI

```bash
# 安装 Twine
pip install twine

# 检查包内容
twine check dist/*

# 上传到 PyPI（测试环境）
twine upload --repository testpypi dist/*

# 上传到 PyPI（正式环境）
twine upload dist/*
```

### 兼容环境

| 环境 | 最低版本 | 推荐版本 |
|:---|:---|:---|
| Python | 3.8 | 3.10+ |
| pip | 19.0 | 最新版 |
| 操作系统 | — | Linux (Ubuntu 20.04+) / macOS 12+ / Windows 10+ |

### 注意事项

- ⚠️ TaskPilot 使用自研 YAML 解析器，支持 YAML 1.1 核心子集。如果遇到复杂的 YAML 特性（如锚点引用、多文档流），建议使用 JSON 格式作为替代。
- ⚠️ Windows 用户请注意：命令中的路径分隔符应使用正斜杠 `/` 或双反斜杠 `\\`。
- ⚠️ 并行执行依赖 `ThreadPoolExecutor`，在 Windows 上可能受到全局解释器锁（GIL）的限制，对于 CPU 密集型任务建议降低 `max_parallel` 值。

---

## 🤝 贡献指南

我们欢迎并感谢每一位贡献者！无论是提交 Bug、改进文档，还是贡献新功能，你的参与都让 TaskPilot 变得更好。

### 贡献流程

1. **Fork** 本仓库到你的 GitHub 账号
2. **Clone** 你的 Fork 到本地
3. **创建分支**：`git checkout -b feature/your-feature-name`
4. **开发与测试**：编写代码并确保所有测试通过
5. **提交代码**：`git commit -m "feat: 添加你的功能描述"`
6. **推送分支**：`git push origin feature/your-feature-name`
7. **提交 PR**：在 GitHub 上创建 Pull Request

### 提交规范

我们遵循 [Conventional Commits](https://www.conventionalcommits.org/) 规范：

```
feat: 新功能
fix: 修复 Bug
docs: 文档更新
style: 代码格式调整
refactor: 代码重构
test: 测试相关
chore: 构建/工具链相关
```

### 代码风格

- 遵循 **PEP 8** 编码规范
- 使用 **4 空格缩进**
- 函数和类需要有清晰的 **docstring**
- 变量命名使用 **snake_case**，类名使用 **PascalCase**
- 保持代码简洁，单个函数不超过 **50 行**

### 问题反馈

如果你发现了 Bug 或有功能建议，请通过 [GitHub Issues](https://github.com/your-username/taskpilot/issues) 提交。提交 Issue 时请附上：

- **问题描述**：清晰描述你遇到的问题
- **复现步骤**：如何一步步复现该问题
- **环境信息**：操作系统、Python 版本、TaskPilot 版本
- **期望行为**：你认为正确的表现应该是什么

---

## 📄 开源协议说明

TaskPilot 采用 **MIT License** 开源。

```
MIT License

Copyright (c) 2024 TaskPilot Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

这意味着你可以：
- ✅ **自由使用** —— 个人项目、商业项目均可
- ✅ **自由修改** —— 根据需求定制功能
- ✅ **自由分发** —— 随你的项目一起发布
- ✅ **商业使用** —— 无需支付任何费用

唯一的「要求」是保留原始的版权声明和 MIT 协议文本。

---

> 📌 **回到顶部**：[简体中文](#简体中文) | [繁體中文](#繁體中文) | [English](#english)

---
---

<a id="繁體中文"></a>

# 🇹🇼 繁體中文

## 目錄

- [🎉 專案介紹](#-專案介紹-1)
- [✨ 核心特性](#-核心特性-1)
- [🚀 快速開始](#-快速開始-1)
- [📖 詳細使用指南](#-詳細使用指南-1)
- [💡 設計思路與迭代規劃](#-設計思路與迭代規劃-1)
- [📦 打包與部署指南](#-打包與部署指南-1)
- [🤝 貢獻指南](#-貢獻指南-1)
- [📄 開源協議說明](#-開源協議說明-1)

---

## 🎉 專案介紹

**TaskPilot** 是一個輕量級的終端任務編排引擎 CLI 工具，專為開發者日常自動化場景而設計。無論是 CI/CD 流水線、本地開發環境初始化、批次資料處理，還是多步驟部署流程，TaskPilot 都能幫你用一份簡潔的 YAML/JSON 設定檔，把複雜任務編排得井井有條。

### 為什麼選擇 TaskPilot？

- **零外部依賴** —— 僅使用 Python 標準庫，自研輕量 YAML 解析器，安裝即用，無需折騰環境
- **上手極快** —— YAML 設定直觀易懂，5 分鐘即可編排一條完整流水線
- **功能完備** —— DAG 調度、平行執行、條件分支、變數傳遞、重試機制、逾時控制……該有的一個不少
- **結果可視** —— Unicode 表格摘要、甘特圖時間軸、JSON/Markdown 多格式報告匯出
- **跨平台相容** —— Linux、macOS、Windows 全平台支援，一處編寫處處執行

> 💡 **一句話總結**：TaskPilot 就像是給你的終端裝上了一個「任務自動駕駛儀」——告訴它要做什麼，它自己搞定執行順序、平行策略和錯誤處理。

---

## ✨ 核心特性

| 特性 | 說明 |
|:---|:---|
| 🔀 **DAG 任務編排** | 自動建構依賴圖，拓撲排序執行，內建循環依賴偵測 |
| ⚡ **平行執行** | 基於 `ThreadPoolExecutor`，支援 `max_parallel` 全域並行控制 |
| 🔀 **條件分支** | 支援 `{{var}} == "value"`、`{{var}} != "value"`、`exists {{var}}` 等條件運算式 |
| 🔄 **變數傳遞** | `{{var}}` 模板語法，支援全域變數、命令列覆蓋、步驟間結果傳遞 |
| 🔁 **重試機制** | 可設定重試次數，內建指數退避等待策略 |
| ⏱️ **逾時控制** | 每個步驟可設定獨立逾時，防止任務卡死 |
| 🛡️ **錯誤策略** | `stop`（遇錯即停）、`continue`（繼續執行）、`skip`（跳過失敗依賴） |
| 📦 **零外部依賴** | 自研輕量 YAML 解析器，僅使用 Python 標準庫 |
| 📊 **報告輸出** | Unicode 表格摘要、甘特圖時間軸、JSON/Markdown 匯出 |

---

## 🚀 快速開始

### 環境需求

- **Python** >= 3.8（建議 3.9+）
- **作業系統**：Linux / macOS / Windows
- **其他依賴**：無（零外部依賴）

### 安裝

```bash
# 透過 pip 安裝（推薦）
pip install taskpilot

# 或者直接作為模組執行
python -m taskpilot.cli
```

> ⚠️ **注意**：TaskPilot 完全基於 Python 標準庫，無需安裝任何第三方套件。如果你使用的是系統自帶的 Python，確保版本不低於 3.8 即可。

### 30 秒體驗

```bash
# 1. 建立範例管道
taskpilot init my-pipeline

# 2. 查看產生的設定檔
cat my-pipeline.yaml

# 3. 執行管道
taskpilot run my-pipeline.yaml

# 4. 查看執行結果摘要
# TaskPilot 會在終端輸出 Unicode 表格摘要和甘特圖時間軸
```

### 第一個管道設定

建立 `pipeline.yaml`：

```yaml
name: hello-taskpilot
variables:
  greeting: Hello
  target: World
steps:
  - name: say-hello
    command: echo "{{greeting}}, {{target}}!"
  - name: show-date
    command: date
    depends_on: [say-hello]
  - name: list-files
    command: ls -la
    parallel: true
```

執行：

```bash
taskpilot run pipeline.yaml
```

輸出範例：

```
╔══════════════════════════════════════════════════════════╗
║  TaskPilot - Pipeline Execution Summary                  ║
╠══════════════════════════════════════════════════════════╣
║  Pipeline: hello-taskpilot                               ║
║  Status: ✅ SUCCESS                                      ║
║  Total Steps: 3 / 3 passed                              ║
║  Duration: 1.23s                                        ║
╚══════════════════════════════════════════════════════════╝

┌─────────────┬──────────┬──────────┬─────────┐
│ Step        │ Status   │ Duration │ Retries │
├─────────────┼──────────┼──────────┼─────────┤
│ say-hello   │ ✅ PASS  │ 0.03s    │ 0       │
│ show-date   │ ✅ PASS  │ 0.05s    │ 0       │
│ list-files  │ ✅ PASS  │ 0.12s    │ 0       │
└─────────────┴──────────┴──────────┴─────────┘

Timeline (Gantt):
  say-hello   [0.00s ━━━━━━━━ 0.03s]
  show-date   [0.03s ━━━━━━━━ 0.08s]
  list-files  [0.00s ━━━━━━━━ 0.12s]
```

---

## 📖 詳細使用指南

### CLI 命令一覽

```bash
# 執行管道
taskpilot run <file>                    # 執行 YAML/JSON 管道設定
taskpilot run <file> --var key=value    # 覆蓋全域變數
taskpilot run <file> --dry-run          # 預演模式，不實際執行
taskpilot run <file> --report json      # 輸出 JSON 格式報告
taskpilot run <file> --report markdown  # 輸出 Markdown 格式報告

# 校驗管道設定
taskpilot validate <file>               # 檢查設定語法和邏輯是否正確

# 初始化範例管道
taskpilot init [name]                   # 從模板建立範例管道檔案
taskpilot init --template=ci-cd         # 指定模板類型

# 查看可用模板
taskpilot templates                     # 列出所有內建模板

# 版本資訊
taskpilot version                       # 顯示 TaskPilot 版本號
```

### YAML 設定完整參考

```yaml
# ===== 管道元資訊 =====
name: my-pipeline                       # 管道名稱（必填）
version: "1.0"                          # 管道版本（選填）
description: "我的第一個 TaskPilot 管道"  # 管道描述（選填）

# ===== 全域變數 =====
variables:
  project_dir: /tmp/project             # 字串變數
  build_type: release                   # 建置類型
  max_retries: 3                        # 數值變數
  debug: true                           # 布林變數

# ===== 全域設定 =====
on_error: continue                      # 錯誤策略：stop | continue | skip
max_parallel: 4                         # 最大平行數（預設：無限制）
timeout: 600                            # 全域逾時時間（秒）
env:                                    # 全域環境變數
  NODE_ENV: production
  LANG: en_US.UTF-8

# ===== 步驟定義 =====
steps:
  # --- 基礎步驟 ---
  - name: setup
    command: mkdir -p {{project_dir}}
    description: "建立專案目錄"

  # --- 帶依賴的步驟 ---
  - name: clone
    command: git clone https://github.com/example/repo {{project_dir}}
    depends_on: [setup]
    retry: 3                            # 失敗重試次數
    timeout: 120                        # 單步逾時（秒）

  # --- 帶條件的步驟 ---
  - name: build
    command: cd {{project_dir}} && npm run build:{{build_type}}
    depends_on: [clone]
    condition: "{{install_result}}" == "success"

  # --- 平行步驟 ---
  - name: test
    command: cd {{project_dir}} && npm test
    depends_on: [install]
    parallel: true                      # 標記為可平行

  # --- 帶環境變數的步驟 ---
  - name: deploy
    command: ./deploy.sh
    depends_on: [build, test]
    env:
      DEPLOY_ENV: staging
      API_KEY: "{{api_key}}"

  # --- 帶工作目錄的步驟 ---
  - name: lint
    command: npm run lint
    workdir: "{{project_dir}}"
    depends_on: [setup]
```

### 條件運算式語法

TaskPilot 支援以下條件運算式：

```yaml
steps:
  # 等值判斷
  - name: deploy-prod
    command: ./deploy.sh production
    condition: "{{env}}" == "production"

  # 不等判斷
  - name: deploy-staging
    command: ./deploy.sh staging
    condition: "{{env}}" != "production"

  # 變數存在性檢查
  - name: optional-step
    command: echo "feature flag enabled"
    condition: "exists {{feature_flag}}"

  # 組合條件（使用 && 和 ||）
  - name: full-deploy
    command: ./deploy.sh --full
    condition: "{{env}}" == "production" && "{{test_result}}" == "passed"
```

### 變數系統詳解

```yaml
name: variable-demo
variables:
  # 全域變數：在所有步驟中可用
  app_name: my-app
  version: "2.0"

steps:
  - name: set-version
    command: echo "Building {{app_name}} v{{version}}"

  - name: build
    command: |
      cd /tmp/{{app_name}}
      make build VERSION={{version}}
    depends_on: [set-version]

  - name: deploy
    # 步驟輸出會自動註冊為變數，可供後續步驟引用
    command: |
      VERSION=$(cat /tmp/{{app_name}}/version.txt)
      echo "Deploying version $VERSION"
    depends_on: [build]
```

**命令列覆蓋變數：**

```bash
taskpilot run pipeline.yaml --var app_name=prod-app --var version=3.0
```

### 錯誤策略詳解

```yaml
name: error-strategy-demo

# stop —— 遇錯即停（預設行為）
# 任何步驟失敗後，立即終止整個管道
on_error: stop

# continue —— 繼續執行
# 步驟失敗後標記為 FAILED，但繼續執行後續步驟
on_error: continue

# skip —— 跳過失敗依賴
# 如果某步驟依賴的步驟失敗了，自動跳過該步驟
on_error: skip
```

### 重試與逾時

```yaml
steps:
  - name: fetch-data
    command: curl -s https://api.example.com/data
    retry: 5                            # 最多重試 5 次
    retry_delay: 2                      # 初始重試延遲 2 秒（指數退避）
    timeout: 30                         # 超過 30 秒自動終止

  - name: long-running-task
    command: ./heavy-computation.sh
    timeout: 3600                       # 1 小時逾時
    retry: 0                            # 不重試
```

### JSON 設定格式

除了 YAML，TaskPilot 同樣支援 JSON 格式：

```json
{
  "name": "json-pipeline",
  "variables": {
    "project_dir": "/tmp/project"
  },
  "steps": [
    {
      "name": "setup",
      "command": "mkdir -p {{project_dir}}"
    },
    {
      "name": "build",
      "command": "cd {{project_dir}} && make",
      "depends_on": ["setup"],
      "retry": 3,
      "timeout": 300
    }
  ]
}
```

### 報告匯出

```bash
# JSON 格式報告
taskpilot run pipeline.yaml --report json > report.json

# Markdown 格式報告
taskpilot run pipeline.yaml --report markdown > report.md

# 指定輸出檔案
taskpilot run pipeline.yaml --report json --output ./reports/latest.json
```

---

## 💡 設計思路與迭代規劃

### 設計哲學

TaskPilot 的核心理念可以概括為三個詞：**輕量、直觀、可靠**。

1. **輕量優先** —— 拒絕依賴地獄。很多任務編排工具動輒依賴幾十個第三方套件，安裝過程就是一場噩夢。TaskPilot 從第一天起就堅持零外部依賴，自研了輕量級 YAML 解析器，確保 `pip install` 一條命令就能搞定。

2. **設定即程式碼** —— YAML/JSON 設定檔就是你的「任務程式碼」。它應該像寫文件一樣自然，而不是像寫程式一樣複雜。`{{var}}` 模板語法簡單直觀，學習成本幾乎為零。

3. **漸進增強** —— 簡單任務簡單配，複雜任務有支撐。一個兩步串聯的流水線和一個包含條件分支、平行執行、重試機制的複雜流程，使用的是同一套設定體系。

### 架構概覽

```
┌─────────────────────────────────────────────────────┐
│                    CLI 入口層                        │
│         (argparse 命令列參數解析)                     │
├─────────────────────────────────────────────────────┤
│                  設定解析層                          │
│    (YAML/JSON 解析 → 變數注入 → 語法校驗)            │
├─────────────────────────────────────────────────────┤
│                  DAG 調度層                          │
│  (依賴圖建構 → 拓撲排序 → 循環偵測 → 平行調度)       │
├─────────────────────────────────────────────────────┤
│                  執行引擎層                          │
│  (命令執行 → 逾時控制 → 重試機制 → 錯誤處理)         │
├─────────────────────────────────────────────────────┤
│                  報告輸出層                          │
│  (表格摘要 → 甘特圖 → JSON/Markdown 匯出)           │
└─────────────────────────────────────────────────────┘
```

### 迭代規劃

| 階段 | 版本 | 計劃功能 |
|:---|:---|:---|
| 🟢 **已完成** | v1.0 | DAG 編排、平行執行、條件分支、變數系統、重試/逾時、報告輸出 |
| 🟡 **進行中** | v1.1 | 步驟輸出擷取與變數註冊、`workdir` 支援、更豐富的條件運算式 |
| 🔵 **規劃中** | v1.2 | 管道巢狀引用（`include`）、內建函式（`timestamp()`、`env()`）、SSH 遠端執行 |
| ⚪ **遠期** | v2.0 | Web Dashboard、管道模板市集、外掛系統、分散式執行 |

---

## 📦 打包與部署指南

### 本地開發安裝

```bash
# 複製倉庫
git clone https://github.com/your-username/taskpilot.git
cd taskpilot

# 以開發模式安裝（可編輯模式）
pip install -e .

# 驗證安裝
taskpilot version
```

### 建構發布包

```bash
# 安裝建構工具
pip install build

# 建構 sdist 和 wheel
python -m build

# 建構產物位於 dist/ 目錄
ls dist/
# taskpilot-1.0.0.tar.gz
# taskpilot-1.0.0-py3-none-any.whl
```

### 發布到 PyPI

```bash
# 安裝 Twine
pip install twine

# 檢查包內容
twine check dist/*

# 上傳到 PyPI（測試環境）
twine upload --repository testpypi dist/*

# 上傳到 PyPI（正式環境）
twine upload dist/*
```

### 相容環境

| 環境 | 最低版本 | 建議版本 |
|:---|:---|:---|
| Python | 3.8 | 3.10+ |
| pip | 19.0 | 最新版 |
| 作業系統 | — | Linux (Ubuntu 20.04+) / macOS 12+ / Windows 10+ |

### 注意事項

- ⚠️ TaskPilot 使用自研 YAML 解析器，支援 YAML 1.1 核心子集。如果遇到複雜的 YAML 特性（如錨點引用、多文件流），建議使用 JSON 格式作為替代。
- ⚠️ Windows 使用者請注意：命令中的路徑分隔符應使用正斜線 `/` 或雙反斜線 `\\`。
- ⚠️ 平行執行依賴 `ThreadPoolExecutor`，在 Windows 上可能受到全域直譯器鎖（GIL）的限制，對於 CPU 密集型任務建議降低 `max_parallel` 值。

---

## 🤝 貢獻指南

我們歡迎並感謝每一位貢獻者！無論是提交 Bug、改進文件，還是貢獻新功能，你的參與都讓 TaskPilot 變得更好。

### 貢獻流程

1. **Fork** 本倉庫到你的 GitHub 帳號
2. **Clone** 你的 Fork 到本地
3. **建立分支**：`git checkout -b feature/your-feature-name`
4. **開發與測試**：編寫程式碼並確保所有測試通過
5. **提交程式碼**：`git commit -m "feat: 新增你的功能描述"`
6. **推送分支**：`git push origin feature/your-feature-name`
7. **提交 PR**：在 GitHub 上建立 Pull Request

### 提交規範

我們遵循 [Conventional Commits](https://www.conventionalcommits.org/) 規範：

```
feat: 新功能
fix: 修復 Bug
docs: 文件更新
style: 程式碼格式調整
refactor: 程式碼重構
test: 測試相關
chore: 建構/工具鏈相關
```

### 程式碼風格

- 遵循 **PEP 8** 編碼規範
- 使用 **4 空格縮排**
- 函式和類別需要有清晰的 **docstring**
- 變數命名使用 **snake_case**，類別名稱使用 **PascalCase**
- 保持程式碼簡潔，單個函式不超過 **50 行**

### 問題回饋

如果你發現了 Bug 或有功能建議，請透過 [GitHub Issues](https://github.com/your-username/taskpilot/issues) 提交。提交 Issue 時請附上：

- **問題描述**：清晰描述你遇到的問題
- **重現步驟**：如何一步步重現該問題
- **環境資訊**：作業系統、Python 版本、TaskPilot 版本
- **期望行為**：你認為正確的表現應該是什麼

---

## 📄 開源協議說明

TaskPilot 採用 **MIT License** 開源。

```
MIT License

Copyright (c) 2024 TaskPilot Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

這意味著你可以：
- ✅ **自由使用** —— 個人專案、商業專案均可
- ✅ **自由修改** —— 根據需求定制功能
- ✅ **自由分發** —— 隨你的專案一起發布
- ✅ **商業使用** —— 無需支付任何費用

唯一的「要求」是保留原始的著作權聲明和 MIT 協議文字。

---

> 📌 **回到頂部**：[简体中文](#简体中文) | [繁體中文](#繁體中文) | [English](#english)

---
---

<a id="english"></a>

# 🇬🇧 English

## Table of Contents

- [🎉 Introduction](#-introduction)
- [✨ Core Features](#-core-features)
- [🚀 Quick Start](#-quick-start)
- [📖 Detailed Usage Guide](#-detailed-usage-guide)
- [💡 Design Philosophy & Roadmap](#-design-philosophy--roadmap)
- [📦 Packaging & Deployment Guide](#-packaging--deployment-guide)
- [🤝 Contributing Guide](#-contributing-guide)
- [📄 License](#-license)

---

## 🎉 Introduction

**TaskPilot** is a lightweight terminal task orchestration engine CLI tool, designed for developers' everyday automation scenarios. Whether it's CI/CD pipelines, local development environment setup, batch data processing, or multi-step deployment workflows, TaskPilot helps you orchestrate complex tasks with a clean YAML/JSON configuration file.

### Why TaskPilot?

- **Zero External Dependencies** -- Built entirely on the Python standard library with a custom lightweight YAML parser. Install and run, no environment headaches.
- **Rapid Onboarding** -- Intuitive YAML configuration. Get a full pipeline up and running in 5 minutes.
- **Full-Featured** -- DAG scheduling, parallel execution, conditional branching, variable passing, retry mechanisms, timeout control -- everything you need, nothing you don't.
- **Visual Results** -- Unicode table summaries, Gantt chart timelines, and JSON/Markdown report exports.
- **Cross-Platform** -- Full support for Linux, macOS, and Windows. Write once, run anywhere.

> 💡 **In a nutshell**: TaskPilot is like an "autopilot for your terminal tasks" -- tell it what to do, and it handles execution order, parallelization strategy, and error handling automatically.

---

## ✨ Core Features

| Feature | Description |
|:---|:---|
| 🔀 **DAG Task Orchestration** | Auto-builds dependency graphs, topological sort execution, built-in circular dependency detection |
| ⚡ **Parallel Execution** | Based on `ThreadPoolExecutor`, with `max_parallel` global concurrency control |
| 🔀 **Conditional Branching** | Supports `{{var}} == "value"`, `{{var}} != "value"`, `exists {{var}}` and more |
| 🔄 **Variable Passing** | `{{var}}` template syntax with global variables, CLI overrides, and inter-step result passing |
| 🔁 **Retry Mechanism** | Configurable retry count with built-in exponential backoff |
| ⏱️ **Timeout Control** | Per-step timeout settings to prevent tasks from hanging |
| 🛡️ **Error Strategies** | `stop` (fail-fast), `continue` (best-effort), `skip` (skip failed dependencies) |
| 📦 **Zero Dependencies** | Custom lightweight YAML parser, Python standard library only |
| 📊 **Report Output** | Unicode table summaries, Gantt chart timelines, JSON/Markdown exports |

---

## 🚀 Quick Start

### Prerequisites

- **Python** >= 3.8 (3.9+ recommended)
- **Operating System**: Linux / macOS / Windows
- **Other Dependencies**: None (zero external dependencies)

### Installation

```bash
# Install via pip (recommended)
pip install taskpilot

# Or run directly as a module
python -m taskpilot.cli
```

> ⚠️ **Note**: TaskPilot is built entirely on the Python standard library. No third-party packages are required. Just make sure your Python version is 3.8 or above.

### 30-Second Tour

```bash
# 1. Create a sample pipeline
taskpilot init my-pipeline

# 2. Check the generated config
cat my-pipeline.yaml

# 3. Run the pipeline
taskpilot run my-pipeline.yaml

# 4. View the execution summary
# TaskPilot outputs a Unicode table summary and Gantt chart timeline in your terminal
```

### Your First Pipeline

Create `pipeline.yaml`:

```yaml
name: hello-taskpilot
variables:
  greeting: Hello
  target: World
steps:
  - name: say-hello
    command: echo "{{greeting}}, {{target}}!"
  - name: show-date
    command: date
    depends_on: [say-hello]
  - name: list-files
    command: ls -la
    parallel: true
```

Run it:

```bash
taskpilot run pipeline.yaml
```

Sample output:

```
╔══════════════════════════════════════════════════════════╗
║  TaskPilot - Pipeline Execution Summary                  ║
╠══════════════════════════════════════════════════════════╣
║  Pipeline: hello-taskpilot                               ║
║  Status: ✅ SUCCESS                                      ║
║  Total Steps: 3 / 3 passed                              ║
║  Duration: 1.23s                                        ║
╚══════════════════════════════════════════════════════════╝

┌─────────────┬──────────┬──────────┬─────────┐
│ Step        │ Status   │ Duration │ Retries │
├─────────────┼──────────┼──────────┼─────────┤
│ say-hello   │ ✅ PASS  │ 0.03s    │ 0       │
│ show-date   │ ✅ PASS  │ 0.05s    │ 0       │
│ list-files  │ ✅ PASS  │ 0.12s    │ 0       │
└─────────────┴──────────┴──────────┴─────────┘

Timeline (Gantt):
  say-hello   [0.00s ━━━━━━━━ 0.03s]
  show-date   [0.03s ━━━━━━━━ 0.08s]
  list-files  [0.00s ━━━━━━━━ 0.12s]
```

---

## 📖 Detailed Usage Guide

### CLI Commands

```bash
# Execute a pipeline
taskpilot run <file>                    # Run a YAML/JSON pipeline config
taskpilot run <file> --var key=value    # Override global variables
taskpilot run <file> --dry-run          # Dry-run mode (no actual execution)
taskpilot run <file> --report json      # Output JSON format report
taskpilot run <file> --report markdown  # Output Markdown format report

# Validate pipeline config
taskpilot validate <file>               # Check config syntax and logic

# Initialize a sample pipeline
taskpilot init [name]                   # Create a sample pipeline from a template
taskpilot init --template=ci-cd         # Specify a template type

# List available templates
taskpilot templates                     # List all built-in templates

# Version info
taskpilot version                       # Show TaskPilot version
```

### Full YAML Configuration Reference

```yaml
# ===== Pipeline Metadata =====
name: my-pipeline                       # Pipeline name (required)
version: "1.0"                          # Pipeline version (optional)
description: "My first TaskPilot pipeline"  # Pipeline description (optional)

# ===== Global Variables =====
variables:
  project_dir: /tmp/project             # String variable
  build_type: release                   # Build type
  max_retries: 3                        # Numeric variable
  debug: true                           # Boolean variable

# ===== Global Settings =====
on_error: continue                      # Error strategy: stop | continue | skip
max_parallel: 4                         # Max parallel tasks (default: unlimited)
timeout: 600                            # Global timeout (seconds)
env:                                    # Global environment variables
  NODE_ENV: production
  LANG: en_US.UTF-8

# ===== Step Definitions =====
steps:
  # --- Basic Step ---
  - name: setup
    command: mkdir -p {{project_dir}}
    description: "Create project directory"

  # --- Step with Dependencies ---
  - name: clone
    command: git clone https://github.com/example/repo {{project_dir}}
    depends_on: [setup]
    retry: 3                            # Retry count on failure
    timeout: 120                        # Per-step timeout (seconds)

  # --- Step with Condition ---
  - name: build
    command: cd {{project_dir}} && npm run build:{{build_type}}
    depends_on: [clone]
    condition: "{{install_result}}" == "success"

  # --- Parallel Step ---
  - name: test
    command: cd {{project_dir}} && npm test
    depends_on: [install]
    parallel: true                      # Mark as parallelizable

  # --- Step with Environment Variables ---
  - name: deploy
    command: ./deploy.sh
    depends_on: [build, test]
    env:
      DEPLOY_ENV: staging
      API_KEY: "{{api_key}}"

  # --- Step with Working Directory ---
  - name: lint
    command: npm run lint
    workdir: "{{project_dir}}"
    depends_on: [setup]
```

### Conditional Expression Syntax

TaskPilot supports the following conditional expressions:

```yaml
steps:
  # Equality check
  - name: deploy-prod
    command: ./deploy.sh production
    condition: "{{env}}" == "production"

  # Inequality check
  - name: deploy-staging
    command: ./deploy.sh staging
    condition: "{{env}}" != "production"

  # Variable existence check
  - name: optional-step
    command: echo "feature flag enabled"
    condition: "exists {{feature_flag}}"

  # Combined conditions (using && and ||)
  - name: full-deploy
    command: ./deploy.sh --full
    condition: "{{env}}" == "production" && "{{test_result}}" == "passed"
```

### Variable System Deep Dive

```yaml
name: variable-demo
variables:
  # Global variables: available in all steps
  app_name: my-app
  version: "2.0"

steps:
  - name: set-version
    command: echo "Building {{app_name}} v{{version}}"

  - name: build
    command: |
      cd /tmp/{{app_name}}
      make build VERSION={{version}}
    depends_on: [set-version]

  - name: deploy
    # Step outputs are automatically registered as variables
    # and can be referenced by subsequent steps
    command: |
      VERSION=$(cat /tmp/{{app_name}}/version.txt)
      echo "Deploying version $VERSION"
    depends_on: [build]
```

**CLI Variable Overrides:**

```bash
taskpilot run pipeline.yaml --var app_name=prod-app --var version=3.0
```

### Error Strategies Explained

```yaml
name: error-strategy-demo

# stop -- Fail-fast (default behavior)
# Immediately terminates the entire pipeline when any step fails
on_error: stop

# continue -- Best-effort execution
# Marks the failed step as FAILED but continues executing subsequent steps
on_error: continue

# skip -- Skip failed dependencies
# Automatically skips steps whose dependencies have failed
on_error: skip
```

### Retry & Timeout

```yaml
steps:
  - name: fetch-data
    command: curl -s https://api.example.com/data
    retry: 5                            # Max 5 retries
    retry_delay: 2                      # Initial retry delay of 2s (exponential backoff)
    timeout: 30                         # Auto-terminate after 30s

  - name: long-running-task
    command: ./heavy-computation.sh
    timeout: 3600                       # 1-hour timeout
    retry: 0                            # No retries
```

### JSON Configuration Format

In addition to YAML, TaskPilot fully supports JSON format:

```json
{
  "name": "json-pipeline",
  "variables": {
    "project_dir": "/tmp/project"
  },
  "steps": [
    {
      "name": "setup",
      "command": "mkdir -p {{project_dir}}"
    },
    {
      "name": "build",
      "command": "cd {{project_dir}} && make",
      "depends_on": ["setup"],
      "retry": 3,
      "timeout": 300
    }
  ]
}
```

### Report Export

```bash
# JSON format report
taskpilot run pipeline.yaml --report json > report.json

# Markdown format report
taskpilot run pipeline.yaml --report markdown > report.md

# Specify output file
taskpilot run pipeline.yaml --report json --output ./reports/latest.json
```

---

## 💡 Design Philosophy & Roadmap

### Design Philosophy

TaskPilot's core principles can be summed up in three words: **Lightweight, Intuitive, Reliable**.

1. **Lightweight First** -- No dependency hell. Many task orchestration tools pull in dozens of third-party packages, turning installation into a nightmare. From day one, TaskPilot has been committed to zero external dependencies, shipping its own lightweight YAML parser so that `pip install` is all you need.

2. **Configuration as Code** -- Your YAML/JSON config file *is* your "task code." It should feel as natural as writing documentation, not as complex as writing a program. The `{{var}}` template syntax is simple and intuitive, with near-zero learning curve.

3. **Progressive Enhancement** -- Simple tasks get simple configs; complex tasks get full support. A two-step sequential pipeline and a complex workflow with conditional branching, parallel execution, and retry mechanisms all use the same configuration system.

### Architecture Overview

```
┌─────────────────────────────────────────────────────┐
│                    CLI Entry Layer                    │
│         (argparse command-line argument parsing)      │
├─────────────────────────────────────────────────────┤
│                 Config Parsing Layer                  │
│    (YAML/JSON parsing → Variable injection → Validation) │
├─────────────────────────────────────────────────────┤
│                  DAG Scheduling Layer                 │
│  (Dependency graph → Topological sort → Cycle detection → Parallel dispatch) │
├─────────────────────────────────────────────────────┤
│                 Execution Engine Layer                │
│  (Command execution → Timeout control → Retry → Error handling) │
├─────────────────────────────────────────────────────┤
│                  Report Output Layer                  │
│  (Table summary → Gantt chart → JSON/Markdown export) │
└─────────────────────────────────────────────────────┘
```

### Roadmap

| Phase | Version | Planned Features |
|:---|:---|:---|
| 🟢 **Done** | v1.0 | DAG orchestration, parallel execution, conditional branching, variable system, retry/timeout, report output |
| 🟡 **In Progress** | v1.1 | Step output capture & variable registration, `workdir` support, richer conditional expressions |
| 🔵 **Planned** | v1.2 | Pipeline nesting (`include`), built-in functions (`timestamp()`, `env()`), SSH remote execution |
| ⚪ **Long-term** | v2.0 | Web Dashboard, pipeline template marketplace, plugin system, distributed execution |

---

## 📦 Packaging & Deployment Guide

### Local Development Setup

```bash
# Clone the repository
git clone https://github.com/your-username/taskpilot.git
cd taskpilot

# Install in editable mode
pip install -e .

# Verify installation
taskpilot version
```

### Building Release Packages

```bash
# Install build tools
pip install build

# Build sdist and wheel
python -m build

# Build artifacts are in the dist/ directory
ls dist/
# taskpilot-1.0.0.tar.gz
# taskpilot-1.0.0-py3-none-any.whl
```

### Publishing to PyPI

```bash
# Install Twine
pip install twine

# Check package contents
twine check dist/*

# Upload to PyPI (test environment)
twine upload --repository testpypi dist/*

# Upload to PyPI (production)
twine upload dist/*
```

### Compatible Environments

| Environment | Minimum Version | Recommended Version |
|:---|:---|:---|
| Python | 3.8 | 3.10+ |
| pip | 19.0 | Latest |
| Operating System | -- | Linux (Ubuntu 20.04+) / macOS 12+ / Windows 10+ |

### Important Notes

- ⚠️ TaskPilot uses a custom YAML parser that supports the YAML 1.1 core subset. For advanced YAML features (such as anchor references or multi-document streams), consider using JSON format as an alternative.
- ⚠️ Windows users: use forward slashes `/` or double backslashes `\\` for path separators in commands.
- ⚠️ Parallel execution relies on `ThreadPoolExecutor`, which may be limited by the Global Interpreter Lock (GIL) on Windows. For CPU-intensive tasks, consider reducing the `max_parallel` value.

---

## 🤝 Contributing Guide

We welcome and appreciate every contributor! Whether you're reporting a bug, improving documentation, or contributing a new feature, your involvement makes TaskPilot better.

### How to Contribute

1. **Fork** this repository to your GitHub account
2. **Clone** your fork locally
3. **Create a branch**: `git checkout -b feature/your-feature-name`
4. **Develop & Test**: Write code and ensure all tests pass
5. **Commit**: `git commit -m "feat: add your feature description"`
6. **Push**: `git push origin feature/your-feature-name`
7. **Open a PR**: Create a Pull Request on GitHub

### Commit Convention

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

```
feat: New feature
fix: Bug fix
docs: Documentation update
style: Code formatting
refactor: Code refactoring
test: Test-related
chore: Build/toolchain
```

### Code Style

- Follow **PEP 8** coding standards
- Use **4-space indentation**
- Functions and classes must have clear **docstrings**
- Variable names use **snake_case**, class names use **PascalCase**
- Keep code concise -- single functions should not exceed **50 lines**

### Reporting Issues

If you find a bug or have a feature request, please submit it via [GitHub Issues](https://github.com/your-username/taskpilot/issues). When filing an issue, please include:

- **Description**: A clear description of the problem
- **Steps to Reproduce**: How to reproduce the issue step by step
- **Environment**: OS, Python version, TaskPilot version
- **Expected Behavior**: What you expected to happen

---

## 📄 License

TaskPilot is released under the **MIT License**.

```
MIT License

Copyright (c) 2024 TaskPilot Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

This means you are free to:
- ✅ **Use** -- Personal and commercial projects alike
- ✅ **Modify** -- Customize functionality to suit your needs
- ✅ **Distribute** -- Ship it alongside your own projects
- ✅ **Commercial Use** -- No fees whatsoever

The only "requirement" is to preserve the original copyright notice and the MIT license text.

---

> 📌 **Back to top**: [简体中文](#简体中文) | [繁體中文](#繁體中文) | [English](#english)
