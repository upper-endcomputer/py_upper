# 中文维护说明：验证应用边界及测试归属，保持应用与构建器导入隔离。
# 维护索引：docs/FILE_MAINTENANCE_INDEX.md
# 注释规范：docs/COMMENTING_GUIDE.md；修改行为时同步更新边界回归。
"""Integration between declarative app metadata and the launcher contract."""
import pytest



def test_app_name_agrees_with_the_packaging_configuration(monkeypatch):
    """验证应用显示名与打包配置一致，并支持项目自定义名称。

    The name is written once, in app/pyproject.toml, and read from there."""
    from builder.config import app_name as packaged_app_name
    import os
    import subprocess
    import sys
    from builder.config import app_dir

    def source_name():
        env = dict(os.environ, PYTHONPATH=str(app_dir() / "src"))
        return subprocess.check_output([sys.executable, "-c", "from utils.paths import app_name; print(app_name())"], env=env, text=True).strip()

    monkeypatch.delenv("BUILDER_APP_NAME", raising=False)
    assert source_name() == packaged_app_name()

    # The launcher wins: a renamed executable still reports the configured name.
    monkeypatch.setenv("BUILDER_APP_NAME", "Renamed Tool")
    assert source_name() == "Renamed Tool"



def test_selected_application_can_rename_entry_and_identity(tmp_path, monkeypatch):
    """The base consumes a file contract without depending on the example package."""
    from builder import config

    (tmp_path / "src" / "product").mkdir(parents=True)
    (tmp_path / "src" / "product" / "start.py").write_text("def main():\n    return 0\n", encoding="utf-8")
    project = tmp_path / "pyproject.toml"
    project.write_text('[project]\nname = "copied-product"\nversion = "1.0"\n[tool.builder]\nentry = "product/start.py"\n[tool.builder.app]\nname = "Copied Product"\nidentifier = "org.example.copied"\n', encoding="utf-8")
    with config.use_context(config.BuildContext(tmp_path, tmp_path / "build")):
        assert config.entry_module() == "product.start"
        assert config.entry_source() == 'from product.start import main\n\nif __name__ == "__main__":\n    raise SystemExit(main())\n'
        assert config.app_name() == "Copied Product"
        assert config.app_identifier() == "org.example.copied"


@pytest.mark.parametrize('content,expected', [
    ('[tool.builder.app] # comment\nname="Custom"', 'Custom'),
    ('tool.builder.app.name="\\u4e0a\\u4f4d\\u673a"', '上位机'),
    ('[tool.builder.app]\nname="""A \\"quoted\\" App"""', 'A "quoted" App'),
    ('[tool.builder.app]\nname="  Trimmed  "', 'Trimmed'),
    ('[tool.builder.app]', 'Upper'),
])
def test_source_and_packager_agree_on_toml_names(tmp_path, monkeypatch, content, expected):
    """源码与打包两侧独立读取相同文件契约，完整 TOML 语法保持相同语义。"""
    from builder import config
    from utils import paths
    (tmp_path / 'pyproject.toml').write_text(content, encoding='utf-8')
    monkeypatch.setattr(paths, '_project_root', lambda: tmp_path)
    monkeypatch.delenv(paths.APP_NAME_ENV, raising=False)
    with config.use_context(config.BuildContext(tmp_path, tmp_path / 'build')):
        assert paths.app_name() == config.app_name() == expected


@pytest.mark.parametrize('content', [
    '[tool.builder.app]\nname=""', '[tool.builder.app]\nname=42',
    '[tool.builder.app]\nname="../other"', '[tool.builder]\napp=true',
])
def test_source_and_packager_reject_invalid_names(tmp_path, monkeypatch, content):
    """坏配置不能在一侧回退默认或强转字符串，另一侧却报错。"""
    from builder import config
    from utils import paths
    (tmp_path / 'pyproject.toml').write_text(content, encoding='utf-8')
    monkeypatch.setattr(paths, '_project_root', lambda: tmp_path)
    monkeypatch.delenv(paths.APP_NAME_ENV, raising=False)
    with config.use_context(config.BuildContext(tmp_path, tmp_path / 'build')):
        with pytest.raises(RuntimeError, match=r'\[tool\.builder\.app\]'):
            config.app_name()
    with pytest.raises(ValueError, match=r'\[tool\.builder\.app\]'):
        paths.app_name()
