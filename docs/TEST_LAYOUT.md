# 测试与 CI

根 pytest.ini 是唯一测试配置。根 conftest.py 按 Git 项目文件归属发现测试，包含未跟踪新增文件，不按目录白名单过滤；忽略的缓存和产物不参与收集。
应用测试位于 tests/app，基座测试位于 tests/tools，launcher/native 测试位于 tests/tools/launcher，标准库字节码测试位于 tests/tools。tests/conftest.py 提供路径，tests/app/qt_fakes.py 提供 fake Qt，tests/tools/conftest.py 为每个构建测试建立独立 BuildContext；fake 不能替代真实 Qt。

## 本地命令

使用安装了 pytest、setuptools、wheel、Cython、PyYAML 的开发解释器；coverage 和 Ruff 是额外质量工具。虚拟环境及临时产物放仓库外，不创建仓库内 .tmp。

```bash
python -m pytest -q
python -m pytest tests/app -q
python -m pytest tests/tools -q
python tools/check_app_tests.py
python tools/check_comments.py
ruff check --isolated --select E9,F app/src tools tests conftest.py
BUILDER_E2E=1 python -m pytest tests/tools/test_e2e_local.py -q
```

Windows PowerShell 启用 E2E 使用 `$env:BUILDER_E2E="1"`，再运行相同 pytest 命令。E2E 需要本机编译器及目标工具；Linux 原生重定位测试另需 patchelf。Windows 专属测试在其他平台跳过，Qt 未安装时 GUI 用例跳过。
独立应用门禁只复制 app 与 tests/app，不携带 tools/launcher；禁止用缺基座 skip 掩盖耦合。收集回归核对磁盘模块与 collect-only 结果、重复 node id 和应用/工具集合。

覆盖采集前必须将 COVERAGE_FILE 设置为仓库外的绝对文件路径，不依赖仓库配置文件。然后执行：

```bash
python -m coverage run --branch --source=app/src,tools -m pytest -q
python -m coverage report
```

覆盖只统计实际运行的 Python；隔离解释器、C++/Cython 成品及独立入口不保证自动纳入。行覆盖和分支覆盖分别报告，不把混合百分比叫行覆盖。

## CI 契约

[validate.yml](../.github/workflows/validate.yml) 对 push、PR、手动与定时触发执行完整链路，不设分支、tag、路径过滤。
scope 从官方安装清单生成宿主版本矩阵（含预发布），从 PySide6 元数据选择兼容 runtime；结果以该次 job 输出为准，不在文档固定最新版本。
scope 执行 Ruff 0.17.6 的 E9,F 门禁；不覆盖 E402、全量风格规则或静态类型检查。当前没有 mypy/pyright 门禁。
CI 应用依赖限于 Qt 与可选 qasync，不预装串口、BLE 等业务库；Windows x86 无 Qt wheel，只验证无第三方依赖的工具链与模板打包。
版本腿执行全量测试、注释检查和独立应用副本；原生矩阵执行测试、E2E、doctor、构建与所选 GUI smoke。Linux ARM64 生成 TGZ/DEB 并解包验证；七目标清单汇总后由 CI / required 阻断失败。
没有项目 concurrency group/max-parallel，fail-fast=false；实际并发由平台容量决定。定时触发从默认分支读取工作流。
GUI offscreen、mock 签名与安装包生成不替代真实桌面、正式证书、公证、安装升级卸载验收。
