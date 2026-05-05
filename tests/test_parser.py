"""
TaskPilot 解析器测试模块
"""

import os
import sys
import json
import tempfile
import unittest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from taskpilot.parser import PipelineParser, SimpleYAMLParser
from taskpilot.engine import TaskPipeline, TaskStep


class TestSimpleYAMLParser(unittest.TestCase):
    """SimpleYAMLParser 轻量级YAML解析器测试。"""

    def setUp(self) -> None:
        """测试前准备。"""
        self.parser = SimpleYAMLParser()

    def test_empty_string(self) -> None:
        """测试空字符串解析。"""
        result = self.parser.parse("")
        self.assertEqual(result, {})

    def test_simple_key_value(self) -> None:
        """测试简单键值对。"""
        content = "name: test\nversion: 1.0"
        result = self.parser.parse(content)
        self.assertEqual(result["name"], "test")
        self.assertEqual(result["version"], 1.0)

    def test_nested_mapping(self) -> None:
        """测试嵌套映射。"""
        content = """\
name: test
variables:
  key1: value1
  key2: value2
"""
        result = self.parser.parse(content)
        self.assertEqual(result["name"], "test")
        self.assertEqual(result["variables"]["key1"], "value1")
        self.assertEqual(result["variables"]["key2"], "value2")

    def test_simple_list(self) -> None:
        """测试简单列表。"""
        content = """\
items:
  - apple
  - banana
  - cherry
"""
        result = self.parser.parse(content)
        self.assertEqual(result["items"], ["apple", "banana", "cherry"])

    def test_list_of_mappings(self) -> None:
        """测试映射列表。"""
        content = """\
steps:
  - name: step1
    command: echo hello
  - name: step2
    command: echo world
"""
        result = self.parser.parse(content)
        self.assertEqual(len(result["steps"]), 2)
        self.assertEqual(result["steps"][0]["name"], "step1")
        self.assertEqual(result["steps"][0]["command"], "echo hello")
        self.assertEqual(result["steps"][1]["name"], "step2")
        self.assertEqual(result["steps"][1]["command"], "echo world")

    def test_boolean_values(self) -> None:
        """测试布尔值解析。"""
        content = """\
flag_true: true
flag_false: false
flag_yes: yes
flag_no: no
"""
        result = self.parser.parse(content)
        self.assertTrue(result["flag_true"])
        self.assertFalse(result["flag_false"])
        self.assertTrue(result["flag_yes"])
        self.assertFalse(result["flag_no"])

    def test_integer_values(self) -> None:
        """测试整数解析。"""
        content = """\
count: 42
timeout: 300
"""
        result = self.parser.parse(content)
        self.assertEqual(result["count"], 42)
        self.assertEqual(result["timeout"], 300)

    def test_quoted_strings(self) -> None:
        """测试引号字符串。"""
        content = """\
name: "hello world"
desc: 'single quoted'
"""
        result = self.parser.parse(content)
        self.assertEqual(result["name"], "hello world")
        self.assertEqual(result["desc"], "single quoted")

    def test_inline_list(self) -> None:
        """测试行内列表。"""
        content = "deps: [a, b, c]"
        result = self.parser.parse(content)
        self.assertEqual(result["deps"], ["a", "b", "c"])

    def test_null_values(self) -> None:
        """测试空值解析。"""
        content = """\
value1: null
value2: ~
"""
        result = self.parser.parse(content)
        self.assertIsNone(result["value1"])
        self.assertIsNone(result["value2"])

    def test_comments(self) -> None:
        """测试注释过滤。"""
        content = """\
# This is a comment
name: test  # inline comment
# Another comment
version: "1.0"
"""
        result = self.parser.parse(content)
        self.assertEqual(result["name"], "test")
        self.assertEqual(result["version"], "1.0")
        self.assertNotIn("# This is a comment", str(result))

    def test_complex_pipeline(self) -> None:
        """测试复杂管道配置。"""
        content = """\
name: my-pipeline
variables:
  project_dir: /tmp/project
  build_type: release

on_error: continue
max_parallel: 4

steps:
  - name: setup
    command: mkdir -p {{project_dir}}

  - name: build
    command: npm run build:{{build_type}}
    depends_on: [setup]
    retry: 3
    timeout: 120
    parallel: true
    env:
      NODE_ENV: production
"""
        result = self.parser.parse(content)
        self.assertEqual(result["name"], "my-pipeline")
        self.assertEqual(result["variables"]["project_dir"], "/tmp/project")
        self.assertEqual(result["on_error"], "continue")
        self.assertEqual(result["max_parallel"], 4)
        self.assertEqual(len(result["steps"]), 2)
        self.assertEqual(result["steps"][1]["depends_on"], ["setup"])
        self.assertEqual(result["steps"][1]["retry"], 3)
        self.assertEqual(result["steps"][1]["timeout"], 120)
        self.assertTrue(result["steps"][1]["parallel"])
        self.assertEqual(result["steps"][1]["env"]["NODE_ENV"], "production")


class TestPipelineParser(unittest.TestCase):
    """PipelineParser 管道解析器测试。"""

    def setUp(self) -> None:
        """测试前准备。"""
        self.parser = PipelineParser()

    def test_parse_yaml_string(self) -> None:
        """测试解析YAML字符串。"""
        content = """\
name: test-pipeline
steps:
  - name: s1
    command: echo hello
  - name: s2
    command: echo world
    depends_on: [s1]
"""
        pipeline = self.parser.parse_string(content)
        self.assertIsInstance(pipeline, TaskPipeline)
        self.assertEqual(pipeline.name, "test-pipeline")
        self.assertEqual(len(pipeline.steps), 2)
        self.assertEqual(pipeline.steps[0].name, "s1")
        self.assertEqual(pipeline.steps[1].name, "s2")
        self.assertEqual(pipeline.steps[1].depends_on, ["s1"])

    def test_parse_json_string(self) -> None:
        """测试解析JSON字符串。"""
        content = json.dumps({
            "name": "json-pipeline",
            "steps": [
                {"name": "s1", "command": "echo hello"},
                {"name": "s2", "command": "echo world", "depends_on": ["s1"]},
            ],
        })
        pipeline = self.parser.parse_string(content)
        self.assertIsInstance(pipeline, TaskPipeline)
        self.assertEqual(pipeline.name, "json-pipeline")
        self.assertEqual(len(pipeline.steps), 2)

    def test_parse_file_yaml(self) -> None:
        """测试从YAML文件解析。"""
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".yaml", delete=False, encoding="utf-8"
        ) as f:
            f.write("""\
name: file-test
steps:
  - name: s1
    command: echo from file
""")
            filepath = f.name

        try:
            pipeline = self.parser.parse_file(filepath)
            self.assertEqual(pipeline.name, "file-test")
            self.assertEqual(len(pipeline.steps), 1)
            self.assertEqual(pipeline.steps[0].command, "echo from file")
        finally:
            os.unlink(filepath)

    def test_parse_file_json(self) -> None:
        """测试从JSON文件解析。"""
        data = {
            "name": "json-file-test",
            "steps": [
                {"name": "s1", "command": "echo json"},
            ],
        }
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, encoding="utf-8"
        ) as f:
            json.dump(data, f)
            filepath = f.name

        try:
            pipeline = self.parser.parse_file(filepath)
            self.assertEqual(pipeline.name, "json-file-test")
            self.assertEqual(len(pipeline.steps), 1)
        finally:
            os.unlink(filepath)

    def test_parse_file_not_found(self) -> None:
        """测试文件不存在。"""
        with self.assertRaises(FileNotFoundError):
            self.parser.parse_file("/nonexistent/file.yaml")

    def test_validate_schema_valid(self) -> None:
        """测试合法schema校验。"""
        data = {
            "name": "valid",
            "steps": [
                {"name": "s1", "command": "echo ok"},
            ],
        }
        errors = self.parser.validate_schema(data)
        self.assertEqual(errors, [])

    def test_validate_schema_missing_name(self) -> None:
        """测试缺少名称。"""
        data = {
            "steps": [{"name": "s1", "command": "echo"}],
        }
        errors = self.parser.validate_schema(data)
        self.assertTrue(any("name" in e.lower() for e in errors))

    def test_validate_schema_missing_steps(self) -> None:
        """测试缺少步骤。"""
        data = {"name": "test"}
        errors = self.parser.validate_schema(data)
        self.assertTrue(any("steps" in e.lower() for e in errors))

    def test_validate_schema_duplicate_names(self) -> None:
        """测试重复步骤名。"""
        data = {
            "name": "test",
            "steps": [
                {"name": "dup", "command": "echo 1"},
                {"name": "dup", "command": "echo 2"},
            ],
        }
        errors = self.parser.validate_schema(data)
        self.assertTrue(any("duplicate" in e.lower() for e in errors))

    def test_validate_schema_invalid_on_error(self) -> None:
        """测试非法错误策略。"""
        data = {
            "name": "test",
            "steps": [{"name": "s", "command": "echo"}],
            "on_error": "invalid_strategy",
        }
        errors = self.parser.validate_schema(data)
        self.assertTrue(any("on_error" in e for e in errors))

    def test_validate_schema_invalid_dependency_type(self) -> None:
        """测试非法依赖类型。"""
        data = {
            "name": "test",
            "steps": [
                {"name": "s", "command": "echo", "depends_on": "not-a-list"},
            ],
        }
        errors = self.parser.validate_schema(data)
        self.assertTrue(any("depends_on" in e for e in errors))

    def test_parse_with_variables(self) -> None:
        """测试带变量的管道解析。"""
        content = """\
name: var-test
variables:
  key1: value1
  key2: "42"
  key3: true
steps:
  - name: s1
    command: echo {{key1}}
"""
        pipeline = self.parser.parse_string(content)
        self.assertEqual(pipeline.variables["key1"], "value1")
        self.assertEqual(pipeline.variables["key2"], "42")
        self.assertEqual(pipeline.variables["key3"], "True")

    def test_parse_with_all_step_options(self) -> None:
        """测试带所有步骤选项的解析。"""
        content = """\
name: full-test
steps:
  - name: full-step
    command: npm run build
    condition: "{{prev}} == success"
    depends_on: [setup]
    retry: 3
    timeout: 600
    parallel: true
    output_var: build_result
    env:
      NODE_ENV: production
      DEBUG: "true"
"""
        pipeline = self.parser.parse_string(content)
        self.assertEqual(len(pipeline.steps), 1)
        step = pipeline.steps[0]
        self.assertEqual(step.name, "full-step")
        self.assertEqual(step.command, "npm run build")
        self.assertEqual(step.condition, "{{prev}} == success")
        self.assertEqual(step.depends_on, ["setup"])
        self.assertEqual(step.retry, 3)
        self.assertEqual(step.timeout, 600)
        self.assertTrue(step.parallel)
        self.assertEqual(step.output_var, "build_result")
        self.assertEqual(step.env["NODE_ENV"], "production")
        self.assertEqual(step.env["DEBUG"], "true")

    def test_get_examples(self) -> None:
        """测试获取示例配置。"""
        examples = self.parser.get_examples()
        self.assertIsInstance(examples, dict)
        self.assertTrue(len(examples) > 0)
        for name, content in examples.items():
            self.assertIsInstance(name, str)
            self.assertIsInstance(content, str)
            self.assertIn("name:", content)

    def test_parse_invalid_yaml(self) -> None:
        """测试非法YAML。"""
        content = "{{{invalid yaml content"
        with self.assertRaises(ValueError):
            self.parser.parse_string(content)

    def test_parse_invalid_json(self) -> None:
        """测试非法JSON。"""
        content = '{"name": invalid json}'
        with self.assertRaises(ValueError):
            self.parser.parse_string(content)


if __name__ == "__main__":
    unittest.main()
