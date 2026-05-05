"""
TaskPilot 核心引擎测试模块
"""

import os
import sys
import unittest
import tempfile
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from taskpilot.engine import TaskStep, TaskPipeline, ExecutionResult, TaskEngine
from taskpilot.parser import PipelineParser


class TestTaskStep(unittest.TestCase):
    """TaskStep 数据类测试。"""

    def test_basic_step(self) -> None:
        """测试基本步骤创建。"""
        step = TaskStep(
            name="test-step",
            command="echo hello",
        )
        self.assertEqual(step.name, "test-step")
        self.assertEqual(step.command, "echo hello")
        self.assertEqual(step.depends_on, [])
        self.assertEqual(step.retry, 0)
        self.assertEqual(step.timeout, 300)
        self.assertEqual(step.env, {})
        self.assertFalse(step.parallel)
        self.assertIsNone(step.output_var)

    def test_step_with_all_options(self) -> None:
        """测试带所有选项的步骤。"""
        step = TaskStep(
            name="full-step",
            command="npm run build",
            condition="{{prev}} == success",
            depends_on=["setup", "install"],
            retry=3,
            timeout=600,
            env={"NODE_ENV": "production"},
            parallel=True,
            output_var="build_result",
        )
        self.assertEqual(step.name, "full-step")
        self.assertEqual(step.command, "npm run build")
        self.assertEqual(step.condition, "{{prev}} == success")
        self.assertEqual(step.depends_on, ["setup", "install"])
        self.assertEqual(step.retry, 3)
        self.assertEqual(step.timeout, 600)
        self.assertEqual(step.env, {"NODE_ENV": "production"})
        self.assertTrue(step.parallel)
        self.assertEqual(step.output_var, "build_result")

    def test_repr(self) -> None:
        """测试字符串表示。"""
        step = TaskStep(name="test", command="echo hi", depends_on=["a"])
        repr_str = repr(step)
        self.assertIn("test", repr_str)
        self.assertIn("echo hi", repr_str)


class TestTaskPipeline(unittest.TestCase):
    """TaskPipeline 数据类测试。"""

    def test_basic_pipeline(self) -> None:
        """测试基本管道创建。"""
        pipeline = TaskPipeline(name="test-pipeline")
        self.assertEqual(pipeline.name, "test-pipeline")
        self.assertEqual(pipeline.steps, [])
        self.assertEqual(pipeline.variables, {})
        self.assertEqual(pipeline.on_error, "stop")
        self.assertEqual(pipeline.max_parallel, 4)

    def test_get_step(self) -> None:
        """测试获取步骤。"""
        step1 = TaskStep(name="step1", command="echo 1")
        step2 = TaskStep(name="step2", command="echo 2")
        pipeline = TaskPipeline(name="test", steps=[step1, step2])

        found = pipeline.get_step("step1")
        self.assertIsNotNone(found)
        self.assertEqual(found.name, "step1")

        not_found = pipeline.get_step("nonexistent")
        self.assertIsNone(not_found)


class TestExecutionResult(unittest.TestCase):
    """ExecutionResult 数据类测试。"""

    def test_basic_result(self) -> None:
        """测试基本结果创建。"""
        result = ExecutionResult(
            step_name="test",
            status="success",
            output="hello",
            duration=1.5,
        )
        self.assertEqual(result.step_name, "test")
        self.assertEqual(result.status, "success")
        self.assertEqual(result.output, "hello")
        self.assertEqual(result.duration, 1.5)

    def test_to_dict(self) -> None:
        """测试字典转换。"""
        result = ExecutionResult(
            step_name="test",
            status="failed",
            output="out",
            error="err",
            duration=2.0,
            start_time=datetime(2024, 1, 1, 12, 0, 0),
            end_time=datetime(2024, 1, 1, 12, 0, 2),
        )
        d = result.to_dict()
        self.assertEqual(d["step_name"], "test")
        self.assertEqual(d["status"], "failed")
        self.assertEqual(d["output"], "out")
        self.assertEqual(d["error"], "err")
        self.assertEqual(d["duration"], 2.0)
        self.assertIn("timestamp", d)
        self.assertIn("start_time", d)
        self.assertIn("end_time", d)


class TestTaskEngine(unittest.TestCase):
    """TaskEngine 核心引擎测试。"""

    def _make_simple_pipeline(self) -> TaskPipeline:
        """创建简单的测试管道。"""
        return TaskPipeline(
            name="test-pipeline",
            steps=[
                TaskStep(name="step1", command="echo hello"),
                TaskStep(name="step2", command="echo world", depends_on=["step1"]),
            ],
        )

    def test_validate_valid_pipeline(self) -> None:
        """测试校验合法管道。"""
        pipeline = self._make_simple_pipeline()
        engine = TaskEngine(pipeline)
        errors = engine.validate()
        self.assertEqual(errors, [])

    def test_validate_empty_name(self) -> None:
        """测试校验空名称管道。"""
        pipeline = TaskPipeline(name="", steps=[TaskStep(name="s", command="echo")])
        engine = TaskEngine(pipeline)
        errors = engine.validate()
        self.assertTrue(any("name" in e.lower() for e in errors))

    def test_validate_duplicate_steps(self) -> None:
        """测试校验重复步骤名。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="dup", command="echo 1"),
                TaskStep(name="dup", command="echo 2"),
            ],
        )
        engine = TaskEngine(pipeline)
        errors = engine.validate()
        self.assertTrue(any("duplicate" in e.lower() for e in errors))

    def test_validate_unknown_dependency(self) -> None:
        """测试校验未知依赖。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="s1", command="echo 1", depends_on=["unknown"]),
            ],
        )
        engine = TaskEngine(pipeline)
        errors = engine.validate()
        self.assertTrue(any("unknown" in e for e in errors))

    def test_validate_invalid_on_error(self) -> None:
        """测试校验非法错误策略。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[TaskStep(name="s", command="echo")],
            on_error="invalid",
        )
        engine = TaskEngine(pipeline)
        errors = engine.validate()
        self.assertTrue(any("on_error" in e for e in errors))

    def test_build_dag(self) -> None:
        """测试DAG构建。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="a", command="echo a"),
                TaskStep(name="b", command="echo b", depends_on=["a"]),
                TaskStep(name="c", command="echo c", depends_on=["a"]),
                TaskStep(name="d", command="echo d", depends_on=["b", "c"]),
            ],
        )
        engine = TaskEngine(pipeline)
        dag = engine.build_dag()
        self.assertEqual(dag["a"], set())
        self.assertEqual(dag["b"], {"a"})
        self.assertEqual(dag["c"], {"a"})
        self.assertEqual(dag["d"], {"b", "c"})

    def test_detect_cycle(self) -> None:
        """测试循环依赖检测。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="a", command="echo a", depends_on=["c"]),
                TaskStep(name="b", command="echo b", depends_on=["a"]),
                TaskStep(name="c", command="echo c", depends_on=["b"]),
            ],
        )
        engine = TaskEngine(pipeline)
        cycle = engine._detect_cycle()
        self.assertIsNotNone(cycle)

    def test_topological_sort(self) -> None:
        """测试拓扑排序。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="a", command="echo a"),
                TaskStep(name="b", command="echo b", depends_on=["a"]),
                TaskStep(name="c", command="echo c", depends_on=["a"]),
                TaskStep(name="d", command="echo d", depends_on=["b", "c"]),
            ],
        )
        engine = TaskEngine(pipeline)
        order = engine._topological_sort()
        self.assertEqual(order[0], "a")
        self.assertTrue(order.index("a") < order.index("b"))
        self.assertTrue(order.index("a") < order.index("c"))
        self.assertTrue(order.index("b") < order.index("d"))
        self.assertTrue(order.index("c") < order.index("d"))

    def test_execution_layers(self) -> None:
        """测试执行层级分组。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="a", command="echo a"),
                TaskStep(name="b", command="echo b", depends_on=["a"]),
                TaskStep(name="c", command="echo c", depends_on=["a"]),
                TaskStep(name="d", command="echo d", depends_on=["b", "c"]),
            ],
        )
        engine = TaskEngine(pipeline)
        layers = engine._get_execution_layers()
        self.assertEqual(len(layers), 3)
        self.assertIn("a", layers[0])
        self.assertIn("b", layers[1])
        self.assertIn("c", layers[1])
        self.assertIn("d", layers[2])

    def test_execute_simple_pipeline(self) -> None:
        """测试执行简单管道。"""
        pipeline = self._make_simple_pipeline()
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].status, "success")
        self.assertEqual(results[1].status, "success")

    def test_execute_with_variables(self) -> None:
        """测试带变量替换的执行。"""
        pipeline = TaskPipeline(
            name="test",
            variables={"greeting": "hello"},
            steps=[
                TaskStep(name="greet", command="echo {{greeting}}"),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "success")
        self.assertIn("hello", results[0].output)

    def test_execute_with_override_vars(self) -> None:
        """测试变量覆盖执行。"""
        pipeline = TaskPipeline(
            name="test",
            variables={"greeting": "hello"},
            steps=[
                TaskStep(name="greet", command="echo {{greeting}}"),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute(override_vars={"greeting": "override"})
        self.assertEqual(len(results), 1)
        self.assertIn("override", results[0].output)

    def test_execute_with_condition(self) -> None:
        """测试条件分支执行。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="s1", command="echo ok", output_var="result"),
                TaskStep(
                    name="s2",
                    command="echo should-run",
                    depends_on=["s1"],
                    condition="{{result}} == success",
                ),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].status, "success")
        self.assertEqual(results[1].status, "success")

    def test_execute_condition_not_met(self) -> None:
        """测试条件不满足时跳过。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="s1", command="echo ok", output_var="result"),
                TaskStep(
                    name="s2",
                    command="echo should-skip",
                    depends_on=["s1"],
                    condition="{{result}} == failed",
                ),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].status, "success")
        self.assertEqual(results[1].status, "skipped")

    def test_execute_failed_command(self) -> None:
        """测试失败命令执行。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="fail", command="exit 1"),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "failed")

    def test_execute_timeout(self) -> None:
        """测试超时控制。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="slow", command="sleep 10", timeout=1),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "timeout")

    def test_execute_retry(self) -> None:
        """测试重试机制。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="retry-step", command="exit 1", retry=2),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status, "failed")
        self.assertEqual(results[0].retry_count, 2)

    def test_execute_on_error_continue(self) -> None:
        """测试continue错误策略。"""
        pipeline = TaskPipeline(
            name="test",
            on_error="continue",
            steps=[
                TaskStep(name="s1", command="exit 1"),
                TaskStep(name="s2", command="echo ok", depends_on=["s1"]),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].status, "failed")
        # s2 should be skipped because dependency failed
        self.assertEqual(results[1].status, "skipped")

    def test_execute_parallel(self) -> None:
        """测试并行执行。"""
        pipeline = TaskPipeline(
            name="test",
            max_parallel=4,
            steps=[
                TaskStep(name="s1", command="echo a"),
                TaskStep(name="s2", command="echo b", parallel=True),
                TaskStep(name="s3", command="echo c", parallel=True),
                TaskStep(name="s4", command="echo d", depends_on=["s2", "s3"]),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(len(results), 4)
        for r in results:
            self.assertEqual(r.status, "success")

    def test_execute_dry_run(self) -> None:
        """测试干运行模式。"""
        pipeline = self._make_simple_pipeline()
        engine = TaskEngine(pipeline)
        results = engine.execute(dry_run=True)
        self.assertEqual(len(results), 0)

    def test_execute_specific_steps(self) -> None:
        """测试执行指定步骤。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(name="a", command="echo a"),
                TaskStep(name="b", command="echo b", depends_on=["a"]),
                TaskStep(name="c", command="echo c", depends_on=["b"]),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute(only_steps=["c"])
        # 应该执行 a, b, c（因为c依赖b，b依赖a）
        names = [r.step_name for r in results]
        self.assertIn("a", names)
        self.assertIn("b", names)
        self.assertIn("c", names)

    def test_resolve_variables(self) -> None:
        """测试变量替换。"""
        pipeline = TaskPipeline(name="test")
        engine = TaskEngine(pipeline)
        engine.context = {"name": "world", "count": "42"}

        result = engine._resolve_variables("Hello {{name}}, count={{count}}", engine.context)
        self.assertEqual(result, "Hello world, count=42")

        # 未定义变量替换为空
        result = engine._resolve_variables("{{unknown}}", engine.context)
        self.assertEqual(result, "")

    def test_evaluate_condition_equals(self) -> None:
        """测试等于条件评估。"""
        pipeline = TaskPipeline(name="test")
        engine = TaskEngine(pipeline)

        self.assertTrue(engine._evaluate_condition("{{var}} == success", {"var": "success"}))
        self.assertFalse(engine._evaluate_condition("{{var}} == success", {"var": "failed"}))

    def test_evaluate_condition_not_equals(self) -> None:
        """测试不等于条件评估。"""
        pipeline = TaskPipeline(name="test")
        engine = TaskEngine(pipeline)

        self.assertTrue(engine._evaluate_condition("{{var}} != failed", {"var": "success"}))
        self.assertFalse(engine._evaluate_condition("{{var}} != failed", {"var": "failed"}))

    def test_evaluate_condition_exists(self) -> None:
        """测试exists条件评估。"""
        pipeline = TaskPipeline(name="test")
        engine = TaskEngine(pipeline)

        self.assertTrue(engine._evaluate_condition("exists {{var}}", {"var": "value"}))
        self.assertFalse(engine._evaluate_condition("exists {{var}}", {}))
        self.assertFalse(engine._evaluate_condition("exists {{var}}", {"var": ""}))

    def test_execute_with_env(self) -> None:
        """测试环境变量注入。"""
        pipeline = TaskPipeline(
            name="test",
            steps=[
                TaskStep(
                    name="env-test",
                    command="echo $MY_VAR",
                    env={"MY_VAR": "test_value"},
                ),
            ],
        )
        engine = TaskEngine(pipeline)
        results = engine.execute()
        self.assertEqual(results[0].status, "success")
        self.assertIn("test_value", results[0].output)


class TestTaskEngineIntegration(unittest.TestCase):
    """引擎集成测试。"""

    def test_full_pipeline_with_parser(self) -> None:
        """测试从YAML解析到执行的完整流程。"""
        yaml_content = """\
name: integration-test
variables:
  msg: hello world

steps:
  - name: step1
    command: echo "{{msg}}"

  - name: step2
    command: echo "done"
    depends_on: [step1]
"""
        parser = PipelineParser()
        pipeline = parser.parse_string(yaml_content)
        engine = TaskEngine(pipeline)
        results = engine.execute()

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].status, "success")
        self.assertIn("hello world", results[0].output)
        self.assertEqual(results[1].status, "success")

    def test_json_pipeline(self) -> None:
        """测试JSON格式管道。"""
        json_content = """\
{
    "name": "json-test",
    "steps": [
        {"name": "s1", "command": "echo json-pipeline"},
        {"name": "s2", "command": "echo done", "depends_on": ["s1"]}
    ]
}
"""
        parser = PipelineParser()
        pipeline = parser.parse_string(json_content)
        engine = TaskEngine(pipeline)
        results = engine.execute()

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0].status, "success")
        self.assertIn("json-pipeline", results[0].output)


if __name__ == "__main__":
    unittest.main()
