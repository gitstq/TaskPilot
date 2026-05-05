"""
TaskPilot YAML/JSON解析器模块

提供轻量级的YAML解析器（仅支持项目需要的子集）和JSON解析器，
用于解析管道配置文件。
"""

import json
import re
from typing import Any, Dict, List, Optional

from .engine import TaskPipeline, TaskStep


class SimpleYAMLParser:
    """轻量级YAML解析器。

    仅支持YAML的一个子集：
    - 键值对（缩进表示层级）
    - 列表（使用 - 前缀）
    - 字符串（包括多行字符串）
    - 数字（整数和浮点数）
    - 布尔值（true/false/yes/no）
    - 注释（# 开头）
    - 空值（null/~）

    不支持：锚点、别名、复杂映射、多文档、标签等高级特性。
    """

    def parse(self, content: str) -> Any:
        """解析YAML字符串为Python对象。

        Args:
            content: YAML格式字符串

        Returns:
            解析后的Python对象（dict、list或基本类型）

        Raises:
            ValueError: 当YAML格式有误时
        """
        lines = content.split("\n")
        # 预处理：移除空行和注释行，计算缩进
        processed = self._preprocess_lines(lines)
        if not processed:
            return {}

        root_indent = processed[0][0]
        return self._parse_block(processed, root_indent)

    def _preprocess_lines(self, lines: List[str]) -> List[tuple]:
        """预处理YAML行，计算缩进级别并过滤空行和纯注释行。

        Args:
            lines: 原始行列表

        Returns:
            元组列表，每个元组为 (indent_level, content, line_number)
        """
        result: List[tuple] = []
        for idx, line in enumerate(lines):
            # 计算缩进（只计算空格，不支持Tab）
            stripped = line.lstrip(" ")
            indent = len(line) - len(stripped)

            # 跳过空行
            if not stripped or stripped.startswith("#"):
                continue

            # 移除行内注释（但要小心字符串中的#）
            cleaned = self._remove_inline_comment(stripped)

            result.append((indent, cleaned, idx + 1))
        return result

    def _remove_inline_comment(self, line: str) -> str:
        """移除行内注释，保留字符串中的#号。

        Args:
            line: 原始行内容

        Returns:
            移除注释后的行
        """
        in_single_quote = False
        in_double_quote = False
        for i, ch in enumerate(line):
            if ch == '"' and not in_single_quote:
                in_double_quote = not in_double_quote
            elif ch == "'" and not in_double_quote:
                in_single_quote = not in_single_quote
            elif ch == '#' and not in_single_quote and not in_double_quote:
                # 确保#前面有空格（避免误判URL等）
                if i == 0 or line[i - 1] == ' ':
                    return line[:i].rstrip()
        return line

    def _parse_block(self, lines: List[tuple], base_indent: int) -> Any:
        """解析一个YAML块。

        根据内容判断是列表还是映射，然后递归解析。

        Args:
            lines: 预处理后的行列表
            base_indent: 当前块的基础缩进级别

        Returns:
            解析后的Python对象
        """
        if not lines:
            return None

        # 判断是列表还是映射
        first_indent, first_content, _ = lines[0]

        # 列表项以 - 开头
        if first_content.startswith("- "):
            return self._parse_list(lines, base_indent)

        # 映射项包含冒号
        if ":" in first_content:
            return self._parse_mapping(lines, base_indent)

        # 单值
        return self._parse_value(first_content)

    def _parse_list(self, lines: List[tuple], base_indent: int) -> List[Any]:
        """解析YAML列表。

        Args:
            lines: 预处理后的行列表
            base_indent: 基础缩进级别

        Returns:
            解析后的列表
        """
        result: List[Any] = []
        i = 0

        while i < len(lines):
            indent, content, line_num = lines[i]

            if content.startswith("- "):
                item_content = content[2:].strip()

                # 收集此列表项的子行
                # 子行的缩进必须严格大于列表项的缩进
                # 在标准YAML中，子属性通常缩进到与列表项值对齐
                # 例如：
                #   - name: step1    (indent=2, value starts at indent+4)
                #     command: echo  (indent=4, > 2)
                sub_lines: List[tuple] = []
                j = i + 1
                while j < len(lines):
                    next_indent = lines[j][0]
                    # 子行缩进必须大于列表项标记的缩进
                    if next_indent <= indent:
                        break
                    # 同时跳过下一个列表项（以 - 开头且缩进相同的行）
                    if lines[j][1].startswith("- ") and next_indent == indent:
                        break
                    sub_lines.append(lines[j])
                    j += 1

                # 如果子行存在，可能是嵌套映射或列表
                if sub_lines:
                    # 列表项内容可能包含键值对（如 - name: step1）
                    if item_content and ":" in item_content:
                        # 列表项本身是映射的开始
                        # 子行的缩进作为映射内容的缩进基准
                        sub_base = sub_lines[0][0]
                        combined_lines = [(sub_base, item_content, line_num)] + sub_lines
                        parsed = self._parse_mapping(combined_lines, sub_base)
                        result.append(parsed)
                    else:
                        # 子行是嵌套结构
                        sub_base = sub_lines[0][0]
                        parsed = self._parse_block(sub_lines, sub_base)
                        if item_content:
                            # 如果列表项有值，将其作为单值处理
                            result.append(self._parse_value(item_content))
                            result.append(parsed)
                        else:
                            result.append(parsed)
                else:
                    # 简单列表项
                    if item_content:
                        result.append(self._parse_value(item_content))
                    else:
                        result.append(None)

                i = j
            else:
                i += 1

        return result

    def _parse_mapping(self, lines: List[tuple], base_indent: int) -> Dict[str, Any]:
        """解析YAML映射。

        Args:
            lines: 预处理后的行列表
            base_indent: 基础缩进级别

        Returns:
            解析后的字典
        """
        result: Dict[str, Any] = {}
        i = 0

        while i < len(lines):
            indent, content, line_num = lines[i]

            # 只处理当前缩进级别的键
            if indent != base_indent:
                i += 1
                continue

            # 解析键值对
            colon_pos = content.find(":")
            if colon_pos == -1:
                i += 1
                continue

            key = content[:colon_pos].strip()
            value_str = content[colon_pos + 1:].strip()

            # 收集子行
            sub_lines: List[tuple] = []
            j = i + 1
            while j < len(lines):
                next_indent = lines[j][0]
                if next_indent <= base_indent:
                    break
                sub_lines.append(lines[j])
                j += 1

            if sub_lines:
                # 有子行，子行构成值
                sub_base = sub_lines[0][0]
                if value_str:
                    # 行内值和子行同时存在，以子行为准
                    # 但如果值是列表标记，需要特殊处理
                    if value_str.startswith("[") and value_str.endswith("]"):
                        result[key] = self._parse_inline_list(value_str)
                    else:
                        result[key] = self._parse_value(value_str)
                    # 子行可能是额外的嵌套结构（不太常见，但处理一下）
                else:
                    parsed = self._parse_block(sub_lines, sub_base)
                    result[key] = parsed
            elif value_str:
                # 只有行内值
                if value_str.startswith("[") and value_str.endswith("]"):
                    result[key] = self._parse_inline_list(value_str)
                elif value_str.startswith("{") and value_str.endswith("}"):
                    result[key] = self._parse_inline_mapping(value_str)
                else:
                    result[key] = self._parse_value(value_str)
            else:
                result[key] = None

            i = j

        return result

    def _parse_inline_list(self, value: str) -> List[Any]:
        """解析行内列表格式 [item1, item2, ...]。

        Args:
            value: 行内列表字符串

        Returns:
            解析后的列表
        """
        inner = value[1:-1].strip()
        if not inner:
            return []
        items = [item.strip() for item in inner.split(",")]
        return [self._parse_value(item) for item in items]

    def _parse_inline_mapping(self, value: str) -> Dict[str, Any]:
        """解析行内映射格式 {key: value, ...}。

        Args:
            value: 行内映射字符串

        Returns:
            解析后的字典
        """
        inner = value[1:-1].strip()
        if not inner:
            return {}
        result: Dict[str, Any] = {}
        pairs = [pair.strip() for pair in inner.split(",")]
        for pair in pairs:
            colon_pos = pair.find(":")
            if colon_pos == -1:
                continue
            key = pair[:colon_pos].strip()
            val = pair[colon_pos + 1:].strip()
            result[key] = self._parse_value(val)
        return result

    def _parse_value(self, value: str) -> Any:
        """解析单个值。

        支持的类型：字符串、整数、浮点数、布尔值、空值。

        Args:
            value: 值字符串

        Returns:
            解析后的Python值
        """
        if not value:
            return ""

        # 去除引号 - 只处理被一对匹配引号完整包裹的值
        if len(value) >= 2:
            if value[0] == '"' and value[-1] == '"':
                # 检查是否是简单的引号字符串（不包含未转义的内部引号）
                # 如果值中间有引号，说明这不是一个简单的引号字符串
                inner = value[1:-1]
                if '"' not in inner:
                    return inner
            elif value[0] == "'" and value[-1] == "'":
                inner = value[1:-1]
                if "'" not in inner:
                    return inner

        # 空值
        if value.lower() in ("null", "~", ""):
            return None

        # 布尔值
        if value.lower() in ("true", "yes", "on"):
            return True
        if value.lower() in ("false", "no", "off"):
            return False

        # 整数
        try:
            return int(value)
        except ValueError:
            pass

        # 浮点数
        try:
            return float(value)
        except ValueError:
            pass

        # 默认作为字符串
        return value


class PipelineParser:
    """管道配置解析器。

    支持YAML和JSON两种配置格式。对于YAML格式，使用内置的
    SimpleYAMLParser进行解析，无需外部依赖。
    """

    def __init__(self) -> None:
        """初始化解析器。"""
        self._yaml_parser = SimpleYAMLParser()

    def parse_file(self, filepath: str) -> TaskPipeline:
        """从文件解析管道配置。

        根据文件扩展名自动选择解析器：
        - .yaml / .yml: 使用YAML解析器
        - .json: 使用JSON解析器

        Args:
            filepath: 配置文件路径

        Returns:
            解析后的TaskPipeline对象

        Raises:
            FileNotFoundError: 当文件不存在时
            ValueError: 当文件格式有误时
        """
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()

        return self.parse_string(content, filepath)

    def parse_string(
        self, content: str, source: str = "<string>"
    ) -> TaskPipeline:
        """从字符串解析管道配置。

        自动检测内容格式（JSON或YAML）。

        Args:
            content: 配置内容字符串
            source: 来源描述（用于错误信息）

        Returns:
            解析后的TaskPipeline对象

        Raises:
            ValueError: 当配置格式有误时
        """
        content = content.strip()

        # 尝试JSON格式
        if content.startswith("{") or content.startswith("["):
            try:
                data = json.loads(content)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON in {source}: {exc}"
                ) from exc
        else:
            # 使用YAML解析器
            try:
                data = self._yaml_parser.parse(content)
            except Exception as exc:
                raise ValueError(
                    f"Invalid YAML in {source}: {exc}"
                ) from exc

        if not isinstance(data, dict):
            raise ValueError(
                f"Pipeline config must be a mapping, got {type(data).__name__}"
            )

        # 校验schema
        errors = self.validate_schema(data)
        if errors:
            error_msg = f"Schema validation failed in {source}:\n"
            error_msg += "\n".join(f"  - {e}" for e in errors)
            raise ValueError(error_msg)

        return self._build_pipeline(data)

    def validate_schema(self, data: Any) -> List[str]:
        """校验配置数据的schema。

        Args:
            data: 解析后的配置数据

        Returns:
            错误信息列表，空列表表示校验通过
        """
        errors: List[str] = []

        if not isinstance(data, dict):
            errors.append("Config must be a mapping/dictionary")
            return errors

        # 检查必需字段
        if "name" not in data:
            errors.append("Missing required field: 'name'")
        elif not isinstance(data["name"], str):
            errors.append("'name' must be a string")

        if "steps" not in data:
            errors.append("Missing required field: 'steps'")
        elif not isinstance(data["steps"], list):
            errors.append("'steps' must be a list")
        else:
            # 校验每个步骤
            step_names: set = set()
            for idx, step in enumerate(data["steps"]):
                if not isinstance(step, dict):
                    errors.append(f"Step at index {idx} must be a mapping")
                    continue

                step_id = step.get("name", f"<index {idx}>")

                if "name" not in step:
                    errors.append(f"Step at index {idx} missing 'name'")
                elif not isinstance(step["name"], str):
                    errors.append(f"Step '{step_id}' name must be a string")
                elif step["name"] in step_names:
                    errors.append(f"Duplicate step name: '{step['name']}'")
                else:
                    step_names.add(step["name"])

                if "command" not in step:
                    errors.append(f"Step '{step_id}' missing 'command'")
                elif not isinstance(step["command"], str):
                    errors.append(f"Step '{step_id}' command must be a string")

                # 校验可选字段类型
                if "depends_on" in step:
                    deps = step["depends_on"]
                    if isinstance(deps, list):
                        for dep in deps:
                            if not isinstance(dep, str):
                                errors.append(
                                    f"Step '{step_id}' dependency must be a string, "
                                    f"got {type(dep).__name__}"
                                )
                    elif not isinstance(deps, list):
                        errors.append(
                            f"Step '{step_id}' depends_on must be a list"
                        )

                if "retry" in step and not isinstance(step["retry"], int):
                    errors.append(f"Step '{step_id}' retry must be an integer")

                if "timeout" in step and not isinstance(step["timeout"], (int, float)):
                    errors.append(f"Step '{step_id}' timeout must be a number")

                if "env" in step:
                    if not isinstance(step["env"], dict):
                        errors.append(f"Step '{step_id}' env must be a mapping")
                    else:
                        for k, v in step["env"].items():
                            if not isinstance(k, str) or not isinstance(v, str):
                                errors.append(
                                    f"Step '{step_id}' env entries must be strings"
                                )

                if "parallel" in step and not isinstance(step["parallel"], bool):
                    errors.append(f"Step '{step_id}' parallel must be a boolean")

        # 校验可选字段类型
        if "variables" in data and not isinstance(data["variables"], dict):
            errors.append("'variables' must be a mapping")

        if "on_error" in data:
            if data["on_error"] not in ("stop", "continue", "skip"):
                errors.append(
                    f"'on_error' must be 'stop', 'continue', or 'skip', "
                    f"got '{data['on_error']}'"
                )

        if "max_parallel" in data:
            if not isinstance(data["max_parallel"], int) or data["max_parallel"] < 1:
                errors.append("'max_parallel' must be a positive integer")

        return errors

    def _build_pipeline(self, data: Dict[str, Any]) -> TaskPipeline:
        """从解析后的字典构建TaskPipeline对象。

        Args:
            data: 解析后的配置字典

        Returns:
            构建好的TaskPipeline对象
        """
        # 解析全局变量
        variables: Dict[str, str] = {}
        if "variables" in data and isinstance(data["variables"], dict):
            for key, value in data["variables"].items():
                variables[str(key)] = str(value) if value is not None else ""

        # 解析步骤
        steps: List[TaskStep] = []
        if "steps" in data and isinstance(data["steps"], list):
            for step_data in data["steps"]:
                if not isinstance(step_data, dict):
                    continue
                step = self._build_step(step_data)
                if step:
                    steps.append(step)

        # 构建管道
        return TaskPipeline(
            name=str(data.get("name", "unnamed")),
            steps=steps,
            variables=variables,
            on_error=str(data.get("on_error", "stop")),
            max_parallel=int(data.get("max_parallel", 4)),
        )

    def _build_step(self, data: Dict[str, Any]) -> Optional[TaskStep]:
        """从字典构建TaskStep对象。

        Args:
            data: 步骤配置字典

        Returns:
            构建好的TaskStep对象，如果数据无效则返回None
        """
        if not isinstance(data, dict):
            return None

        name = str(data.get("name", ""))
        if not name:
            return None

        command = str(data.get("command", ""))

        # 解析依赖列表
        depends_on: List[str] = []
        if "depends_on" in data:
            deps = data["depends_on"]
            if isinstance(deps, list):
                depends_on = [str(d) for d in deps]
            elif isinstance(deps, str):
                depends_on = [deps]

        # 解析环境变量
        env: Dict[str, str] = {}
        if "env" in data and isinstance(data["env"], dict):
            for k, v in data["env"].items():
                env[str(k)] = str(v) if v is not None else ""

        return TaskStep(
            name=name,
            command=command,
            condition=str(data["condition"]) if "condition" in data else None,
            depends_on=depends_on,
            retry=int(data.get("retry", 0)),
            timeout=int(data.get("timeout", 300)),
            env=env,
            parallel=bool(data.get("parallel", False)),
            output_var=str(data["output_var"]) if "output_var" in data else None,
        )

    def get_examples(self) -> Dict[str, str]:
        """返回示例配置。

        Returns:
            字典，键为示例名称，值为配置内容字符串
        """
        from .templates import TEMPLATES
        return {name: tmpl["content"] for name, tmpl in TEMPLATES.items()}
