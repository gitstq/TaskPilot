"""
TaskPilot 内置模板模块

提供多种预置管道模板，方便用户快速开始使用。
"""

from typing import Dict


TEMPLATES: Dict[str, Dict[str, str]] = {
    "basic": {
        "name": "basic",
        "description": "基础任务编排模板 - 展示基本的多步骤顺序执行",
        "content": """\
name: basic-pipeline
variables:
  work_dir: /tmp/taskpilot-demo
  greeting: Hello from TaskPilot

on_error: stop
max_parallel: 2

steps:
  - name: setup
    command: mkdir -p {{work_dir}}
    timeout: 30

  - name: greet
    command: echo "{{greeting}}"
    depends_on: [setup]

  - name: create-file
    command: echo "TaskPilot demo file" > {{work_dir}}/demo.txt
    depends_on: [setup]

  - name: read-file
    command: cat {{work_dir}}/demo.txt
    depends_on: [create-file]
    output_var: file_content

  - name: cleanup
    command: rm -rf {{work_dir}}
    depends_on: [read-file]
""",
    },
    "ci-cd": {
        "name": "ci-cd",
        "description": "CI/CD流水线模板 - 模拟完整的持续集成与部署流程",
        "content": """\
name: ci-cd-pipeline
variables:
  project_dir: /tmp/ci-cd-demo
  build_env: production
  app_name: my-app
  version: "1.0.0"

on_error: continue
max_parallel: 4

steps:
  - name: init
    command: mkdir -p {{project_dir}}/src {{project_dir}}/build {{project_dir}}/test-reports
    timeout: 30

  - name: lint
    command: echo "Running linter on {{app_name}} v{{version}}..."
    depends_on: [init]
    parallel: true

  - name: type-check
    command: echo "Running type checker..."
    depends_on: [init]
    parallel: true

  - name: unit-test
    command: echo "Running unit tests..." && sleep 1 && echo "15 tests passed, 0 failed"
    depends_on: [init]
    parallel: true
    output_var: test_result
    timeout: 120

  - name: build
    command: echo "Building {{app_name}} v{{version}} for {{build_env}}..." && echo "Build complete at {{project_dir}}/build/"
    depends_on: [lint, type-check, unit-test]
    condition: "{{test_result}}" != ""
    output_var: build_result
    timeout: 300

  - name: integration-test
    command: echo "Running integration tests..." && sleep 1 && echo "All integration tests passed"
    depends_on: [build]
    timeout: 180

  - name: package
    command: echo "Packaging {{app_name}}-{{version}}-{{build_env}}.tar.gz"
    depends_on: [integration-test]

  - name: deploy-staging
    command: echo "Deploying to staging environment..."
    depends_on: [package]
    env:
      DEPLOY_TARGET: staging
      DEPLOY_USER: deployer

  - name: smoke-test
    command: echo "Running smoke tests on staging..."
    depends_on: [deploy-staging]
    timeout: 60

  - name: deploy-production
    command: echo "Deploying {{app_name}} v{{version}} to production!"
    depends_on: [smoke-test]
    env:
      DEPLOY_TARGET: production
      DEPLOY_USER: deployer

  - name: notify
    command: echo "Deployment complete! {{app_name}} v{{version}} is live."
    depends_on: [deploy-production]
""",
    },
    "data-pipeline": {
        "name": "data-pipeline",
        "description": "数据处理管道模板 - 展示数据提取、转换、加载流程",
        "content": """\
name: data-pipeline
variables:
  data_dir: /tmp/data-pipeline
  source_url: https://example.com/data
  output_format: csv
  batch_size: "1000"

on_error: continue
max_parallel: 3

steps:
  - name: prepare
    command: mkdir -p {{data_dir}}/raw {{data_dir}}/processed {{data_dir}}/output
    timeout: 30

  - name: extract-data
    command: echo "Extracting data from {{source_url}}..." && echo "id,name,value\\n1,alice,100\\n2,bob,200\\n3,charlie,300" > {{data_dir}}/raw/data.csv
    depends_on: [prepare]
    timeout: 120
    output_var: extract_status
    retry: 3

  - name: validate-schema
    command: echo "Validating data schema..." && echo "Schema validation passed: 3 rows, 3 columns"
    depends_on: [extract-data]
    condition: "{{extract_status}}" != ""

  - name: clean-data
    command: echo "Cleaning data: removing duplicates, handling missing values..."
    depends_on: [validate-schema]

  - name: transform-data
    command: echo "Transforming data to {{output_format}} format (batch_size={{batch_size}})..."
    depends_on: [clean-data]
    output_var: transform_result

  - name: aggregate-stats
    command: echo "Computing aggregations..." && echo "Total records: 3, Sum: 600, Avg: 200"
    depends_on: [clean-data]
    parallel: true

  - name: generate-report
    command: echo "Generating summary report..." && echo "Report saved to {{data_dir}}/output/report.txt"
    depends_on: [aggregate-stats, transform-data]

  - name: load-output
    command: echo "Loading processed data to output directory..." && cp {{data_dir}}/raw/data.csv {{data_dir}}/output/final.csv
    depends_on: [generate-report]

  - name: cleanup-temp
    command: echo "Cleaning up temporary files..."
    depends_on: [load-output]
""",
    },
    "multi-env": {
        "name": "multi-env",
        "description": "多环境部署模板 - 支持开发、测试、生产多环境配置",
        "content": """\
name: multi-env-deploy
variables:
  app_name: taskpilot-app
  version: "2.0.0"
  dev_host: dev.example.com
  staging_host: staging.example.com
  prod_host: prod.example.com
  deploy_dir: /tmp/deployments

on_error: continue
max_parallel: 3

steps:
  - name: init
    command: mkdir -p {{deploy_dir}}/{dev,staging,prod}
    timeout: 30

  - name: build-dev
    command: echo "Building for development..." && echo "dev-{{app_name}}-{{version}}" > {{deploy_dir}}/dev/artifact.txt
    depends_on: [init]
    parallel: true
    env:
      NODE_ENV: development

  - name: build-staging
    command: echo "Building for staging..." && echo "staging-{{app_name}}-{{version}}" > {{deploy_dir}}/staging/artifact.txt
    depends_on: [init]
    parallel: true
    env:
      NODE_ENV: staging

  - name: build-prod
    command: echo "Building for production..." && echo "prod-{{app_name}}-{{version}}" > {{deploy_dir}}/prod/artifact.txt
    depends_on: [init]
    parallel: true
    env:
      NODE_ENV: production

  - name: test-dev
    command: echo "Testing dev build on {{dev_host}}..." && echo "Dev tests passed"
    depends_on: [build-dev]
    parallel: true

  - name: test-staging
    command: echo "Testing staging build on {{staging_host}}..." && echo "Staging tests passed"
    depends_on: [build-staging]
    parallel: true

  - name: security-scan
    command: echo "Running security scan on production build..." && echo "No vulnerabilities found"
    depends_on: [build-prod]
    timeout: 180

  - name: deploy-dev
    command: echo "Deploying to {{dev_host}}..."
    depends_on: [test-dev]
    env:
      TARGET_HOST: "{{dev_host}}"

  - name: deploy-staging
    command: echo "Deploying to {{staging_host}}..."
    depends_on: [test-staging]
    env:
      TARGET_HOST: "{{staging_host}}"

  - name: deploy-prod
    command: echo "Deploying to {{prod_host}}..."
    depends_on: [security-scan]
    env:
      TARGET_HOST: "{{prod_host}}"

  - name: verify-all
    command: echo "Verifying all deployments..." && echo "All environments verified successfully"
    depends_on: [deploy-dev, deploy-staging, deploy-prod]

  - name: notify-team
    command: echo "Deployment complete: {{app_name}} v{{version}} deployed to all environments"
    depends_on: [verify-all]
""",
    },
}


def get_template_names() -> list:
    """获取所有可用模板名称列表。

    Returns:
        list: 模板名称列表
    """
    return list(TEMPLATES.keys())


def get_template(name: str) -> Dict[str, str]:
    """根据名称获取模板内容。

    Args:
        name: 模板名称

    Returns:
        Dict[str, str]: 包含 name, description, content 的字典

    Raises:
        ValueError: 当模板名称不存在时
    """
    if name not in TEMPLATES:
        available = ", ".join(get_template_names())
        raise ValueError(f"Unknown template '{name}'. Available: {available}")
    return TEMPLATES[name]


def list_templates() -> list:
    """列出所有可用模板及其描述。

    Returns:
        list: 包含模板信息的字典列表
    """
    return [
        {"name": t["name"], "description": t["description"]}
        for t in TEMPLATES.values()
    ]
