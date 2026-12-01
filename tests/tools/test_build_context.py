"""验证同进程多应用选择、异常恢复及跨线程上下文隔离。"""
from concurrent.futures import ThreadPoolExecutor
import os

import pytest
from builder.config import BuildContext, use_context, app_dir, lock_path, current_context


def test_cli_selects_multiple_apps_without_child_process(tmp_path, monkeypatch):
    """CLI 导入后按每次参数选择应用，锁模式不泄漏到下一次。"""
    import build
    observed = []
    monkeypatch.setattr(build, '_doctor', lambda target: observed.append((app_dir(), current_context().locked, lock_path())) or 0)
    def reject_child(*args, **kwargs):
        pytest.fail('application switching must not launch a child process')
    monkeypatch.setattr(build.subprocess, 'run', reject_child)
    before = dict(os.environ)
    first, second = tmp_path / 'first', tmp_path / 'second'
    assert build.main(['--doctor', '--app', str(first), '--locked']) == 0
    assert build.main(['--doctor', '--app', str(second)]) == 0
    assert observed == [(first, True, first / 'builder.lock.json'), (second, False, second / 'builder.lock.json')]
    assert dict(os.environ) == before


def test_context_restores_after_exception_and_isolates_threads(tmp_path):
    """上下文只属于调用作用域，不污染嵌套调用或其他线程。"""
    first = BuildContext(tmp_path / 'first', tmp_path / 'build1')
    second = BuildContext(tmp_path / 'second', tmp_path / 'build2')
    before = app_dir()
    def selected(context):
        with use_context(context):
            return app_dir()
    with use_context(first):
        with pytest.raises(ValueError), use_context(second):
            assert app_dir() == second.app
            raise ValueError('probe')
        assert app_dir() == first.app
        with ThreadPoolExecutor(2) as pool:
            assert list(pool.map(selected, [first, second])) == [first.app, second.app]
    assert app_dir() == before


def test_build_configuration_is_a_snapshot(tmp_path):
    """同一构建不能混用编辑前后配置；下次构建应读取新配置。"""
    from builder.config import app_name, load_app_config, config_bytes
    project = tmp_path / 'pyproject.toml'
    project.write_text('[tool.builder.app]\nname="First"\n')
    with use_context(BuildContext(tmp_path, tmp_path / 'build')):
        assert app_name() == 'First'
        original = config_bytes()
        project.write_text('[tool.builder.app]\nname="Second"\n')
        load_app_config()['tool']['builder']['app']['name'] = 'Mutated'
        assert app_name() == 'First'
        assert config_bytes() == original
    with use_context(BuildContext(tmp_path, tmp_path / 'build')):
        assert app_name() == 'Second'
