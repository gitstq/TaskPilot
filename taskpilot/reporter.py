"""
TaskPilot 报告生成器模块

提供执行结果的多种格式输出，包括终端表格、时间线可视化、
JSON报告和Markdown报告。
"""

import json
from datetime import datetime
from typing import Any, Dict, List, Optional

from .engine import ExecutionResult, TaskPipeline


class Reporter:
    """执行报告生成器。

    支持多种输出格式：
    - 终端彩色表格摘要
    - 甘特图风格的时间线
    - JSON格式报告
    - Markdown格式报告
    - 执行统计信息

    Attributes:
        results: 所有步骤的执行结果列表
        pipeline: 对应的任务管道
    """

    # ANSI颜色码
    COLOR_RESET = "\033[0m"
    COLOR_RED = "\033[91m"
    COLOR_GREEN = "\033[92m"
    COLOR_YELLOW = "\033[93m"
    COLOR_BLUE = "\033[94m"
    COLOR_CYAN = "\033[96m"
    COLOR_BOLD = "\033[1m"
    COLOR_DIM = "\033[2m"

    # Unicode制表符
    TABLE_H = "\u2500"
    TABLE_V = "\u2502"
    TABLE_TL = "\u250c"
    TABLE_TR = "\u2510"
    TABLE_BL = "\u2514"
    TABLE_BR = "\u2518"
    TABLE_L = "\u251c"
    TABLE_R = "\u2524"
    TABLE_T = "\u252c"
    TABLE_B = "\u2534"
    TABLE_X = "\u253c"

    def __init__(self, results: List[ExecutionResult], pipeline: TaskPipeline) -> None:
        """初始化报告生成器。

        Args:
            results: 执行结果列表
            pipeline: 任务管道对象
        """
        self.results = results
        self.pipeline = pipeline

    def print_summary(self) -> None:
        """打印执行摘要表格。

        使用Unicode制表符绘制表格，包含步骤名、状态、耗时和重试次数列。
        状态使用ANSI颜色码高亮显示。
        """
        if not self.results:
            self._print("  No results to display.")
            return

        # 计算列宽
        name_width = max(len(r.step_name) for r in self.results)
        name_width = max(name_width, 12)  # 最小宽度

        status_width = 10
        duration_width = 10
        retry_width = 8

        total_width = (
            3 + name_width + 3 + status_width + 3 + duration_width + 3 + retry_width + 3
        )

        # 表头
        header = (
            f" {self._pad('Step', name_width)} "
            f"{self._pad('Status', status_width)} "
            f"{self._pad('Duration', duration_width)} "
            f"{self._pad('Retry', retry_width)} "
        )

        self._print(f"  {self.TABLE_TL}{self.TABLE_H * total_width}{self.TABLE_TR}")
        self._print(f"  {self.TABLE_V}{self.COLOR_BOLD}{header}{self.COLOR_RESET}{self.TABLE_V}")
        self._print(
            f"  {self.TABLE_L}"
            f"{self.TABLE_H * total_width}"
            f"{self.TABLE_R}"
        )

        # 数据行
        for result in self.results:
            status_str = self._format_status(result.status)
            duration_str = f"{result.duration:.3f}s"
            retry_str = str(result.retry_count) if result.retry_count > 0 else "-"

            row = (
                f" {self._pad(result.step_name, name_width)} "
                f"{self._pad(status_str, status_width)} "
                f"{self._pad(duration_str, duration_width)} "
                f"{self._pad(retry_str, retry_width)} "
            )
            self._print(f"  {self.TABLE_V}{row}{self.TABLE_V}")

        # 底线
        self._print(f"  {self.TABLE_BL}{self.TABLE_H * total_width}{self.TABLE_BR}")

        # 统计摘要
        stats = self.get_statistics()
        self._print("")
        self._print(
            f"  {self.COLOR_BOLD}Summary:{self.COLOR_RESET} "
            f"{stats['total']} steps | "
            f"{self.COLOR_GREEN}{stats['success']} passed{self.COLOR_RESET} | "
            f"{self.COLOR_RED}{stats['failed']} failed{self.COLOR_RESET} | "
            f"{self.COLOR_YELLOW}{stats['skipped']} skipped{self.COLOR_RESET} | "
            f"{self.COLOR_RED}{stats['timeout']} timeout{self.COLOR_RESET}"
        )
        self._print(
            f"  {self.COLOR_BOLD}Duration:{self.COLOR_RESET} "
            f"Total {stats['total_duration']:.3f}s | "
            f"Avg {stats['avg_duration']:.3f}s | "
            f"Slowest: {stats['slowest_step']} ({stats['slowest_duration']:.3f}s)"
        )

    def print_timeline(self) -> None:
        """打印执行时间线（甘特图风格）。

        每个步骤一行，使用字符绘制时间条，显示开始时间、结束时间和持续时间。
        并行执行的步骤会通过对齐显示。
        """
        if not self.results:
            self._print("  No results to display.")
            return

        # 找到时间范围
        all_times: List[datetime] = []
        for r in self.results:
            all_times.append(r.start_time)
            all_times.append(r.end_time)

        if not all_times:
            return

        min_time = min(all_times)
        max_time = max(all_times)
        total_span = (max_time - min_time).total_seconds()

        if total_span == 0:
            total_span = 1.0

        # 计算时间条宽度
        bar_width = 50
        name_width = max(len(r.step_name) for r in self.results)
        name_width = max(name_width, 12)

        self._print(f"  {self.COLOR_BOLD}Execution Timeline{self.COLOR_RESET}")
        self._print(
            f"  {self.TABLE_TL}"
            f"{self.TABLE_H * (name_width + 2)}"
            f"{self.TABLE_T}"
            f"{self.TABLE_H * (bar_width + 6)}"
            f"{self.TABLE_TR}"
        )
        self._print(
            f"  {self.TABLE_V} "
            f"{self._pad('Step', name_width)} "
            f"{self.TABLE_V} "
            f"{self._pad('Timeline', bar_width + 4)} "
            f"{self.TABLE_V}"
        )
        self._print(
            f"  {self.TABLE_L}"
            f"{self.TABLE_H * (name_width + 2)}"
            f"{self.TABLE_X}"
            f"{self.TABLE_H * (bar_width + 6)}"
            f"{self.TABLE_R}"
        )

        for result in self.results:
            # 计算时间条位置
            start_offset = (result.start_time - min_time).total_seconds()
            end_offset = (result.end_time - min_time).total_seconds()

            bar_start = int((start_offset / total_span) * bar_width)
            bar_end = int((end_offset / total_span) * bar_width)
            bar_end = max(bar_end, bar_start + 1)

            # 构建时间条
            bar = " " * bar_start
            bar_char = self._status_bar_char(result.status)
            bar += bar_char * (bar_end - bar_start)

            duration_str = f"{result.duration:.1f}s"

            timeline_str = f"{bar} {duration_str}"
            timeline_str = self._pad(timeline_str, bar_width + 4)

            # 状态颜色
            status_color = self._status_color(result.status)
            colored_name = f"{status_color}{result.step_name}{self.COLOR_RESET}"

            self._print(
                f"  {self.TABLE_V} "
                f"{self._pad(colored_name, name_width + len(status_color) + len(self.COLOR_RESET))} "
                f"{self.TABLE_V} {timeline_str} {self.TABLE_V}"
            )

        self._print(
            f"  {self.TABLE_BL}"
            f"{self.TABLE_H * (name_width + 2)}"
            f"{self.TABLE_B}"
            f"{self.TABLE_H * (bar_width + 6)}"
            f"{self.TABLE_BR}"
        )

        # 时间范围
        self._print(
            f"  {self._pad('', name_width + 3)}"
            f" {self.COLOR_DIM}{min_time.strftime('%H:%M:%S')}"
            f"{' ' * (bar_width - 16)}"
            f"{max_time.strftime('%H:%M:%S')}{self.COLOR_RESET}"
        )

    def export_json(self, filepath: str) -> None:
        """导出JSON格式报告。

        将执行结果和管道信息导出为结构化的JSON文件。

        Args:
            filepath: 输出文件路径
        """
        report: Dict[str, Any] = {
            "pipeline": {
                "name": self.pipeline.name,
                "total_steps": len(self.pipeline.steps),
                "on_error": self.pipeline.on_error,
                "max_parallel": self.pipeline.max_parallel,
                "variables": self.pipeline.variables,
            },
            "results": [r.to_dict() for r in self.results],
            "statistics": self.get_statistics(),
            "generated_at": datetime.now().isoformat(),
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

    def export_markdown(self, filepath: str) -> None:
        """导出Markdown格式报告。

        生成包含执行摘要表格、统计信息和详细结果的Markdown文档。

        Args:
            filepath: 输出文件路径
        """
        stats = self.get_statistics()
        lines: List[str] = []

        lines.append(f"# TaskPilot Report: {self.pipeline.name}")
        lines.append("")
        lines.append(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"**Pipeline:** {self.pipeline.name}")
        lines.append(f"**Error Strategy:** {self.pipeline.on_error}")
        lines.append(f"**Max Parallel:** {self.pipeline.max_parallel}")
        lines.append("")

        # 统计摘要
        lines.append("## Summary")
        lines.append("")
        lines.append(f"| Metric | Value |")
        lines.append(f"|--------|-------|")
        lines.append(f"| Total Steps | {stats['total']} |")
        lines.append(f"| Success | {stats['success']} |")
        lines.append(f"| Failed | {stats['failed']} |")
        lines.append(f"| Skipped | {stats['skipped']} |")
        lines.append(f"| Timeout | {stats['timeout']} |")
        lines.append(f"| Total Duration | {stats['total_duration']:.3f}s |")
        lines.append(f"| Average Duration | {stats['avg_duration']:.3f}s |")
        lines.append(f"| Slowest Step | {stats['slowest_step']} ({stats['slowest_duration']:.3f}s) |")
        lines.append(f"| Fastest Step | {stats['fastest_step']} ({stats['fastest_duration']:.3f}s) |")
        lines.append("")

        # 结果表格
        lines.append("## Results")
        lines.append("")
        lines.append("| Step | Status | Duration | Retry | Output |")
        lines.append("|------|--------|----------|-------|--------|")

        for result in self.results:
            status_emoji = {
                "success": ":white_check_mark:",
                "failed": ":x:",
                "skipped": ":skip:",
                "timeout": ":alarm_clock:",
            }.get(result.status, ":question:")

            output = result.output.replace("|", "\\|")[:50]
            if len(result.output) > 50:
                output += "..."

            error = ""
            if result.error and result.status in ("failed", "timeout"):
                error = result.error.replace("|", "\\|")[:30]
                if len(result.error) > 30:
                    error += "..."

            lines.append(
                f"| {result.step_name} | {status_emoji} {result.status} | "
                f"{result.duration:.3f}s | {result.retry_count} | "
                f"{output or error} |"
            )

        lines.append("")

        # 详细信息
        lines.append("## Details")
        lines.append("")

        for result in self.results:
            lines.append(f"### {result.step_name}")
            lines.append("")
            lines.append(f"- **Status:** {result.status}")
            lines.append(f"- **Duration:** {result.duration:.3f}s")
            lines.append(f"- **Started:** {result.start_time.isoformat()}")
            lines.append(f"- **Ended:** {result.end_time.isoformat()}")
            if result.retry_count > 0:
                lines.append(f"- **Retries:** {result.retry_count}")
            if result.output:
                lines.append(f"- **Output:**")
                lines.append(f"  ```")
                for line in result.output.split("\n")[:20]:
                    lines.append(f"  {line}")
                lines.append(f"  ```")
            if result.error and result.status in ("failed", "timeout"):
                lines.append(f"- **Error:**")
                lines.append(f"  ```")
                for line in result.error.split("\n")[:10]:
                    lines.append(f"  {line}")
                lines.append(f"  ```")
            lines.append("")

        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

    def get_statistics(self) -> Dict[str, Any]:
        """获取执行统计信息。

        Returns:
            包含以下统计信息的字典：
            - total: 总步骤数
            - success: 成功步骤数
            - failed: 失败步骤数
            - skipped: 跳过步骤数
            - timeout: 超时步骤数
            - total_duration: 总耗时（秒）
            - avg_duration: 平均耗时（秒）
            - slowest_step: 最慢步骤名
            - slowest_duration: 最慢步骤耗时
            - fastest_step: 最快步骤名
            - fastest_duration: 最快步骤耗时
            - success_rate: 成功率（百分比）
        """
        if not self.results:
            return {
                "total": 0,
                "success": 0,
                "failed": 0,
                "skipped": 0,
                "timeout": 0,
                "total_duration": 0.0,
                "avg_duration": 0.0,
                "slowest_step": "",
                "slowest_duration": 0.0,
                "fastest_step": "",
                "fastest_duration": 0.0,
                "success_rate": 0.0,
            }

        total = len(self.results)
        success = sum(1 for r in self.results if r.status == "success")
        failed = sum(1 for r in self.results if r.status == "failed")
        skipped = sum(1 for r in self.results if r.status == "skipped")
        timeout = sum(1 for r in self.results if r.status == "timeout")

        durations = [r.duration for r in self.results]
        total_duration = sum(durations)
        avg_duration = total_duration / total if total > 0 else 0.0

        # 计算全局时间范围
        all_start = [r.start_time for r in self.results]
        all_end = [r.end_time for r in self.results]
        pipeline_duration = (max(all_end) - min(all_start)).total_seconds()

        # 最慢和最快步骤（排除跳过的）
        completed = [r for r in self.results if r.status not in ("skipped",)]
        if completed:
            slowest = max(completed, key=lambda r: r.duration)
            fastest = min(completed, key=lambda r: r.duration)
        else:
            slowest = self.results[0]
            fastest = self.results[0]

        success_rate = (success / total * 100) if total > 0 else 0.0

        return {
            "total": total,
            "success": success,
            "failed": failed,
            "skipped": skipped,
            "timeout": timeout,
            "total_duration": pipeline_duration,
            "avg_duration": avg_duration,
            "slowest_step": slowest.step_name,
            "slowest_duration": slowest.duration,
            "fastest_step": fastest.step_name,
            "fastest_duration": fastest.duration,
            "success_rate": round(success_rate, 1),
        }

    def _print(self, message: str) -> None:
        """打印消息到标准输出。

        Args:
            message: 要打印的消息
        """
        print(message)

    def _pad(self, text: str, width: int) -> str:
        """将文本填充到指定宽度。

        使用空格在左侧填充，支持包含ANSI颜色码的文本。

        Args:
            text: 要填充的文本
            width: 目标宽度

        Returns:
            填充后的文本
        """
        # 计算可见字符宽度（排除ANSI码）
        visible_len = len(self._strip_ansi(text))
        padding = max(0, width - visible_len)
        return text + " " * padding

    def _strip_ansi(self, text: str) -> str:
        """移除字符串中的ANSI颜色码。

        Args:
            text: 可能包含ANSI码的字符串

        Returns:
            移除ANSI码后的纯文本
        """
        import re
        return re.sub(r"\033\[[0-9;]*m", "", text)

    def _format_status(self, status: str) -> str:
        """格式化状态字符串，添加颜色。

        Args:
            status: 状态字符串

        Returns:
            带颜色码的状态字符串
        """
        color_map = {
            "success": self.COLOR_GREEN,
            "failed": self.COLOR_RED,
            "skipped": self.COLOR_YELLOW,
            "timeout": self.COLOR_RED,
        }
        color = color_map.get(status, self.COLOR_RESET)
        return f"{color}{status}{self.COLOR_RESET}"

    def _status_color(self, status: str) -> str:
        """获取状态对应的ANSI颜色码。

        Args:
            status: 状态字符串

        Returns:
            ANSI颜色码字符串
        """
        color_map = {
            "success": self.COLOR_GREEN,
            "failed": self.COLOR_RED,
            "skipped": self.COLOR_YELLOW,
            "timeout": self.COLOR_RED,
        }
        return color_map.get(status, self.COLOR_RESET)

    def _status_bar_char(self, status: str) -> str:
        """获取状态对应的时间条字符。

        Args:
            status: 状态字符串

        Returns:
            用于绘制时间条的字符
        """
        char_map = {
            "success": "\u2588",   # 全方块
            "failed": "\u2591",     # 浅方块
            "skipped": "\u00b7",    # 中点
            "timeout": "\u2593",    # 深方块
        }
        return char_map.get(status, "\u2588")
