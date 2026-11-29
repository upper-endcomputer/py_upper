# 中文维护说明：验证应用边界及测试归属，保持应用与构建器导入隔离。
# 维护索引：docs/FILE_MAINTENANCE_INDEX.md
# 注释规范：docs/COMMENTING_GUIDE.md；修改行为时同步更新边界回归。
"""Integration between declarative app metadata and the launcher contract."""

from conftest import require_base

require_base()


def test_app_name_agrees_with_the_packaging_configuration(monkeypatch):
    """验证应用显示名与打包配置一致，并支持项目自定义名称。

    The name is written once, in app/pyproject.toml, and read from there."""
    from appbuild.config import app_name as packaged_app_name
    import os
    import subprocess
    import sys
    from appbuild.config import APP

    def source_name():
        env = dict(os.environ, PYTHONPATH=str(APP / "src"))
        return subprocess.check_output([sys.executable, "-c", "from utils.paths import app_name; print(app_name())"], env=env, text=True).strip()

    monkeypatch.delenv("APPBUILD_APP_NAME", raising=False)
    assert source_name() == packaged_app_name()

    # The launcher wins: a renamed executable still reports the configured name.
    monkeypatch.setenv("APPBUILD_APP_NAME", "Renamed Tool")
    assert source_name() == "Renamed Tool"



def test_selected_application_can_rename_entry_and_identity(tmp_path, monkeypatch):
    """The base consumes a file contract without depending on the example package."""
    from appbuild import config

    (tmp_path / "src" / "product").mkdir(parents=True)
    (tmp_path / "src" / "product" / "start.py").write_text("def main():\n    return 0\n", encoding="utf-8")
    project = tmp_path / "pyproject.toml"
    project.write_text('[project]\nname = "copied-product"\nversion = "1.0"\n[tool.appbuild]\nentry = "product/start.py"\n[tool.appbuild.app]\nname = "Copied Product"\nidentifier = "org.example.copied"\n', encoding="utf-8")
    monkeypatch.setattr(config, "APP", tmp_path)
    monkeypatch.setattr(config, "APP_CONFIG", project)
    assert config.entry_module() == "product.start"
    assert config.entry_source() == 'from product.start import main\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n'
    assert config.app_name() == "Copied Product"
    assert config.app_identifier() == "org.example.copied"
