"""
TaskPilot CLI入口模块

提供命令行接口，支持管道执行、配置校验、模板初始化等功能。
"""

import argparse
import sys
import os
from typing import List, Optional

from . import __version__
from .parser import PipelineParser
from .engine import TaskEngine
from .reporter import Reporter
from .templates import get_template, list_templates, get_template_names


def create_parser() -> argparse.ArgumentParser:
    """创建CLI参数解析器。

    Returns:
        配置好的ArgumentParser实例
    """
    parser = argparse.ArgumentParser(
        prog="taskpilot",
        description="TaskPilot - Lightweight Task Orchestration Engine\n\n"
        "A YAML/JSON-driven task orchestration engine with support for\n"
        "conditional branching, parallel execution, variable passing,\n"
        "and execution timeline visualization.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  taskpilot run pipeline.yaml              Execute a pipeline\n"
            "  taskpilot run pipeline.yaml -v           Execute with verbose output\n"
            "  taskpilot run pipeline.yaml --dry-run    Show execution plan\n"
            "  taskpilot run pipeline.yaml --var key=val  Override variables\n"
            "  taskpilot validate pipeline.yaml         Validate pipeline config\n"
            "  taskpilot init my-pipeline               Create example pipeline\n"
            "  taskpilot init --template ci-cd          Create CI/CD pipeline\n"
            "  taskpilot templates                      List available templates\n"
            "  taskpilot version                        Show version info\n"
        ),
    )

    parser.add_argument(
        "-V", "--version",
        action="version",
        version=f"TaskPilot {__version__}",
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # run 命令
    run_parser = subparsers.add_parser(
        "run",
        help="Execute a pipeline",
        description="Execute a task pipeline from a YAML or JSON configuration file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    run_parser.add_argument(
        "file",
        help="Path to the pipeline YAML/JSON file",
    )
    run_parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        default=False,
        help="Enable verbose output (show command output)",
    )
    run_parser.add_argument(
        "--var",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Override pipeline variable (can be used multiple times)",
    )
    run_parser.add_argument(
        "--dry-run",
        action="store_true",
        default=False,
        help="Show execution plan without running commands",
    )
    run_parser.add_argument(
        "--steps",
        metavar="STEP1,STEP2",
        help="Run only specific steps (comma-separated, includes dependencies)",
    )
    run_parser.add_argument(
        "--report",
        choices=["summary", "timeline", "json", "markdown", "none"],
        default="summary",
        help="Report format (default: summary)",
    )
    run_parser.add_argument(
        "--report-output",
        metavar="FILE",
        help="Output file path for json/markdown reports",
    )

    # validate 命令
    val_parser = subparsers.add_parser(
        "validate",
        help="Validate pipeline configuration",
        description="Validate a pipeline configuration file without executing it.",
    )
    val_parser.add_argument(
        "file",
        help="Path to the pipeline YAML/JSON file",
    )

    # init 命令
    init_parser = subparsers.add_parser(
        "init",
        help="Create an example pipeline file",
        description="Create an example pipeline file from a built-in template.",
    )
    init_parser.add_argument(
        "name",
        nargs="?",
        default="example",
        help="Name for the pipeline file (default: example)",
    )
    init_parser.add_argument(
        "--template",
        choices=get_template_names(),
        default="basic",
        help="Template to use (default: basic)",
    )
    init_parser.add_argument(
        "-f", "--force",
        action="store_true",
        default=False,
        help="Overwrite existing file",
    )

    # templates 命令
    subparsers.add_parser(
        "templates",
        help="List available pipeline templates",
        description="List all available built-in pipeline templates.",
    )

    # version 命令
    subparsers.add_parser(
        "version",
        help="Show version information",
        description="Show TaskPilot version information.",
    )

    return parser


def parse_variables(var_list: List[str]) -> dict:
    """解析命令行变量参数。

    将 ['key1=value1', 'key2=value2'] 格式的列表解析为字典。

    Args:
        var_list: 变量参数列表

    Returns:
        变量字典

    Raises:
        ValueError: 当变量格式不正确时
    """
    variables: dict = {}
    for item in var_list:
        if "=" not in item:
            raise ValueError(
                f"Invalid variable format: '{item}'. Expected 'KEY=VALUE'."
            )
        key, value = item.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            raise ValueError(f"Variable name cannot be empty: '{item}'")
        variables[key] = value
    return variables


def cmd_run(args: argparse.Namespace) -> int:
    """执行管道命令。

    Args:
        args: 命令行参数

    Returns:
        退出码（0表示成功，1表示失败）
    """
    # 检查文件是否存在
    if not os.path.isfile(args.file):
        print(f"Error: File not found: '{args.file}'", file=sys.stderr)
        return 1

    # 解析变量覆盖
    try:
        override_vars = parse_variables(args.var)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    # 解析管道配置
    parser = PipelineParser()
    try:
        pipeline = parser.parse_file(args.file)
    except (ValueError, FileNotFoundError) as exc:
        print(f"Error: Failed to parse pipeline: {exc}", file=sys.stderr)
        return 1

    # 解析指定步骤
    only_steps: Optional[List[str]] = None
    if args.steps:
        only_steps = [s.strip() for s in args.steps.split(",")]

    # 创建引擎并执行
    engine = TaskEngine(pipeline, verbose=args.verbose)
    results = engine.execute(
        override_vars=override_vars,
        only_steps=only_steps,
        dry_run=args.dry_run,
    )

    # 生成报告
    if args.dry_run:
        return 0

    if args.report != "none" and results:
        reporter = Reporter(results, pipeline)

        if args.report == "summary":
            reporter.print_summary()
        elif args.report == "timeline":
            reporter.print_timeline()
            reporter.print_summary()
        elif args.report == "json":
            output_path = args.report_output or "report.json"
            reporter.export_json(output_path)
            print(f"  JSON report saved to: {output_path}")
        elif args.report == "markdown":
            output_path = args.report_output or "report.md"
            reporter.export_markdown(output_path)
            print(f"  Markdown report saved to: {output_path}")

    # 返回退出码
    if results:
        has_failure = any(r.status in ("failed", "timeout") for r in results)
        return 1 if has_failure else 0
    return 1


def cmd_validate(args: argparse.Namespace) -> int:
    """校验管道配置命令。

    Args:
        args: 命令行参数

    Returns:
        退出码（0表示校验通过，1表示校验失败）
    """
    if not os.path.isfile(args.file):
        print(f"Error: File not found: '{args.file}'", file=sys.stderr)
        return 1

    parser = PipelineParser()
    try:
        pipeline = parser.parse_file(args.file)
    except ValueError as exc:
        print(f"Validation failed:\n  {exc}", file=sys.stderr)
        return 1

    # 使用引擎进行完整校验
    engine = TaskEngine(pipeline)
    errors = engine.validate()

    if errors:
        print(f"Validation failed with {len(errors)} error(s):")
        for error in errors:
            print(f"  - {error}")
        return 1
    else:
        print(f"Pipeline '{pipeline.name}' is valid.")
        print(f"  Steps: {len(pipeline.steps)}")
        print(f"  Variables: {len(pipeline.variables)}")
        print(f"  Error handling: {pipeline.on_error}")
        print(f"  Max parallel: {pipeline.max_parallel}")
        return 0


def cmd_init(args: argparse.Namespace) -> int:
    """初始化示例管道命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    # 确定输出文件名
    filename = args.name
    if not filename.endswith((".yaml", ".yml", ".json")):
        filename = f"{filename}.yaml"

    # 检查文件是否已存在
    if os.path.isfile(filename) and not args.force:
        print(
            f"Error: File '{filename}' already exists. "
            f"Use --force to overwrite.",
            file=sys.stderr,
        )
        return 1

    # 获取模板内容
    try:
        template = get_template(args.template)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    # 写入文件
    with open(filename, "w", encoding="utf-8") as f:
        f.write(template["content"])

    print(f"Created pipeline file: {filename}")
    print(f"  Template: {args.template}")
    print(f"  Description: {template['description']}")
    print(f"\nRun with: taskpilot run {filename}")
    return 0


def cmd_templates(args: argparse.Namespace) -> int:
    """列出可用模板命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    templates = list_templates()

    if not templates:
        print("No templates available.")
        return 0

    print("Available templates:\n")
    for tmpl in templates:
        print(f"  {tmpl['name']:<16} {tmpl['description']}")
    print(f"\nUsage: taskpilot init --template <name> [filename]")
    return 0


def cmd_version(args: argparse.Namespace) -> int:
    """显示版本信息命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    print(f"TaskPilot version {__version__}")
    print("A lightweight YAML/JSON-driven task orchestration engine.")
    print("Zero external dependencies - Python standard library only.")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    """CLI主入口函数。

    Args:
        argv: 命令行参数列表，如果为None则使用sys.argv

    Returns:
        退出码
    """
    parser = create_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        parser.print_help()
        return 0

    command_map = {
        "run": cmd_run,
        "validate": cmd_validate,
        "init": cmd_init,
        "templates": cmd_templates,
        "version": cmd_version,
    }

    handler = command_map.get(args.command)
    if handler is None:
        parser.print_help()
        return 1

    try:
        return handler(args)
    except KeyboardInterrupt:
        print("\nInterrupted by user.", file=sys.stderr)
        return 130
    except Exception as exc:
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
