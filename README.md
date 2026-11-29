# py_upper

面向 Windows、macOS、Linux 的独立 Python 应用构建与交付工具。成品自带 CPython，用户无需安装 Python。当前开发线 **0.17.37**。

构建链路：应用源码与配置 → 目标 runtime/SDK/wheels → Cython 与 native 编译 → 候选包组装与裁剪 → 静态检查、目标 import、launcher smoke → 发布到 `dist/`。

## 快速开始

构建工具需要 Python 3.8–3.13，以及目标平台的 C/C++ 编译工具；安全解包需要带 `tarfile.data_filter` 更新的 Python。先复制配置模板：

```bash
python -c "import shutil; shutil.copyfile('app/pyproject.toml.example', 'app/pyproject.toml')"
python tools/build.py --doctor
```

模板的 `[project].dependencies` 为空。运行仓库示例 GUI 时，先在本地配置中声明适合目标 Python 和平台的 `PySide6`；串口、BLE、异步入口按实际使用声明 `pyserial`、`bleak`、`qasync`。自有应用只声明自己的依赖。

```bash
python tools/build.py
python tools/build.py --run
# 接入自己的应用：目录含 pyproject.toml、src/ 与可选资源
python tools/build.py --app /path/to/app
```

构建器安装目标 wheel；源码开发环境的依赖需另行安装。改应用名或需要清理重建时，依次执行 `python tools/build.py --clean` 和 `python tools/build.py`；clean 本身不构建。

## 输出与平台

成品位于 `dist/`：Windows/Linux 是应用目录，macOS 是 `.app`。分发整个成品，不单独复制 launcher。应用配置决定产品名、版本、依赖和入口；构建器提交与配置摘要另记在 `build-info.json`。

| 平台 | 构建目标 | 当前 CI GUI 检查 |
| --- | --- | --- |
| Windows | x86、x64、ARM64 | x64/ARM64 headless；x86 无 GUI run |
| macOS | Intel、ARM64 | headless readiness |
| Linux | x86_64、ARM64 | x86_64 headless；ARM64 integration 不带 --run，但发行 job 解包 TGZ/DEB 后执行 offscreen GUI |

CI 的构建与 headless 检查不代替正式签名、公证、真实桌面或安装升级验收。应用源码默认 Cython 化；第三方 wheel 保持原形。egg 增加直接读取成本，不承担密钥保管或授权安全职责。

## 开发与验证

```bash
python -m pytest -q
# 需要本机编译器，显式启用真实构建 E2E
# Linux/macOS:
BUILDER_E2E=1 python -m pytest tests/tools/test_e2e_local.py -q
```

根 `pytest.ini` 是唯一配置，`testpaths = tests`。`tests/app/` 保存应用测试和 fake Qt helper，`tests/tools/` 保存基座测试，launcher 专属模块在 `tests/tools/builder/`。根 `tests/conftest.py` 提供固定路径，不导入 builder。分别运行 `python -m pytest tests/app`、`python -m pytest tests/tools`；完整运行 `python -m pytest`。独立应用门禁只复制 app 与 tests/app，不使用缺基座 skip。详见 [测试布局](docs/TEST_LAYOUT.md)。构建实现包为中性名称 `tools/builder`；配置统一使用 `[tool.builder]`，环境变量使用 `BUILDER_*`，不提供旧版本兼容层。同一工作区构建使用互斥锁；多应用并行需要独立工作区。候选包通过检查后才替换旧包，发布不保证断电事务恢复。

## 文档入口

- [中文注释规范](docs/COMMENTING_GUIDE.md)与[逐文件维护索引](docs/FILE_MAINTENANCE_INDEX.md)。

- [开发指南](docs/DEVELOPMENT_GUIDE.md)：环境准备、开发与排错。
- [配置与构建参考](docs/CONFIGURATION_REFERENCE.md)：应用名、目标 Python、第三方依赖、native 闭包、Qt 裁剪、egg、部署和详细配置。
- [架构](docs/ARCHITECTURE.md)：工具与示例的分层边界。
- [发布与异步生命周期](docs/RELEASE_AND_ASYNC.md)：Linux 安装包、签名与桌面验收。
- [优化评估](docs/OPTIMIZATION_REVIEW.md)与[实施记录](docs/OPTIMIZATION_IMPLEMENTATION.md)：问题证据、完成情况和验证边界。
- [收尾实测](docs/OPTIMIZATION_CLOSEOUT.md)：合并模式、Qt 输入、Linux 发布和未关闭验收项。
- [变更记录](CHANGELOG.md)与[历史记录](HISTORY.md)。


### 应用层边界

复刻项目只修改 `app/`：在 `app/pyproject.toml.example` 维护发行包名、产品名、identifier、入口及依赖，再复制为同目录的本机 `pyproject.toml`。`tool.builder.entry` 相对 `app/src`，可改为自己的包入口（必须导出返回退出码的 `main()`）；窗口标题来自 `tool.builder.app.name`。源码模式没有本机配置时读取 example，打包模式仍要求显式本机配置。

`tests/app` 不导入构建器，单独运行 `python -m pytest tests/app`；完整基座回归运行根目录 `python -m pytest`。资源放 `app/resources`，运行时通过 `BUILDER_HOME`、`BUILDER_APP_NAME` 接收 launcher 信息；不要从应用导入 `tools/builder`。边界细节见 [解耦设计](docs/APP_LAYER_DESIGN.md)。

`python tools/build.py --verify` 仅静态检查现有产物；目标 import 与 launcher smoke 属于构建流程，GUI readiness 属于 `--run`。旧命名迁移要求见 [CHANGELOG](CHANGELOG.md)，本地 TOML 与启动/CI 环境需同步手工更新并重建。

构建器只读取 `[tool.builder]`；其他工具表按普通未知 TOML 段忽略，没有专用识别、拒绝或迁移逻辑。缺失的新配置项使用现有默认值，之后仍可能因普通构建前提不满足而失败。
