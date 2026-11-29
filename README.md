# py_upper

面向 Windows、macOS、Linux 的独立 Python 应用构建与交付工具。成品自带 CPython，用户无需安装 Python。当前开发线 **0.17.37**。

构建链路：应用源码与配置 → 目标 runtime/SDK/wheels → Cython 与 native 编译 → 候选包组装与裁剪 → 静态检查、目标 import、launcher smoke → 发布到 `dist/`。

## 快速开始

构建工具的版本矩阵从官方可安装清单生成（包含预发布，验收状态见下文）（不声明任意版本均支持），以及目标平台的 C/C++ 编译工具；安全解包需要带 `tarfile.data_filter` 更新的 Python。首次使用时复制配置模板（已有本机配置时不要覆盖）：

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

构建器安装目标 wheel；源码开发环境的依赖需另行安装。改应用名或需要清理重建时，依次执行 `python tools/build.py --clean` 和 `python tools/build.py`；clean 本身不构建，也不删除 `dist/`。

中间产物统一使用 `BUILDER_BUILD_ROOT`，默认 `${TMPDIR:-/tmp}/py_upper-build`；相对路径以仓库根解析，绝对路径原样使用。例如 `BUILDER_BUILD_ROOT=/persistent/py_upper-cache python tools/build.py --run`。`--clean` 只删除该根，拒绝系统根、仓库根/祖先、用户主目录及 dist 发布树。`dist/Upper/` 和 `dist/releases/<target>/` 仍在仓库内。旧仓库 `build/` 不自动迁移或删除；多工作区默认共享缓存根，会互斥运行，需要并行时指定不同根。

`/tmp` 是易失缓存：宿主重启或容器重建可能清空；普通容器 restart 是否保留取决于存储配置，不能依赖它持久化。需要跨重启复用时把 `BUILDER_BUILD_ROOT` 指向持久目录或挂载卷。跨文件系统发布使用复制后删除，不能保证断电原子性。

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

根 `pytest.ini` 是唯一配置；根 `conftest.py` 按 Git 项目文件归属发现测试（含未跟踪新文件），不设置目录白名单。收集契约以 [TEST_LAYOUT.md](docs/TEST_LAYOUT.md) 为唯一权威说明。`tests/app/` 保存应用测试和 fake Qt helper，`tests/tools/` 保存基座测试，launcher 专属模块在 `tests/tools/builder/`。根 `tests/conftest.py` 提供固定路径，不导入 builder。分别运行 `python -m pytest tests/app`、`python -m pytest tests/tools`；完整运行 `python -m pytest`。独立应用门禁只复制 app 与 tests/app，不使用缺基座 skip。详见 [测试布局](docs/TEST_LAYOUT.md)。构建实现包为中性名称 `tools/builder`；配置统一使用 `[tool.builder]`，环境变量使用 `BUILDER_*`，不提供旧版本兼容层。同一工作区构建使用互斥锁；多应用并行需要独立工作区。候选包通过检查后才替换旧包，发布不保证断电事务恢复。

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

命名迁移还包括 `builder.lock.json`、`builder_bundles` 和缓存命名空间；旧缓存不迁移，需重建整套产物。工作区与缓存根互斥锁位于系统临时目录 `py_upper-locks/`（POSIX flock / Windows msvcrt），不能与输入锁文件混淆。PowerShell 启用 E2E 时使用 `$env:BUILDER_E2E="1"`，再运行同一 pytest 命令。



### CI 验证与外部边界（第9轮）

每次 push、PR、手动与定时触发都执行完整验证，不设置分支、tag、路径过滤。`CI / required` 等待全部版本腿、八个原生腿与七目标汇总；没有允许失败的腿。nightly 仍由 GitHub 从默认分支加载，develop 上存在 cron 不代表 main 已部署。

版本矩阵由 `actions/python-versions` 的官方安装清单生成：对 Ubuntu 22.04 x64 可安装的每个 CPython 次版本选最新补丁，包含 alpha/beta/rc，不按 `stable` 字段截断。当前解析为 **3.7.17、3.8.18、3.9.25、3.10.22、3.11.18、3.12.16、3.13.18、3.14.10、3.15.2、3.16.0-alpha.2**。每腿从仓库根目录收集全部项目测试并运行独立应用副本并上传 JUnit/日志；解析成功不等于测试通过，[版本与原生完整验收](https://github.com/upper-endcomputer/py_upper/actions/runs/46235850427) 已全部成功；后续门禁调整以最新develop run及本轮报告为准。

原生构建宿主和汇总采用清单中最新可安装版本，当前 3.16.0-alpha.2。Windows 3.8.10 专项额外安装目标兼容的 Cython 翻译器：pip 按该解释器的 Requires-Python 解析，不设置 Cython 版本区间；主宿主仍为最新版本。默认 GUI runtime 按最新 PySide6 的 Requires-Python 解析，当前为 3.15.2。模板中的精确 runtime 是可编辑的构建输入，不是支持版本上限。

依赖声明不固定 pip、pytest、Cython、setuptools、tomli、PySide6、pyserial、bleak、qasync 和 PySide2 的版本；pip 根据运行解释器、平台与上游元数据选可安装版本。PySide6 与 shiboken6 必须一致且等于安装元数据，GUI、qasync 事件循环、串口回环和 BLE API 冒烟不放行。应用模板不写 requires-python，不据此宣称任意 Python 可用。

当前外部事实：PySide6 6.12.0 要求 Python `>=3.10,<3.16`，macOS wheel 要求 ≥14，Linux x64/ARM64 的 glibc 基线分别为 2.34/2.39，且无 win32 wheel。Windows x86 保留真实32位工具链/launcher/runtime验证，Qt5/Python3.8专项也保留。3.7 SDK 缺 PEP587 隔离初始化 API，因此不把3.7宿主测试通过当成3.7打包目标已可用。macOS13托管runner退役，macOS14最低系统实机验证未做，不能用新系统CI替代。

工作流不再设置 concurrency group 或 max-parallel，旧run不被新push取消；并发受账户配额和runner容量约束。托管job上限360分钟、公开仓库artifact上限90天仍由平台限制，不等于无限。移除group后，其100个pending的组内队列规则不再适用。fail-fast=false保留，避免失败腿取消其余验证；fetch-depth=0下载完整历史。

HTTP超时/重试与缓存数量不再有项目默认上限；操作者可显式配置，磁盘和等待成本自行承担。安全输入验证、归档路径/摘要、ABI/架构、活跃缓存租约、依赖闭包、必须产出七目标的断言继续执行。它们保证正确性，不作为“外部配额”伪装，也不随解除调度/版本政策删除。
