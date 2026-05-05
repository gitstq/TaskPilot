"""
TaskPilot 核心编排引擎模块

实现任务管道的执行、DAG构建、条件分支、并行执行、变量传递等核心功能。
"""

import subprocess
import sys
import time
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import deque
from datetime import datetime
from typing import Dict, List, Optional, Set, Any


class TaskStep:
    """单个任务步骤的数据类。

    Attributes:
        name: 步骤名称，在管道中唯一标识此步骤
        command: 要执行的shell命令
        condition: 可选的条件表达式，支持变量引用
        depends_on: 此步骤依赖的其他步骤名称列表
        retry: 失败后的重试次数，默认为0
        timeout: 执行超时秒数，默认为300
        env: 注入到步骤执行环境中的额外环境变量
        parallel: 标记此步骤是否可以与其他步骤并行执行
        output_var: 将执行结果保存到指定变量名的键
    """

    def __init__(
        self,
        name: str,
        command: str,
        condition: Optional[str] = None,
        depends_on: Optional[List[str]] = None,
        retry: int = 0,
        timeout: int = 300,
        env: Optional[Dict[str, str]] = None,
        parallel: bool = False,
        output_var: Optional[str] = None,
    ) -> None:
        """初始化任务步骤。

        Args:
            name: 步骤名称
            command: shell命令
            condition: 条件表达式
            depends_on: 依赖步骤列表
            retry: 重试次数
            timeout: 超时秒数
            env: 环境变量字典
            parallel: 是否可并行
            output_var: 输出变量名
        """
        self.name = name
        self.command = command
        self.condition = condition
        self.depends_on = depends_on or []
        self.retry = retry
        self.timeout = timeout
        self.env = env or {}
        self.parallel = parallel
        self.output_var = output_var

    def __repr__(self) -> str:
        """返回步骤的字符串表示。"""
        return (
            f"TaskStep(name={self.name!r}, command={self.command!r}, "
            f"depends_on={self.depends_on!r})"
        )


class TaskPipeline:
    """任务管道的数据类。

    Attributes:
        name: 管道名称
        steps: 包含的所有任务步骤列表
        variables: 全局变量字典，可在命令中通过 {{var}} 引用
        on_error: 错误处理策略，可选值为 'stop'、'continue'、'skip'
        max_parallel: 最大并行执行步骤数
    """

    def __init__(
        self,
        name: str,
        steps: Optional[List[TaskStep]] = None,
        variables: Optional[Dict[str, str]] = None,
        on_error: str = "stop",
        max_parallel: int = 4,
    ) -> None:
        """初始化任务管道。

        Args:
            name: 管道名称
            steps: 任务步骤列表
            variables: 全局变量字典
            on_error: 错误处理策略
            max_parallel: 最大并行数
        """
        self.name = name
        self.steps = steps or []
        self.variables = variables or {}
        self.on_error = on_error
        self.max_parallel = max_parallel

    def get_step(self, name: str) -> Optional[TaskStep]:
        """根据名称获取步骤。

        Args:
            name: 步骤名称

        Returns:
            对应的TaskStep对象，如果不存在则返回None
        """
        for step in self.steps:
            if step.name == name:
                return step
        return None

    def __repr__(self) -> str:
        """返回管道的字符串表示。"""
        return (
            f"TaskPipeline(name={self.name!r}, steps={len(self.steps)}, "
            f"on_error={self.on_error!r}, max_parallel={self.max_parallel})"
        )


class ExecutionResult:
    """单个步骤的执行结果。

    Attributes:
        step_name: 对应的步骤名称
        status: 执行状态，可选值为 'success'、'failed'、'skipped'、'timeout'
        output: 标准输出内容
        error: 标准错误内容
        duration: 执行耗时（秒）
        timestamp: 执行开始的时间戳字符串
        start_time: 执行开始的datetime对象
        end_time: 执行结束的datetime对象
        retry_count: 实际重试次数
    """

    def __init__(
        self,
        step_name: str,
        status: str = "success",
        output: str = "",
        error: str = "",
        duration: float = 0.0,
        timestamp: str = "",
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        retry_count: int = 0,
    ) -> None:
        """初始化执行结果。

        Args:
            step_name: 步骤名称
            status: 执行状态
            output: 标准输出
            error: 标准错误
            duration: 耗时秒数
            timestamp: 时间戳字符串
            start_time: 开始时间
            end_time: 结束时间
            retry_count: 重试次数
        """
        self.step_name = step_name
        self.status = status
        self.output = output
        self.error = error
        self.duration = duration
        self.timestamp = timestamp or datetime.now().isoformat()
        self.start_time = start_time or datetime.now()
        self.end_time = end_time or datetime.now()
        self.retry_count = retry_count

    def to_dict(self) -> Dict[str, Any]:
        """将执行结果转换为字典。

        Returns:
            包含所有字段的字典
        """
        return {
            "step_name": self.step_name,
            "status": self.status,
            "output": self.output,
            "error": self.error,
            "duration": round(self.duration, 3),
            "timestamp": self.timestamp,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "retry_count": self.retry_count,
        }

    def __repr__(self) -> str:
        """返回执行结果的字符串表示。"""
        return (
            f"ExecutionResult(step={self.step_name!r}, status={self.status!r}, "
            f"duration={self.duration:.3f}s)"
        )


class TaskEngine:
    """核心编排引擎。

    负责解析、验证和执行任务管道。支持DAG拓扑排序、并行执行、
    条件分支、变量替换、重试机制和超时控制。

    Attributes:
        pipeline: 要执行的任务管道
        verbose: 是否输出详细日志
        results: 所有步骤的执行结果列表
        context: 运行时变量上下文
        step_results: 步骤名到执行结果的映射
    """

    def __init__(self, pipeline: TaskPipeline, verbose: bool = False) -> None:
        """初始化任务引擎。

        Args:
            pipeline: 任务管道对象
            verbose: 是否启用详细输出
        """
        self.pipeline = pipeline
        self.verbose = verbose
        self.results: List[ExecutionResult] = []
        self.context: Dict[str, str] = dict(pipeline.variables)
        self.step_results: Dict[str, ExecutionResult] = {}
        self._lock = threading.Lock()
        self._print_lock = threading.Lock()

    def validate(self) -> List[str]:
        """校验管道配置，返回错误列表。

        检查项包括：
        - 步骤名称是否唯一
        - 依赖的步骤是否存在
        - 是否存在循环依赖
        - 错误处理策略是否合法
        - 必要字段是否完整

        Returns:
            错误信息列表，空列表表示校验通过
        """
        errors: List[str] = []

        # 检查管道名称
        if not self.pipeline.name:
            errors.append("Pipeline name is required")

        # 检查是否有步骤
        if not self.pipeline.steps:
            errors.append("Pipeline must have at least one step")
            return errors

        # 检查步骤名称唯一性
        step_names: Set[str] = set()
        for step in self.pipeline.steps:
            if not step.name:
                errors.append("Step name is required")
                continue
            if step.name in step_names:
                errors.append(f"Duplicate step name: '{step.name}'")
            step_names.add(step.name)

            # 检查命令是否存在
            if not step.command:
                errors.append(f"Step '{step.name}' has no command")

            # 检查重试次数
            if step.retry < 0:
                errors.append(f"Step '{step.name}' has negative retry count")

            # 检查超时
            if step.timeout <= 0:
                errors.append(f"Step '{step.name}' has invalid timeout")

        # 检查依赖是否存在
        for step in self.pipeline.steps:
            for dep in step.depends_on:
                if dep not in step_names:
                    errors.append(
                        f"Step '{step.name}' depends on unknown step '{dep}'"
                    )

        # 检查循环依赖
        cycle = self._detect_cycle()
        if cycle:
            errors.append(f"Circular dependency detected: {' -> '.join(cycle)}")

        # 检查错误处理策略
        if self.pipeline.on_error not in ("stop", "continue", "skip"):
            errors.append(
                f"Invalid on_error strategy: '{self.pipeline.on_error}'. "
                f"Must be 'stop', 'continue', or 'skip'"
            )

        # 检查最大并行数
        if self.pipeline.max_parallel < 1:
            errors.append("max_parallel must be at least 1")

        return errors

    def build_dag(self) -> Dict[str, Set[str]]:
        """构建任务依赖DAG图。

        Returns:
            字典，键为步骤名，值为该步骤依赖的所有步骤名集合
        """
        dag: Dict[str, Set[str]] = {}
        for step in self.pipeline.steps:
            dag[step.name] = set(step.depends_on)
        return dag

    def _detect_cycle(self) -> Optional[List[str]]:
        """检测DAG中是否存在循环依赖。

        使用深度优先搜索（DFS）检测环。

        Returns:
            如果存在循环，返回构成环的步骤名列表；否则返回None
        """
        dag = self.build_dag()
        WHITE, GRAY, BLACK = 0, 1, 2
        color: Dict[str, int] = {name: WHITE for name in dag}
        parent: Dict[str, Optional[str]] = {name: None for name in dag}

        def dfs(node: str) -> Optional[List[str]]:
            """递归DFS检测环。"""
            color[node] = GRAY
            for neighbor in dag.get(node, set()):
                if neighbor not in color:
                    # 依赖引用了不存在的步骤，跳过（由validate捕获）
                    continue
                if color[neighbor] == GRAY:
                    # 找到环，回溯构建环路径
                    cycle = [neighbor, node]
                    current = node
                    while parent[current] != neighbor:
                        current = parent[current]
                        if current is None:
                            break
                        cycle.append(current)
                    cycle.reverse()
                    return cycle
                if color[neighbor] == WHITE:
                    parent[neighbor] = node
                    result = dfs(neighbor)
                    if result:
                        return result
            color[node] = BLACK
            return None

        for node in dag:
            if color[node] == WHITE:
                result = dfs(node)
                if result:
                    return result
        return None

    def _topological_sort(self) -> List[str]:
        """对DAG进行拓扑排序。

        使用Kahn算法（BFS）进行拓扑排序，同时保证相同层级中
        标记为parallel的步骤会被分组在一起。

        Returns:
            按拓扑顺序排列的步骤名列表
        """
        dag = self.build_dag()
        in_degree: Dict[str, int] = {name: 0 for name in dag}
        for name, deps in dag.items():
            in_degree[name] = len(deps)

        queue = deque()
        for name in dag:
            if in_degree[name] == 0:
                queue.append(name)

        order: List[str] = []
        while queue:
            node = queue.popleft()
            order.append(node)
            for name in dag:
                if node in dag[name]:
                    in_degree[name] -= 1
                    if in_degree[name] == 0:
                        queue.append(name)

        return order

    def _get_execution_layers(self) -> List[List[str]]:
        """将步骤按依赖层级分组，用于并行执行。

        同一层级的步骤之间没有依赖关系，可以并行执行。

        Returns:
            列表的列表，每个内层列表包含可并行执行的步骤名
        """
        dag = self.build_dag()
        in_degree: Dict[str, int] = {name: len(deps) for name, deps in dag.items()}
        completed: Set[str] = set()
        layers: List[List[str]] = []

        while len(completed) < len(dag):
            # 找到所有依赖已满足的步骤
            ready = [
                name
                for name in dag
                if name not in completed and in_degree[name] == 0
            ]

            if not ready:
                # 存在循环依赖，无法继续
                break

            layers.append(ready)
            for name in ready:
                completed.add(name)
                for other_name in dag:
                    if name in dag[other_name]:
                        in_degree[other_name] -= 1

        return layers

    def execute(
        self,
        override_vars: Optional[Dict[str, str]] = None,
        only_steps: Optional[List[str]] = None,
        dry_run: bool = False,
    ) -> List[ExecutionResult]:
        """执行完整管道。

        按照DAG拓扑排序执行所有步骤，支持并行执行无依赖的步骤。
        每个步骤执行前会进行条件评估，执行后会更新变量上下文。

        Args:
            override_vars: 覆盖管道中的全局变量
            only_steps: 仅执行指定的步骤列表
            dry_run: 如果为True，只显示执行计划而不实际执行

        Returns:
            所有步骤的执行结果列表
        """
        # 应用变量覆盖
        if override_vars:
            self.context.update(override_vars)

        # 校验管道
        errors = self.validate()
        if errors:
            for err in errors:
                self._print(f"[ERROR] {err}")
            return []

        # 如果指定了特定步骤，过滤步骤
        if only_steps:
            step_names = {s.name for s in self.pipeline.steps}
            for s in only_steps:
                if s not in step_names:
                    self._print(f"[ERROR] Unknown step: '{s}'")
                    return []
            # 构建需要执行的步骤集合（包括依赖）
            needed = self._resolve_needed_steps(only_steps)
            original_steps = self.pipeline.steps
            self.pipeline.steps = [
                s for s in original_steps if s.name in needed
            ]

        # 获取执行层级
        layers = self._get_execution_layers()

        if dry_run:
            self._print_dry_run(layers)
            return []

        self._print(f"\n{'='*60}")
        self._print(f"  TaskPilot - Pipeline: {self.pipeline.name}")
        self._print(f"  Steps: {len(self.pipeline.steps)} | "
                     f"Layers: {len(layers)} | "
                     f"Max Parallel: {self.pipeline.max_parallel}")
        self._print(f"{'='*60}\n")

        pipeline_start = datetime.now()

        # 按层级执行
        for layer_idx, layer in enumerate(layers):
            # 检查错误处理策略
            if self._should_stop():
                self._print(
                    f"\n[STOP] Pipeline stopped due to previous errors "
                    f"(on_error={self.pipeline.on_error!r})"
                )
                break

            # 检查是否需要串行执行
            can_parallel = any(
                self.pipeline.get_step(name) and self.pipeline.get_step(name).parallel
                for name in layer
            ) and len(layer) > 1

            if can_parallel and self.pipeline.max_parallel > 1:
                self._execute_layer_parallel(layer, layer_idx)
            else:
                self._execute_layer_sequential(layer, layer_idx)

        pipeline_end = datetime.now()
        total_duration = (pipeline_end - pipeline_start).total_seconds()

        self._print(f"\n{'='*60}")
        self._print(f"  Pipeline completed in {total_duration:.3f}s")
        self._print(f"{'='*60}\n")

        return self.results

    def _resolve_needed_steps(self, only_steps: List[str]) -> Set[str]:
        """解析需要执行的步骤及其所有依赖。

        Args:
            only_steps: 用户指定的步骤列表

        Returns:
            需要执行的步骤名集合
        """
        dag = self.build_dag()
        needed: Set[str] = set()

        def collect(name: str) -> None:
            """递归收集步骤及其依赖。"""
            if name in needed:
                return
            needed.add(name)
            for dep in dag.get(name, set()):
                collect(dep)

        for step_name in only_steps:
            collect(step_name)

        return needed

    def _should_stop(self) -> bool:
        """根据错误处理策略判断是否应该停止执行。

        Returns:
            如果应该停止则返回True
        """
        if self.pipeline.on_error == "stop":
            return any(r.status == "failed" for r in self.results)
        return False

    def _execute_layer_sequential(
        self, layer: List[str], layer_idx: int
    ) -> None:
        """串行执行一个层级的所有步骤。

        Args:
            layer: 该层级的步骤名列表
            layer_idx: 层级索引
        """
        for step_name in layer:
            step = self.pipeline.get_step(step_name)
            if step is None:
                continue

            # 检查依赖步骤的状态
            if not self._check_dependencies(step):
                result = ExecutionResult(
                    step_name=step.name,
                    status="skipped",
                    output="",
                    error="Dependency failed",
                )
                with self._lock:
                    self.results.append(result)
                    self.step_results[step.name] = result
                self._print_step_result(result)
                continue

            # 评估条件
            if step.condition and not self._evaluate_condition(
                step.condition, self.context
            ):
                result = ExecutionResult(
                    step_name=step.name,
                    status="skipped",
                    output="",
                    error="Condition not met",
                )
                with self._lock:
                    self.results.append(result)
                    self.step_results[step.name] = result
                self._print_step_result(result)
                continue

            # 执行步骤
            result = self._execute_step(step)
            with self._lock:
                self.results.append(result)
                self.step_results[step.name] = result

            # 保存输出变量
            if step.output_var:
                self.context[step.output_var] = result.status

            self._print_step_result(result)

    def _execute_layer_parallel(
        self, layer: List[str], layer_idx: int
    ) -> None:
        """并行执行一个层级的所有步骤。

        Args:
            layer: 该层级的步骤名列表
            layer_idx: 层级索引
        """
        self._print(f"  [Layer {layer_idx + 1}] Executing in parallel: "
                     f"{', '.join(layer)}")

        max_workers = min(self.pipeline.max_parallel, len(layer))

        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures: Dict[Any, str] = {}
            for step_name in layer:
                step = self.pipeline.get_step(step_name)
                if step is None:
                    continue

                # 检查依赖
                if not self._check_dependencies(step):
                    result = ExecutionResult(
                        step_name=step.name,
                        status="skipped",
                        output="",
                        error="Dependency failed",
                    )
                    with self._lock:
                        self.results.append(result)
                        self.step_results[step.name] = result
                    self._print_step_result(result)
                    continue

                # 评估条件
                if step.condition and not self._evaluate_condition(
                    step.condition, self.context
                ):
                    result = ExecutionResult(
                        step_name=step.name,
                        status="skipped",
                        output="",
                        error="Condition not met",
                    )
                    with self._lock:
                        self.results.append(result)
                        self.step_results[step.name] = result
                    self._print_step_result(result)
                    continue

                future = executor.submit(self._execute_step_with_context, step)
                futures[future] = step.name

            for future in as_completed(futures):
                step_name = futures[future]
                try:
                    result = future.result()
                    step = self.pipeline.get_step(step_name)
                    with self._lock:
                        self.results.append(result)
                        self.step_results[step.name] = result

                    # 保存输出变量
                    if step and step.output_var:
                        self.context[step.output_var] = result.status

                    self._print_step_result(result)
                except Exception as exc:
                    result = ExecutionResult(
                        step_name=step_name,
                        status="failed",
                        error=str(exc),
                    )
                    with self._lock:
                        self.results.append(result)
                        self.step_results[step_name] = result
                    self._print_step_result(result)

    def _execute_step_with_context(self, step: TaskStep) -> ExecutionResult:
        """在并行上下文中执行步骤（线程安全）。

        Args:
            step: 要执行的任务步骤

        Returns:
            执行结果
        """
        return self._execute_step(step)

    def _execute_step(self, step: TaskStep) -> ExecutionResult:
        """执行单个步骤。

        使用subprocess执行shell命令，支持环境变量注入、
        超时控制和重试机制。

        Args:
            step: 要执行的任务步骤

        Returns:
            执行结果对象
        """
        # 替换命令中的变量
        command = self._resolve_variables(step.command, self.context)

        if self.verbose:
            self._print(f"    [CMD] {command}")

        # 准备环境变量
        env = dict(step.env)
        # 替换环境变量值中的变量引用
        for key in env:
            env[key] = self._resolve_variables(env[key], self.context)

        start_time = datetime.now()
        last_error = ""
        last_output = ""
        actual_retry = 0

        for attempt in range(step.retry + 1):
            try:
                proc = subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=step.timeout,
                    env=env if env else None,
                )

                last_output = proc.stdout.strip()
                last_error = proc.stderr.strip()

                if proc.returncode == 0:
                    end_time = datetime.now()
                    duration = (end_time - start_time).total_seconds()
                    return ExecutionResult(
                        step_name=step.name,
                        status="success",
                        output=last_output,
                        error=last_error,
                        duration=duration,
                        timestamp=start_time.isoformat(),
                        start_time=start_time,
                        end_time=end_time,
                        retry_count=actual_retry,
                    )
                else:
                    last_error = last_error or f"Command exited with code {proc.returncode}"
                    actual_retry = attempt

            except subprocess.TimeoutExpired:
                end_time = datetime.now()
                duration = (end_time - start_time).total_seconds()
                return ExecutionResult(
                    step_name=step.name,
                    status="timeout",
                    output=last_output,
                    error=f"Command timed out after {step.timeout}s",
                    duration=duration,
                    timestamp=start_time.isoformat(),
                    start_time=start_time,
                    end_time=end_time,
                    retry_count=actual_retry,
                )
            except Exception as exc:
                last_error = str(exc)
                actual_retry = attempt

            if attempt < step.retry:
                wait_time = (attempt + 1) * 2
                self._print(
                    f"    [RETRY] Step '{step.name}' failed, "
                    f"retrying in {wait_time}s (attempt {attempt + 1}/{step.retry})"
                )
                time.sleep(wait_time)

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        return ExecutionResult(
            step_name=step.name,
            status="failed",
            output=last_output,
            error=last_error,
            duration=duration,
            timestamp=start_time.isoformat(),
            start_time=start_time,
            end_time=end_time,
            retry_count=actual_retry,
        )

    def _check_dependencies(self, step: TaskStep) -> bool:
        """检查步骤的所有依赖是否都已成功完成。

        Args:
            step: 要检查的任务步骤

        Returns:
            如果所有依赖都成功则返回True
        """
        for dep_name in step.depends_on:
            dep_result = self.step_results.get(dep_name)
            if dep_result is None:
                return False
            if dep_result.status != "success":
                if self.pipeline.on_error == "skip":
                    continue
                return False
        return True

    def _evaluate_condition(self, condition: str, context: Dict[str, str]) -> bool:
        """评估条件表达式。

        支持以下条件格式：
        - {{var}} == "value"  : 变量等于某个值
        - {{var}} != "value"  : 变量不等于某个值
        - {{var}} == success  : 检查步骤执行状态为成功
        - {{var}} == failed   : 检查步骤执行状态为失败
        - exists {{var}}      : 检查变量是否存在

        Args:
            condition: 条件表达式字符串
            context: 当前变量上下文

        Returns:
            条件评估结果
        """
        condition = condition.strip()

        # exists 检查
        exists_match = re.match(r"^exists\s+\{\{(\w+)\}\}$", condition)
        if exists_match:
            var_name = exists_match.group(1)
            return var_name in context and context[var_name] != ""

        # 等于比较
        eq_match = re.match(r'^\{\{(\w+)\}\}\s*==\s*"?(\w+)"?$', condition)
        if eq_match:
            var_name = eq_match.group(1)
            value = eq_match.group(2)
            actual = context.get(var_name, "")
            return actual == value

        # 不等于比较
        neq_match = re.match(r'^\{\{(\w+)\}\}\s*!=\s*"?(\w+)"?$', condition)
        if neq_match:
            var_name = neq_match.group(1)
            value = neq_match.group(2)
            actual = context.get(var_name, "")
            return actual != value

        # 带引号的等于比较
        eq_quoted = re.match(r'^\{\{(\w+)\}\}\s*==\s*"([^"]*)"$', condition)
        if eq_quoted:
            var_name = eq_quoted.group(1)
            value = eq_quoted.group(2)
            actual = context.get(var_name, "")
            return actual == value

        # 带引号的不等于比较
        neq_quoted = re.match(r'^\{\{(\w+)\}\}\s*!=\s*"([^"]*)"$', condition)
        if neq_quoted:
            var_name = neq_quoted.group(1)
            value = neq_quoted.group(2)
            actual = context.get(var_name, "")
            return actual != value

        # 变量引用被引号包裹的格式: "{{var}}" == "value"
        eq_quoted_var = re.match(r'^"\{\{(\w+)\}}"\s*==\s*"([^"]*)"$', condition)
        if eq_quoted_var:
            var_name = eq_quoted_var.group(1)
            value = eq_quoted_var.group(2)
            actual = context.get(var_name, "")
            return actual == value

        # 变量引用被引号包裹的格式: "{{var}}" != "value"
        neq_quoted_var = re.match(r'^"\{\{(\w+)\}}"\s*!=\s*"([^"]*)"$', condition)
        if neq_quoted_var:
            var_name = neq_quoted_var.group(1)
            value = neq_quoted_var.group(2)
            actual = context.get(var_name, "")
            return actual != value

        # 默认：如果条件非空则视为True
        self._print(f"    [WARN] Could not parse condition: {condition!r}, treating as True")
        return True

    def _resolve_variables(self, text: str, context: Dict[str, str]) -> str:
        """替换文本中的变量引用 {{var}}。

        将文本中所有 {{variable_name}} 格式的引用替换为上下文中
        对应变量的值。如果变量不存在，则替换为空字符串。

        Args:
            text: 包含变量引用的文本
            context: 变量上下文字典

        Returns:
            变量替换后的文本
        """
        def replacer(match: re.Match) -> str:
            """正则替换函数。"""
            var_name = match.group(1)
            return context.get(var_name, "")

        return re.sub(r"\{\{(\w+)\}\}", replacer, text)

    def _print(self, message: str) -> None:
        """线程安全的打印函数。

        Args:
            message: 要打印的消息
        """
        with self._print_lock:
            print(message)

    def _print_step_result(self, result: ExecutionResult) -> None:
        """打印单个步骤的执行结果。

        Args:
            result: 执行结果对象
        """
        status_icons = {
            "success": "\033[92m[OK]\033[0m",
            "failed": "\033[91m[FAIL]\033[0m",
            "skipped": "\033[93m[SKIP]\033[0m",
            "timeout": "\033[91m[TIMEOUT]\033[0m",
        }
        icon = status_icons.get(result.status, "[???]")
        retry_info = f" (retry: {result.retry_count})" if result.retry_count > 0 else ""
        self._print(
            f"  {icon} {result.step_name} - "
            f"{result.duration:.3f}s{retry_info}"
        )
        if self.verbose and result.output:
            for line in result.output.split("\n")[:10]:
                self._print(f"       | {line}")
            if len(result.output.split("\n")) > 10:
                self._print(f"       | ... ({len(result.output.split(chr(10)))} lines total)")
        if result.error and result.status in ("failed", "timeout"):
            for line in result.error.split("\n")[:5]:
                self._print(f"       ! {line}")

    def _print_dry_run(self, layers: List[List[str]]) -> None:
        """打印干运行（dry-run）执行计划。

        Args:
            layers: 执行层级列表
        """
        self._print(f"\n{'='*60}")
        self._print(f"  TaskPilot - DRY RUN: {self.pipeline.name}")
        self._print(f"{'='*60}\n")
        self._print(f"  Variables:")
        for key, value in sorted(self.context.items()):
            self._print(f"    {key} = {value}")
        self._print(f"\n  Execution Plan ({len(layers)} layers):\n")

        for idx, layer in enumerate(layers):
            parallel_marker = " (parallel)" if len(layer) > 1 else ""
            self._print(f"  Layer {idx + 1}{parallel_marker}:")
            for step_name in layer:
                step = self.pipeline.get_step(step_name)
                if step is None:
                    continue
                deps = f" <- [{', '.join(step.depends_on)}]" if step.depends_on else ""
                cond = f" (if: {step.condition})" if step.condition else ""
                retry = f" (retry: {step.retry})" if step.retry > 0 else ""
                self._print(f"    - {step.name}{deps}{cond}{retry}")
                self._print(f"      $ {step.command[:80]}{'...' if len(step.command) > 80 else ''}")

        self._print(f"\n  Error handling: {self.pipeline.on_error}")
        self._print(f"  Max parallel: {self.pipeline.max_parallel}")
        self._print(f"\n{'='*60}")
        self._print("  Dry run complete. No commands were executed.")
        self._print(f"{'='*60}\n")
