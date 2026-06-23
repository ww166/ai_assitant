#!/usr/bin/env python3
"""v7 Helm chart YAML 语法验证脚本。

验证所有 Helm template 文件可被 Python yaml.safe_load 解析(确保 YAML 语法正确)。

Usage:
    python scripts/validate_helm.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import yaml


HELM_DIR = Path(__file__).parent.parent / "helm/v7"


def validate_yaml_files() -> tuple[int, int]:
    """验证所有 .yaml 文件。"""
    yaml_files = list(HELM_DIR.rglob("*.yaml")) + list(HELM_DIR.rglob("*.yml"))
    success = 0
    failed = 0

    for yaml_file in yaml_files:
        try:
            with open(yaml_file, "r", encoding="utf-8") as f:
                content = f.read()
            # Jinja 模板用占位符替换后验证(简化:仅检查语法)
            content_simple = content.replace("{{", "").replace("}}", "")
            list(yaml.safe_load_all(content_simple))
            print(f"  ✓ {yaml_file.relative_to(HELM_DIR.parent)}")
            success += 1
        except yaml.YAMLError as e:
            print(f"  ✗ {yaml_file.relative_to(HELM_DIR.parent)}: {e}")
            failed += 1
        except Exception as e:
            print(f"  ✗ {yaml_file.relative_to(HELM_DIR.parent)}: {e}")
            failed += 1

    return success, failed


def main() -> int:
    print(f"Validating Helm chart in {HELM_DIR}")
    print()

    if not HELM_DIR.exists():
        print(f"ERROR: {HELM_DIR} not found")
        return 1

    # 验证 Chart.yaml
    chart_yaml = HELM_DIR / "Chart.yaml"
    if not chart_yaml.exists():
        print(f"ERROR: Chart.yaml not found in {HELM_DIR}")
        return 1

    with open(chart_yaml, "r", encoding="utf-8") as f:
        chart = yaml.safe_load(f)

    required = ["apiVersion", "name", "version", "appVersion"]
    for key in required:
        if key not in chart:
            print(f"ERROR: Chart.yaml missing required key: {key}")
            return 1
    print(f"  ✓ Chart.yaml: name={chart['name']} version={chart['version']}")

    # 验证 values.yaml
    values_yaml = HELM_DIR / "values.yaml"
    if not values_yaml.exists():
        print(f"ERROR: values.yaml not found")
        return 1
    with open(values_yaml, "r", encoding="utf-8") as f:
        values = yaml.safe_load(f)
    print(f"  ✓ values.yaml: {len(values)} top-level keys")

    # 验证 templates
    success, failed = validate_yaml_files()
    print()
    print(f"Results: {success} passed, {failed} failed")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
