# py_upper

面向 Windows、macOS、Linux 的独立 Python 应用构建与交付工具。成品自带 CPython，用户无需安装 Python。当前开发线 **0.17.37**。

构建链路：应用源码与配置 → 目标 runtime/SDK/wheels → Cython 与 native 编译 → 候选包组装与裁剪 → 静态检查、目标 import、launcher smoke → 发布到 `dist/`。

## 快速开始

构建工具的当前实测矩阵为 Python 3.8–3.15.2（不声明任意版本均支持），以及目标平台的 C/C++ 编译工具；安全解包需要带 `tarfile.data_filter` 更新的 Python。首次使用时复制配置模板（已有本机配置时不要覆盖）：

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

| 平台 | 构建目标 | CI 配置的 GUI 检查（不代表本次已运行） |
| --- | --- | --- |
| Windows | x86、x64、ARM64 | x64/ARM64 headless；x86 无 GUI run |
| macOS | Intel、ARM64 | headless readiness |
| Linux | x86_64、ARM64 | x86_64 headless；ARM64 integration 不带 --run，但发行 job 解包 TGZ/DEB 后执行 offscreen GUI |

Windows/macOS/Linux 原生构建已有远端 CI 验收证据，具体运行链接与验证边界见下文。CI 的构建与 headless 检查不代替正式签名、公证、真实桌面或安装升级验收。应用源码默认 Cython 化；第三方 wheel 保持原形。egg 增加直接读取成本，不承担密钥保管或授权安全职责。

## 开发与验证

```bash
python -m pytest -q
python tools/check_comments.py
python tools/build.py --verify
# 需要本机编译器，显式启用真实构建 E2E
# Linux/macOS:
BUILDER_E2E=1 python -m pytest tests/tools/test_e2e_local.py -q
```

根 `pytest.ini` 是唯一配置，`testpaths = tests`。`tests/app/` 保存应用测试和 fake Qt helper，`tests/tools/` 保存基座测试，launcher 专属模块在 `tests/tools/builder/`。根 `tests/conftest.py` 提供固定路径，不导入 builder。分别运行 `python -m pytest tests/app`、`python -m pytest tests/tools`；完整运行 `python -m pytest`。独立应用门禁只复制 app 与 tests/app，不使用缺基座 skip。详见 [测试布局](docs/TEST_LAYOUT.md)。构建实现包为中性名称 `tools/builder`；配置统一使用 `[tool.builder]`，环境变量使用 `BUILDER_*`，不提供旧版本兼容层。同一工作区构建使用互斥锁；多应用并行需要独立工作区。候选包通过检查后才替换旧包，发布不保证断电事务恢复。

## 加解密、签名与发布边界

默认 `[tool.builder.egg].enabled = true`：`egg.pack_egg()` 将应用代码打成 `bundle/builder.dat`，使用 SHAKE-256 密钥流 XOR 和认证标签；launcher 的 C++ reader 先验标签再解密，把已认证 payload 交给 Python loader。Windows 的 `auto` 后端在 `_memimporter` 可用时走内存加载，否则回退 extract；Linux/macOS 使用私有明文缓存。缓存复用默认校验成员 SHA-256。旧 v1 和普通 ZIP 已有意删除支持，只接受 MAGIC2；`--no-egg` 可关闭归档封装。

密钥可由 `[tool.builder.egg].key_hex` 或 `--egg-key` 指定，至少 16 字节且须为完整的十六进制字节对。密钥以可还原掩码嵌入 launcher，构建 staging 的 `egg.json` 也记录实际密钥。它不能保管业务秘密；应用层没有 keyring、DPAPI、Keychain 或 safeStorage 凭据存储服务。详见[加密 egg 契约](docs/CONFIGURATION_REFERENCE.md#加密-egg默认开启)。

`--release` 调用独立发布链：Windows 需要 `signtool` 和 `BUILDER_SIGN_CERT`；macOS 需要签名 identity，可选公证 profile；Linux 生成安装归档及 SHA256 清单，没有内置发行版包签名。签名测试使用 mock，不能代替真实证书验收。

```bash
# Linux 原生宿主；省略 --target 时使用宿主目标
python tools/build.py --release --linux-format TGZ --linux-format DEB
```

TGZ/DEB 位于 `dist/releases/<target>/`。TGZ 解压后从 `opt/<应用名>/` 运行；DEB/RPM 的安装、卸载与升级须在对应发行版验证。本仓库不生成 Windows MSI 或 macOS DMG/PKG。工具要求及安装树见[发布契约](docs/RELEASE_AND_ASYNC.md)。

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

命名迁移还包括 `builder.lock.json`、`builder_bundles` 和缓存命名空间；旧缓存不迁移，需重建整套产物。工作区互斥锁仍为 `.tmp/build.lock`（POSIX flock / Windows msvcrt），不能与输入锁文件混淆。PowerShell 启用 E2E 时使用 `$env:BUILDER_E2E="1"`，再运行同一 pytest 命令。


### CI 验证频率

日常 develop push/PR 运行 Python 3.8–3.15 每版全量 pytest 与独立应用副本测试，门禁为 `CI / required`。
全部七平台产物、Windows Py3.8 兼容包及 SHA-256 汇总保留在手动、tag、nightly 和 CI 配置变更的完整验证中；发布前必须通过完整验证。
nightly 需 workflow 存在于默认分支 main，当前 develop 部署不自动启用 main 的定时任务。详见 [开发指南](docs/DEVELOPMENT_GUIDE.md#11-验证与-ci)。

八个版本各自上传全量测试的 JUnit、pytest 日志和应用副本日志。平台、可选 GUI 和显式 E2E 条件用例的未执行项会单列；完整原生构建继续承担真实 E2E 和目标 runtime 验证。构建工具不声明任意 Python 均支持；具体版本是否已验证，以矩阵和真实运行证据为准。应用模板不写 `requires-python`，不以元数据限定版本；依赖与实际验证结果仍约束可用范围。


Python 新版本接入：从 [actions/python-versions 稳定版清单](https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json) 排除 alpha/beta/rc，仅采用 stable=true 的正式版本。本轮查得最新稳定版 **3.15.2**，显式矩阵为 **3.8、3.9、3.10、3.11、3.12、3.13、3.14、3.15.2**。[Qt6.12 与 Python3.15.2 完整验收](https://github.com/upper-endcomputer/py_upper/actions/runs/46230001006) 的终态与逐版 JUnit 为验收依据。

新增 Python 次版本时只加一条 `matrix.python-version` 项，复用完整测试树、独立应用副本和证据上传；先检查 runner 预编译包，再修复真实兼容问题并验收完整 CI。不要把浮动 `3.x` 放入 develop 必需门禁；若第三方依赖阻塞，先说明包版本和替代方案，再批准升级，不能删腿或允许失败。原生宿主、汇总和注释门禁统一引用 PYTHON_STABLE（本次核实为 3.15.2）；打包目标 runtime 与宿主独立，目标依赖的真实版本限制必须单独审计。历史审计的版本与run链接保留用于复现，不作为当前覆盖说明。

本轮限制重审：workflow 的 `PYTHON_STABLE` 是经官方稳定清单核实的唯一精确版本来源，矩阵末项使用 YAML alias，native/aggregate 与注释门禁引用同一值；升级时更新此值并追加新 minor，避免多处漂移。job 超时放宽至托管 runner 的 360 分钟上限。GUI 依赖升级为 PySide6 6.12.0（Essentials 强制匹配 shiboken6 6.12.0），默认 CI 目标跟随 `PYTHON_STABLE`；Windows 3.8 回归仍用 PySide2，x86 仍验证 pyserial/32位工具链，不能声称支持 Qt6 GUI。PySide6 6.12 wheel 要求 Python `>=3.10,<3.16`、macOS ≥14；已接受 Qt6 GUI 产物最低 macOS ≥14；macOS13托管runner已退役，未做实机验证，不声明支持。仅 Qt pin 获准升级，其它依赖约束保持原样。


### 已确定的支持边界

构建宿主当前验证矩阵覆盖 **Python 3.8–3.15.2**，各版本执行完整测试树与独立应用副本。项目声明已取消 3.8 下限，但固定的 `Cython>=3.1,<3.3` 要求 Python ≥3.8，因此 **Python 3.7 不在支持范围，本轮不追溯支持**。未来若要支持 3.7，需更换 Cython 方案并重新验收，属于尚未批准的独立变更。

**Qt6 GUI 产物最低系统已确定为 macOS ≥14**，保持 PySide6/shiboken6 6.12.0；这是 wheel 的系统要求。[macOS 13 托管 runner 已退役](https://github.blog/changelog/2025-09-19-github-actions-macos-13-runner-image-is-closing-down/)，未进行 macOS 13 实机验证，也不声明支持 macOS 13。macOS 15 runner 的成功不能替代 macOS 14 最低系统实机验收。

“不限制”不等于没有外部边界：

| 外部约束 | 当前边界 |
| --- | --- |
| Runner 可用性 | 依赖 GitHub 当前提供的 OS/架构镜像与解释器预编译包；退役镜像不算已验证 |
| Wheel 系统要求 | Qt6 macOS ≥14；Linux wheel 分别要求 manylinux_2_34（x64）/manylinux_2_39（ARM64）；无 Windows x86 Qt6 wheel |
| 依赖 Requires-Python | 固定 Cython 要求 ≥3.8；PySide6/shiboken6 6.12.0 要求 `>=3.10,<3.16`，属于目标 GUI 依赖约束 |
| Artifact 保留期 | 公开仓库上限 90 天，仍受平台/仓库设置约束，不是无限保留 |
| Pending 队列 | 同一 concurrency group 的 `queue: max` 最多 100 个 pending；满后平台会取消新增排队运行 |

上述两项支持决定已落实，不再作为待用户决定事项；既有 Windows Py3.8/PySide2 与 x86 工具链专项继续保留。


### 第9轮策略变更（验收中）

取消项目的分支/tag/路径触发过滤，push/PR均进入完整验证；取消串行concurrency group，使用GitHub账户并发配额。依赖声明不再钉住pip、pytest、Cython、tomli及CI应用依赖版本，解析器仍须遵守包的Requires-Python和wheel平台标签。旧的“固定Cython区间、不追Python3.7、仅稳定版本”政策由本轮新要求替代。

官方清单存在Ubuntu22.04的Python3.7与3.16.0-alpha.2安装包，本轮加入强制测试，不代表已通过。既有3.8–3.15.2腿保留；所有版本仍跑完整tests和应用副本，失败不得skip或允许失败。Qt6当前上游Requires-Python仍为>=3.10,<3.16，默认GUI目标暂为可解析的3.15.2；这是依赖兼容范围，不代表宿主测试上界。最终成功或阻塞以本轮CI证据为准。
