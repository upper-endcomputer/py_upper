"""Integration between declarative app metadata and the launcher contract."""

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


