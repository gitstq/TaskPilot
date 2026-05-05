"""
TaskPilot 报告生成器测试模块
"""

import os
import sys
import json
import tempfile
import unittest
from datetime import datetime, timedelta

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from taskpilot.engine import ExecutionResult, TaskPipeline, TaskStep
from taskpilot.reporter import Reporter


class TestReporter(unittest.TestCase):
    """Reporter 报告生成器测试。"""

    def _make_results(self) -> list:
        """创建测试用的执行结果列表。"""
        base_time = datetime(2024, 1, 1, 12, 0, 0)
        return [
            ExecutionResult(
                step_name="setup",
                status="success",
                output="created directory",
                duration=0.5,
                start_time=base_time,
                end_time=base_time + timedelta(seconds=0.5),
            ),
            ExecutionResult(
                step_name="build",
                status="success",
                output="build complete",
                duration=2.0,
                start_time=base_time + timedelta(seconds=0.5),
                end_time=base_time + timedelta(seconds=2.5),
            ),
            ExecutionResult(
                step_name="test",
                status="failed",
                output="",
                error="test assertion failed",
                duration=1.5,
                start_time=base_time + timedelta(seconds=2.5),
                end_time=base_time + timedelta(seconds=4.0),
                retry_count=2,
            ),
            ExecutionResult(
                step_name="deploy",
                status="skipped",
                output="",
                error="Dependency failed",
                duration=0.0,
                start_time=base_time + timedelta(seconds=4.0),
                end_time=base_time + timedelta(seconds=4.0),
            ),
        ]

    def _make_pipeline(self) -> TaskPipeline:
        """创建测试用的管道。"""
        return TaskPipeline(
            name="test-pipeline",
            steps=[
                TaskStep(name="setup", command="mkdir"),
                TaskStep(name="build", command="npm build", depends_on=["setup"]),
                TaskStep(name="test", command="npm test", depends_on=["build"]),
                TaskStep(name="deploy", command="npm deploy", depends_on=["test"]),
            ],
            variables={"env": "production"},
            on_error="continue",
            max_parallel=2,
        )

    def test_get_statistics(self) -> None:
        """测试统计信息获取。"""
        results = self._make_results()
        pipeline = self._make_pipeline()
        reporter = Reporter(results, pipeline)

        stats = reporter.get_statistics()
        self.assertEqual(stats["total"], 4)
        self.assertEqual(stats["success"], 2)
        self.assertEqual(stats["failed"], 1)
        self.assertEqual(stats["skipped"], 1)
        self.assertEqual(stats["timeout"], 0)
        self.assertGreater(stats["total_duration"], 0)
        self.assertGreater(stats["avg_duration"], 0)
        self.assertEqual(stats["slowest_step"], "build")
        self.assertEqual(stats["fastest_step"], "setup")
        self.assertEqual(stats["success_rate"], 50.0)

    def test_get_statistics_empty(self) -> None:
        """测试空结果统计。"""
        pipeline = self._make_pipeline()
        reporter = Reporter([], pipeline)
        stats = reporter.get_statistics()
        self.assertEqual(stats["total"], 0)
        self.assertEqual(stats["success"], 0)
        self.assertEqual(stats["total_duration"], 0.0)

    def test_export_json(self) -> None:
        """测试JSON报告导出。"""
        results = self._make_results()
        pipeline = self._make_pipeline()
        reporter = Reporter(results, pipeline)

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            filepath = f.name

        try:
            reporter.export_json(filepath)

            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            self.assertIn("pipeline", data)
            self.assertIn("results", data)
            self.assertIn("statistics", data)
            self.assertIn("generated_at", data)
            self.assertEqual(data["pipeline"]["name"], "test-pipeline")
            self.assertEqual(len(data["results"]), 4)
            self.assertEqual(data["statistics"]["total"], 4)
        finally:
            os.unlink(filepath)

    def test_export_markdown(self) -> None:
        """测试Markdown报告导出。"""
        results = self._make_results()
        pipeline = self._make_pipeline()
        reporter = Reporter(results, pipeline)

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        ) as f:
            filepath = f.name

        try:
            reporter.export_markdown(filepath)

            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            self.assertIn("# TaskPilot Report", content)
            self.assertIn("test-pipeline", content)
            self.assertIn("## Summary", content)
            self.assertIn("## Results", content)
            self.assertIn("## Details", content)
            self.assertIn("setup", content)
            self.assertIn("build", content)
            self.assertIn("test", content)
            self.assertIn("deploy", content)
        finally:
            os.unlink(filepath)

    def test_print_summary(self) -> None:
        """测试摘要打印（不崩溃即可）。"""
        results = self._make_results()
        pipeline = self._make_pipeline()
        reporter = Reporter(results, pipeline)
        # 只测试不抛出异常
        try:
            reporter.print_summary()
        except Exception as e:
            self.fail(f"print_summary raised {e}")

    def test_print_summary_empty(self) -> None:
        """测试空结果摘要打印。"""
        pipeline = self._make_pipeline()
        reporter = Reporter([], pipeline)
        try:
            reporter.print_summary()
        except Exception as e:
            self.fail(f"print_summary with empty results raised {e}")

    def test_print_timeline(self) -> None:
        """测试时间线打印（不崩溃即可）。"""
        results = self._make_results()
        pipeline = self._make_pipeline()
        reporter = Reporter(results, pipeline)
        try:
            reporter.print_timeline()
        except Exception as e:
            self.fail(f"print_timeline raised {e}")

    def test_print_timeline_empty(self) -> None:
        """测试空结果时间线打印。"""
        pipeline = self._make_pipeline()
        reporter = Reporter([], pipeline)
        try:
            reporter.print_timeline()
        except Exception as e:
            self.fail(f"print_timeline with empty results raised {e}")

    def test_json_report_structure(self) -> None:
        """测试JSON报告结构完整性。"""
        results = self._make_results()
        pipeline = self._make_pipeline()
        reporter = Reporter(results, pipeline)

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            filepath = f.name

        try:
            reporter.export_json(filepath)

            with open(filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            # 验证管道信息
            self.assertEqual(data["pipeline"]["name"], "test-pipeline")
            self.assertEqual(data["pipeline"]["total_steps"], 4)
            self.assertEqual(data["pipeline"]["on_error"], "continue")
            self.assertEqual(data["pipeline"]["max_parallel"], 2)
            self.assertEqual(data["pipeline"]["variables"], {"env": "production"})

            # 验证结果
            for result_data in data["results"]:
                self.assertIn("step_name", result_data)
                self.assertIn("status", result_data)
                self.assertIn("duration", result_data)
                self.assertIn("timestamp", result_data)
                self.assertIn("start_time", result_data)
                self.assertIn("end_time", result_data)
                self.assertIn("retry_count", result_data)

            # 验证统计
            stats = data["statistics"]
            self.assertIn("success_rate", stats)
            self.assertIn("slowest_step", stats)
            self.assertIn("fastest_step", stats)
        finally:
            os.unlink(filepath)

    def test_markdown_report_sections(self) -> None:
        """测试Markdown报告包含所有必要章节。"""
        results = self._make_results()
        pipeline = self._make_pipeline()
        reporter = Reporter(results, pipeline)

        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".md", delete=False, encoding="utf-8"
        ) as f:
            filepath = f.name

        try:
            reporter.export_markdown(filepath)

            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            # 检查关键章节
            self.assertIn("## Summary", content)
            self.assertIn("## Results", content)
            self.assertIn("## Details", content)

            # 检查统计表格
            self.assertIn("Total Steps", content)
            self.assertIn("Success", content)
            self.assertIn("Failed", content)
            self.assertIn("Duration", content)

            # 检查结果表格
            self.assertIn("| Step | Status | Duration |", content)

            # 检查详细信息
            self.assertIn("### setup", content)
            self.assertIn("### build", content)
            self.assertIn("### test", content)
            self.assertIn("### deploy", content)
        finally:
            os.unlink(filepath)

    def test_single_result_statistics(self) -> None:
        """测试单步骤结果统计。"""
        result = ExecutionResult(
            step_name="only-step",
            status="success",
            output="ok",
            duration=1.0,
        )
        pipeline = TaskPipeline(name="single", steps=[TaskStep(name="only-step", command="echo")])
        reporter = Reporter([result], pipeline)
        stats = reporter.get_statistics()
        self.assertEqual(stats["total"], 1)
        self.assertEqual(stats["success"], 1)
        self.assertEqual(stats["success_rate"], 100.0)
        self.assertEqual(stats["slowest_step"], "only-step")
        self.assertEqual(stats["fastest_step"], "only-step")


if __name__ == "__main__":
    unittest.main()
