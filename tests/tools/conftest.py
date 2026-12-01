"""构建器测试显式建立每例上下文，应用独立测试不依赖此 fixture。"""
import pytest

from builder.config import BuildContext, use_context


@pytest.fixture(autouse=True)
def build_context():
    """隔离各测试的配置快照，避免前一用例的输入泄漏。"""
    with use_context(BuildContext.create()) as context:
        yield context
