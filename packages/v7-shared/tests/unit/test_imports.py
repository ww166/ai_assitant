"""测试 v7-shared 包可正常导入。"""

from __future__ import annotations


def test_package_importable() -> None:
    """包可被导入且 __version__ 存在。"""
    import v7_shared

    assert hasattr(v7_shared, "__version__")
    assert v7_shared.__version__ == "7.0.0"


def test_subpackage_paths_exist() -> None:
    """包内子模块路径符合预期。"""
    import v7_shared

    assert v7_shared.__file__ is not None
    assert v7_shared.__file__.endswith("__init__.py")