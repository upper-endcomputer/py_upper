# 配置与构建参考


构建根：`BUILDER_BUILD_ROOT` 覆盖，默认 `${TMPDIR:-/tmp}/py_upper-build`；相对覆盖值以仓库为基准。下文构建子目录均相对该根，旧 `build/` 不自动清理。持久缓存请使用持久目录；`/tmp` 不保证跨重启/容器重建保留。

`builder` 是一个面向 Windows、macOS、Linux 的独立 Python 应用运行时与打包工程。

当前稳定开发线：**0.17.37**。

本轮整改与验证状态见 [优化实施记录](OPTIMIZATION_IMPLEMENTATION.md)。

## 构建模型

Build Tool 不再把 Runtime、Cython、第三方 wheel、native 依赖和打包逻辑各自孤立处理，而是围绕统一的 Target Contract 组织完整流水线：

```text
Project config
    ↓
TargetSpec
    ├── target triple / architecture
    ├── target Python / ABI
    ├── wheel compatibility tags
    ├── extension suffix
    └── runtime + SDK contract
    ↓
Runtime + SDK
    ↓
Third-party wheels
    ↓
Application source → Cython → target native extensions
    ↓
Package staging
    ↓
Native dependency closure
    ↓
Static verification
    ↓
Target Python import smoke
    ↓
Launcher smoke
    ↓
Application run
```

核心原则：

- 应用目录的 `src/` 直接就是应用源码，不再套额外项目包名；默认示例是 `app/src/`，自有 `app` 可以用 `--app` 指向任意目录。
- Build Tool Python 与最终 Target Python 完全独立；Build Tool 不设独立支持下限；Cython不设项目版本范围，pip依据上游元数据解析；宿主矩阵含3.7和最新预发布，完整验收结果见CI章节。解压 PBS runtime 时，构建解释器必须包含 `tarfile.data_filter` 安全更新；缺少此能力会明确报错，避免退回不安全的解包方式。
- 应用自己的 Python 模块默认 Cython 化；`__init__.py` 保留为 package marker。
- 应用模块增量编译：只有内容变化的模块重新 Cython 化并编译，其余复用 `$BUILDER_BUILD_ROOT/cache/` 里的产物；多个模块并行编译（`[tool.builder.build]`）。
- 第三方依赖不 Cython 化，而是根据 Target 的 wheel compatibility tags 安装目标 wheel。
- 应用目录 `src/` 下的 `.dylib/.so/.dll/.pyd` 是正式应用输入，会参加 native dependency closure。
- `runtimes/` 是机器本地 Runtime 缓存，不进入 Git。
- bundle 在 `$BUILDER_BUILD_ROOT/publish/<target>.<pid>/` 组装完成后再发布到 `dist/`（同文件系统 rename，跨文件系统复制后删除），不会在发布路径上原地删改。替换已有版本时，先将旧包移入组装目录暂存，新包发布成功后才清理旧包；新包复制或 rename 报错时恢复旧包。替换期间发布路径会短暂不存在，跨文件系统复制期间可能可见部分新包，这不是无间隙的原子交换，也不保证进程被强制终止时自动恢复。发布路径上的 runtime 可能被编辑器等外部进程执行，因此清理始终在移出发布路径后进行。
- 最终验证不仅检查文件存在，还会用 bundled Target Python 真正 import 应用和直接声明的第三方依赖。
- Linux 本机构建在 runtime 裁剪完成后，用目标解释器预编译标准库为 checked-hash 字节码，减少每次启动时的源码编译。源码仍保留，launcher 仍禁止运行时写缓存；这会增加少量包体积和构建耗时。跨架构构建不执行目标解释器，保持原流程。

## 文档

- Linux 安装包、异步生命周期与桌面验证：[docs/RELEASE_AND_ASYNC.md](RELEASE_AND_ASYNC.md)

- 框架总览（分层边界、生命周期、验证与后续工作）：[docs/ARCHITECTURE.md](ARCHITECTURE.md)
- 开发使用指南（环境、配置、打包、依赖、Qt、排错）：[docs/DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md)
- 变更记录：[CHANGELOG.md](../CHANGELOG.md) / [HISTORY.md](../HISTORY.md)

## 项目结构

```text
builder/
├── app/                        # 默认示例应用，可整体替换
│   ├── pyproject.toml.example  # 配置模板（入库）
│   ├── pyproject.toml          # 本地配置（Git ignored，从模板复制而来）
│   ├── src/
│   │   ├── main.py
│   │   └── ...
│   ├── tests/
│   └── resources/            # 可选：随包资源，没有该目录就不打包
├── launcher/
├── runtimes/                 # Git ignored，PBS/local runtime cache
├── tools/
│   ├── build.py              # 唯一公共构建入口
│   └── builder/             # 构建工具实现（模块清单见开发指南 §15）
├── .github/workflows/
├── build/                    # 仅旧缓存或显式覆盖时存在（Git ignored）
└── dist/                     # Git ignored
```

## 用自己的 app（fork 后直接使用）

Build Tool 不 import 应用代码，只读取应用目录；`app/` 只是仓库自带的示例，不是框架的一部分。fork 后可以替换 `app/src` 和配置，也可以把应用放在仓库外面，不需要改 `tools/` 或 `launcher/`。

一个应用目录只需要这些内容：

```text
myapp/
├── pyproject.toml      # 必填，schema 同 app/pyproject.toml.example
├── src/                # 必填，src 下直接是包根
│   └── main.py         # [tool.builder].entry 指定的入口
├── resources/          # 可选，存在就随包复制
└── .venv/              # 可选，开发用解释器
```

三种指定方式：

```bash
# 1. 默认：继续用仓库里的 app/
cp app/pyproject.toml.example app/pyproject.toml
python tools/build.py

# 2. 仓库外的应用
python tools/build.py --app ../myapp

# 3. 环境变量（对 --doctor / build / run / verify / lock / clean 都生效）
BUILDER_APP_DIR=../myapp python tools/build.py --doctor
```

`--app` 可以和其他命令组合，例如 `python tools/build.py --app ../myapp --run`。如果仓库根目录本身就是应用（根 `pyproject.toml` 带 `[tool.builder]`），删掉 `app/` 后也会自动识别根目录，不必额外传参。

构建根使用 `BUILDER_BUILD_ROOT`，`dist/` 和 `builder.lock.json` 仍属于构建工具所在的仓库；应用目录只提供源码、配置、可选资源和开发 `.venv`。构建工具与跨层测试位于 `tests/tools`，启动器专属测试位于 `tests/tools/builder`，应用测试位于 `tests/app`；替换示例时只调整应用测试，完整验证用 `python -m pytest`。

## 首次使用

应用配置不入库，克隆后先把模板复制成工作副本：

```bash
cp app/pyproject.toml.example app/pyproject.toml
```

`app/pyproject.toml` 被 `.gitignore` 忽略：应用名、依赖、runtime 版本这些跟着你机器走的东西写在里面，不会进 Git；`app/pyproject.toml.example` 是入库模板，跟着仓库走。忘了复制的话，构建工具会直接报错并把上面这条命令打出来。使用 `--app` 指向自己的应用时，只需要该目录里有 `pyproject.toml`，不要求有 `.example`。

示例 GUI 需要在本地配置的 `[project].dependencies` 中加入 Qt，例如 `PySide6`（具体版本按目标平台选择）。模板保持空依赖，适合接入自有应用；构建器会安装声明的依赖，源码开发还需在自己的开发环境安装这些依赖。可选异步入口另需 `qasync`。只有使用串口/BLE 的业务才需要相应驱动依赖。

## App 名称

构建实现包名为 `builder`；应用发行包名由 `[project].name` 决定。最终 App 名称只在**一处**配置：当前应用配置（默认示例是本地 `app/pyproject.toml`，不入库，克隆后由 `app/pyproject.toml.example` 复制而来；自有应用则是 `--app` 指向的 `pyproject.toml`）的 `[tool.builder.app]` 节，当前是 `Upper`：

```toml
[tool.builder.app]
# APP NAME, single source of truth: 产物名 / Info.plist / Windows 版本资源
# 都从这一行派生，并被编译进 launcher（BUILDER_APP_NAME）。改名后必须重新构建。
name = "Upper"
identifier = "com.example.pyupper"   # macOS bundle id，与名字无关
```

### 改名怎么操作

1. 改上面那一行 `name = "..."`——默认示例的 `app/pyproject.toml`（工作副本）和 `app/pyproject.toml.example`（入库模板）各有一份，两边都改，否则新克隆的人得到的还是旧名；自有应用只改自己的 `pyproject.toml`；
2. 先清理 `python tools/build.py --clean`，再执行 `python tools/build.py` 重新构建。

**旧产物不会自动删除**：构建只写当前名字的产物，`dist/` 里从 `MyApp` 时代的 `MyApp.app`（或 `MyApp/`）会留着，双击旧的那个跑的还是旧包。`--clean` 仅删除构建根，保留 `dist/`；旧 bundle 需要手工删除。

### `name` 决定什么

- 产物名：macOS 的 `dist/<name>.app`，含 `Contents/MacOS/<name>` 可执行文件与 `Info.plist` 的 `CFBundleExecutable` / `CFBundleName` / `CFBundleDisplayName`；Windows / Linux 的 `dist/<name>/` 目录与 `dist/<name>/<name>(.exe)`；
- Windows 版本资源（`FileDescription` / `ProductName` / `OriginalFilename`）；`Info.plist` 里只有 `CFBundleIdentifier`（来自 `identifier`）和版本字段来自别处，其余名字字段都跟它走；
- 运行时的 `BUILDER_APP_NAME`：这个值是**打包时编译进 launcher** 的，所以改名必须重新构建才生效，只改配置文件不会影响已经打好的包；
- 应用内展示位：应用侧统一调 `utils.paths.app_name()` 读它，示例 MVVM 应用直接把它当主窗口标题（`app/src/application.py` → `MainViewModel`）。

### `name` 不影响什么

- **可执行文件允许被改名**：入口程序编译在 launcher 里（见 `docs/DEVELOPMENT_GUIDE.md` §10.1），把 `Upper.app` 改成 `Renamed.app` 或把 `Upper.exe` 改成 `Renamed.exe` 照常启动；
- `identifier` 与项目名 `builder`（Python 包名、`tools/` 命令名）都跟这个值无关；
- 开发态（没有 launcher）`app_name()` 会回读同一份 `pyproject.toml`，所以「`PYTHONPATH=src python src/main.py` 时看到的窗口标题」和打包产物自然一致。

### 不要做的事

**不要在应用代码里再写一份名字。** 名字的唯一来源就是 `[tool.builder.app].name`。`app/src/utils/paths.py` 的 `_DEFAULT_APP_NAME` 与 `tools/builder/config.py` 的 `or "Upper"` 是「既没有 launcher、也读不到 `pyproject.toml`」时的兜底回退值，两处互为镜像，**改名时同样要一起改成新名**。

## 构建

```bash
python tools/build.py
python tools/build.py --app ../myapp --run
python tools/build.py --run
python tools/build.py --verify
python tools/build.py --target linux-x86_64
python tools/build.py --lock --target linux-x86_64
python tools/build.py --locked --target linux-x86_64
python tools/build.py --doctor
python tools/build.py --clean
python tools/build.py --release
```

`--run` 只允许运行当前宿主平台目标；交叉目标可以正常 build/verify，但不会冒充在当前机器运行。

`$BUILDER_BUILD_ROOT/cache/` 保存上一次构建的 Cython 产物与目标扩展，只有变化的模块会重新编译。`[tool.builder.build]` 的 `jobs`（默认 `0` = 每 CPU 一个任务）控制并行度，`incremental = false` 强制全量重编译，`--clean` 会连同缓存一起清掉。

## 换电脑部署

- 运行已打包应用时，复制整个 `dist/<name>.app`（macOS）或 `dist/<name>/`
  （Windows/Linux），包括 runtime、site-packages、bundle 和资源；只复制 exe 不完整。
  目标操作系统与 CPU 架构必须和构建 target 一致，目标机不需要开发 Python。
- 换开发电脑重新构建时，还要迁移本地 `app/pyproject.toml`；它不在 Git 中。
  模板的 dependencies 为空，不会恢复原电脑的应用依赖。用 `--doctor` 检查新机器工具链。
- launcher 通过操作系统获取真实安装路径，支持从其他工作目录、PATH 或符号链接启动；
  安装目录可以只读，egg 缓存写入用户目录。默认 `safe` 保留版本查询和插件发现所需的元数据。
- 应用扩展直接链接自定义 native 库时使用 `--no-egg`，让扩展和依赖一起参加闭包与重定位。
  egg 中的扩展在独立缓存目录加载，验证会拒绝其不支持的自定义链接，避免构建机路径泄漏。
- CI 的本地 E2E 现在包含迁移启动：中文安装/缓存路径、改名、空缓存、清空开发环境、
  隐藏原仓库和包内容不变检查；POSIX 还把安装目录设为只读。Windows/Linux 的最终兼容性
  仍需在目标系统原生运行验证，交叉构建的静态通过不代表运行通过。

## Target Python / PBS

PBS 模式只需要配置一个精确的目标 Python 版本。Windows 目标的发布 runtime 用 python.org 官方 embeddable ZIP，PBS full SDK 只用于编译与依赖解析；其他平台继续用 PBS `install_only_stripped` runtime。精确版本必须同时有对应官方 ZIP 与 PBS SDK（模板用 `3.15.2`；`3.11.13` 没有官方 ZIP）。

```toml
[tool.builder.runtime]
provider = "pbs"
python = "3.15.2"
```

`[tool.builder.pbs].release` 可选。省略时，builder 使用精确版本 metadata 获取对应 PBS build tag，再读取该 release 的公开 `SHA256SUMS` 清单选择 full SDK 并验证下载。指定 release 时，runtime 与 SDK 都从同一份清单选择。整个过程不调用 GitHub API，不需要登录 GitHub、安装 `gh` 或配置 token。

如需完全固定 release：

```toml
[tool.builder.pbs]
release = "20241016"
```

实际解析的 Runtime/SDK、wheel 集合和校验值可写入 `builder.lock.json`。`--locked` 只使用锁文件与本地缓存，不进行新的依赖解析。

PBS 网络请求对临时 HTTP 408/425/429/5xx 有有限次重试，并使用 `.part` 下载文件避免半截 archive 被当成完整缓存。

Windows 新机器可直接运行 `python tools/build.py`。若旧版本在下载 SDK 时出现
`api.github.com` 的 `HTTP Error 403` / `API rate limit exceeded`，更新构建工具后重试即可，
无需先登录；若错误来自公开下载地址、代理或 TLS，则仍需按报错检查网络，构建不会吞掉错误。

## 第三方依赖

标准 Python 依赖直接写在你自己的 `app/pyproject.toml`。入库模板 `app/pyproject.toml.example` 的 `dependencies` 是空列表——具体依赖跟着应用走，克隆仓库的人不该继承别人的 pin：

```toml
[project]
dependencies = [
    "PySide6",
    "requests==...",
]
```

builder 为目标 Python/平台下载兼容 wheel，并把完整 wheel 内容安装到最终 `site-packages`。第三方包不会进入 Cython 编译流程。

解析 wheel 时使用的是**目标解释器**（`runtimes/<target>/<python>` 里的那个），而不是构建机上的 Python。pip 的 `--platform`/`--python-version` 只影响 wheel 兼容标签，环境标记（`sys_platform`、`python_full_version` 等）永远按运行 pip 的解释器求值；用宿主 Python 解析会漏掉目标版本才需要的依赖（例如 `bleak` 在 Python 3.10 上需要 `async-timeout`）。交叉目标无法执行目标解释器，此时退回宿主解释器并显式传入标签参数。

下载使用 builder 自己的 pip 缓存（`.cache/pip`），重复构建和 CI 不会重新下载几百 MB 的 wheel。项目不再覆盖 pip 自身的 socket 超时与重试默认值；实际行为由安装的 pip 决定，不等于 pip 无限等待。操作者可显式配置：

```toml
[tool.builder.dependencies]
find_links = ["wheelhouse"]
no_index = true
# PySide6 的 Linux wheel 是 manylinux_2_34 (x86_64) / manylinux_2_39 (aarch64)，
# 单个 baseline 覆盖不了两个架构，因此接受一个列表；这同时决定了发布包的
# 最低 glibc。
manylinux = ["manylinux_2_39", "manylinux_2_34"]
timeout = 120
retries = 10
```

也可用 `BUILDER_PIP_TIMEOUT` / `BUILDER_PIP_RETRIES` 覆盖。国内网络建议给本地构建设置镜像（CI 不受影响）：

```bash
export PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
```

PySide6 这类带大量 Qt native libraries/plugins 的包会继续参加 native dependency scan；builder 不会只复制 Python 文件而丢掉 Qt `.dylib/.so/.pyd`。

## 第三方依赖优化

默认使用安全优化：删除 Python cache，并从**复制后的** bundled Runtime 中移除不属于最终应用运行链的 `pip/ensurepip`。不会修改 `runtimes/` 源缓存。

需要更激进的 site-packages 裁剪时：

```toml
[tool.builder.optimize]
profile = "aggressive"
remove_tests = true
remove_docs = true
strip_native = true
```

`strip_native` 默认关闭。开启后只在发布复制树中处理 native binary，并在 macOS 重写 install name 后重新做 ad-hoc signing；最终 `--release` 再使用正式 identity 签名。

不会根据一次静态 import 就擅自删除第三方模块，因为 Python/Qt 插件机制存在动态 import。

## 应用自带 native 库

可以直接放在 `app/src`：

```text
app/src/
├── main.py
└── config/
    ├── PCBUSB.dylib
    └── ...
```

它们会进入 staging，并参加架构检查、依赖闭包和 macOS `@rpath/@loader_path` 重定位。对于 dylib 自身的 `LC_ID_DYLIB`，scanner 不会错误地当成 `LC_LOAD_DYLIB` 依赖。

如果 Cython 扩展在链接阶段直接依赖自有 `.dylib`，仍需让 target compiler 在编译阶段找到该库；发布阶段负责的是复制、闭包和重定位。

## Qt 裁剪

PySide6 的 wheel 会带上整个 Qt，`QtWebEngineCore` 一个就约 450 MB。模板策略是按 **import 裁剪**：读取应用 `src` 里引用的 `PySide6.Qt*` 模块，用目标 runtime 解析出传递闭包，然后删掉没用到的 wrapper 模块、Qt 库、插件类别、QML 树、shiboken 的 QML 辅助库、Qt 工具二进制和工具翻译。

```toml
[tool.builder.optimize]
qt = "imports"          # 默认 "all"，即完整 Qt
# qt = ["QtWidgets", "QtCore", "QtGui"]   # 也可以显式指定，会按同样规则展开闭包
```

可选的 Qt 负载开关（不设置时保持旧行为；`qt = "all"` 时全部不生效）：

```toml
[tool.builder.optimize]
qt_software_opengl = false                  # 不打包 opengl32sw.dll（约 20 MB）
qt_locales = ["zh_CN"]                     # 只保留指定语言；"all" 保留整套
qt_image_formats = ["gif", "ico", "jpeg"]  # 不写 "svg" 会同时删除 SVG 图标引擎和 Qt5Svg/Qt6Svg
qt_platforms = ["windows", "cocoa", "xcb", "wayland", "offscreen"]  # 同一份配置覆盖三平台
```

Qt 裁剪还会删除 wheel 里的 `docs`、`scripts`、`support` 和 `*.lib`，以及
shiboken 中只被 C++ 工具链使用的 `vcamp140.dll` / `concrt140.dll` /
`vcomp140.dll`。平台插件按规范化后的名字匹配（`qwindows.dll`、
`libqcocoa.dylib`、`libqxcb.so`、`libqwayland-*.so` 都适用），所以 Windows /
Linux / macOS 不需要各写一套规则。


实测：PySide6 6.11.0 的 macOS arm64 应用从 **1.2 GB 降到 153 MB**（PySide6 本体 1.1 GB → 104 MB），窗口照常打开、`--verify` 通过、`codesign --verify --deep --strict` 通过；再开 `strip_native = true` 可到 141 MB。

限制：动态加载的模块（`importlib`、QML 文件里 import）静态看不到，这类应用请显式列模块；交叉目标无法执行目标解释器，会保留完整 Qt。

## 裁剪接口（`[tool.builder.trim]`）

Qt 裁剪只删除 import 能证明的负载。开发负载由代码内置的全局规则删除，
不用写进配置文件：

- `site-packages`：`**/*.pyi`（类型存根），以及
  `PySide*/`、`PyQt*/` 下的 `examples` 和 `include`；
- `runtime`：`**/idlelib`、`**/test`、`**/tests`、`**/include`、
  `**/pkgconfig`（CPython 的开发工具、测试和 C 头文件）。

这些规则对 Windows / macOS / Linux 一致，先于 preset 和项目配置生效。`keep`
仍然优先。默认 `safe` 保留 `dist-info` / `egg-info`，使版本查询和插件 entry points
在部署后仍然可用。要保护某个包自带的 tests 或 Tk 时，用
`site_packages_keep` / `runtime_keep`。Tk/Tcl 是否保留取决于
应用，所以不放进全局规则，Qt 应用可以在配置里显式删除：

```toml
[tool.builder.trim]
preset = "safe"
site_packages = []
site_packages_keep = []
runtime = ["**/tkinter", "**/tcl[0-9]*", "**/tk[0-9]*",
           "**/itcl[0-9]*", "**/thread[0-9]*"]
runtime_keep = []
```

模式是相对各自根目录的 glob：`*` 不跨目录，`**` 跨目录；命中目录删除整棵子树；
`keep` 优先并保护整个子树。单次构建可用 `--trim-site`、`--trim-site-keep`、
`--trim-runtime`、`--trim-runtime-keep` 重复追加，不修改配置文件。日志会打印
两棵树各自释放的体积。模板默认只保留全局规则，项目自己的删除项写在
`app/pyproject.toml`；`opengl32sw.dll`、`qoffscreen` 等运行时兜底仍由 Qt 裁剪
单独保留。

`preset = "minimal"`（或单次 `--trim-preset minimal`）在全局规则之外删除安装元数据，以及
`opengl32sw.dll`（约 20 MB）、`qdirect2d` / `qminimal` 平台插件、Qt 的
`translations/*.qm`，以及 `qwebp` / `qtiff` 图片插件。规则不绑定宿主布局：
`PySide*/**/...` 与 `PyQt*/**/...` 同时命中 Windows 平铺的
`PySide2/plugins/...`、macOS/Linux 的 `PySide6/Qt/plugins/...`、PyQt5 的
`PyQt5/Qt5/...` 和 PyQt6 的 `PyQt6/Qt6/...`；`examples`、`include` 也按同一方式
覆盖四种 binding。实测同一 Windows x86_64 PySide2 包从 **92.4 MB / 279 文件**
降到 **64.6 MB / 221 文件**（`site-packages` 77.4 MB → 48.4 MB，runtime
15.3 MB，launcher 0.92 MB）。代价是目标机器必须有可用的 OpenGL 驱动，且应用
不能依赖被删的平台插件、翻译或 WebP/TIFF 解码；VM、RDP 或无 GPU 驱动的机器
可能因此起不来。默认仍是 `safe`，确认目标环境后再切到 `minimal`。四种布局由
单元测试覆盖；完整构建只在 Windows x86_64 上实测，macOS/Linux 需在对应宿主
执行一次 `[1/6]`…`[6/6]`。

`preset = "release"` 显式删除 `dist-info` / `egg-info`，不再与 `safe` 等价。
删除安装元数据后，运行时调用
`importlib.metadata.version("...")`、插件 entry points 或 `pkg_resources.require("...")` 会失去数据；
确认应用不依赖它们，或者用 `site_packages_keep` 保住对应分发。

## 加密 egg（默认开启）

`[tool.builder.egg]` 把应用自己的 Python 模块和本次构建产出的扩展收进一个
`bundle/builder.dat`，不再以散文件留在 `site-packages`。归档格式是
`MAGIC2 (8 字节) + SALT (16) + TAG (32) + XOR(zip, SHAKE-256(key + SALT))`，
`TAG = SHAKE-256(key + MAGIC2 + SALT + ciphertext)[:32]`；launcher 在导入应用入口前
安装相应后端的导入器，所以产物里不会再有 `main.py` / `main.pyd`。

`TAG` 让归档具备完整性校验：重打包、改一个字节、或用自己的 zip 顶替归档，都会在
导入任何模块之前失败（`egg authentication failed` / `egg is not authenticated`）。
归档内还带 `builder_manifest.json`（逐成员 SHA-256），供 extract 缓存复用前核对。
当前只接受 MAGIC2 归档：v1（只有 `MAGIC`）与普通 zip 在 launcher 和构建期工具里
都会被拒绝，没有关闭认证的开关。

加密默认开启：即使项目没有写 `[tool.builder.egg]` 段，普通构建也会生成
`builder.dat`。要临时发一个散文件版本，用 `--no-egg`；要长期关闭，在配置里
写 `enabled = false`。

```toml
[tool.builder.egg]
enabled = true
key_hex = "047636cf3ddbaae2346f597256416e858ee0b7c8b7448221e5babfbb4f74c20d"
backend = "auto"          # auto / memory / extract
compression = "deflated"  # deflated / stored / lzma
```

`key_hex` 至少 16 字节，必须为偶数位十六进制。归档成员禁止 Windows 盘符与 ADS 冒号路径，所有平台使用同一限制。

只有应用自己的代码进 egg：应用 `src` 下的 Python 模块、本次构建编译出的
`.pyd`/`.so`，以及随应用分发的其它非原生文件。第三方 wheel、runtime 和
`[tool.builder.native]` 依赖闭包需要看到的原生输入仍留在 `site-packages`，
否则闭合检查看不见它们。

后端有三档：

- `memory`：仅 Windows。扩展模块通过 vendored `_memimporter` 直接从内存映射，
  需要 Zig 工具链；编译产物缓存在 `$BUILDER_BUILD_ROOT/cache/memimporter/<target>/`。
- `extract`：所有平台。启动时解密到按内容寻址的缓存目录（目录名由认证 TAG
  派生）并插入 `sys.path`；首次启动解压一次，之后直接复用，重新构建的 egg 会
  自然切换到新目录。缓存是明文，所以复用前会按归档清单逐个核对 SHA-256，被改
  过的目录会被删除重建（`BUILDER_EGG_CACHE_VERIFY=0` 可关闭这项检查；实测
  对热启动的影响在测量噪声内，不建议为性能关闭）。缓存根默认是
  `~/Library/Caches/builder/eggs`（macOS）、
  `%LOCALAPPDATA%/builder/cache/eggs`（Windows）、
  `$XDG_CACHE_HOME/builder/eggs` 或 `~/.cache/builder/eggs`（Linux），可用
  `BUILDER_EGG_CACHE` 覆盖；目录不可写时回退到 `builder_egg_*` 临时目录。
  Linux 没有稳定的内存 dlopen 接口；macOS 开启 hardened runtime 时，缓存目录
  里未签名的 `.so` 可能被 dyld 拒绝，需要
  `com.apple.security.cs.disable-library-validation`，或改用签名后的独立原生库。
- `auto`：Windows 且 `_memimporter` 可用时走 memory，否则 extract。Windows 上
  编译失败只打印 warning 并回退；显式 `memory` 则直接报错，不会静默产出跑不
  起来的包。

单次构建可以覆盖配置，不写回文件：

```bash
python tools/build.py --egg
python tools/build.py --no-egg
python tools/build.py --egg --egg-key <HEX> --egg-backend extract --egg-compression lzma
```

Windows/Linux 下归档位于可执行文件旁的 `bundle/`，macOS 下位于
`Contents/Resources/bundle/`，文件名固定为 `builder.dat`，不再暴露 egg/zip
字样。stage 下的 `egg.json` 记录本次构建实际使用的 key/backend/compression，
`--verify` 和冒烟脚本以它为准，不会拿项目默认值去解一个被 CLI 覆盖过的 egg。
`--verify` 会检查 `bundle/builder.dat` 的 MAGIC2、认证 TAG、成员清单与成员列表，
并确认已打包的应用文件不再以散文件出现、launcher 二进制里没有明文十六进制密钥；
`memory` 后端还必须带 `_memimporter.pyd`。

**加密不等于变小**：SHAKE-256 密钥流只提高直接读源码/反编译的成本；key 必须
编在 launcher 里才能解密（以 `key ^ mask` 的字节数组形式存放，`strings` 拿不到
明文十六进制），不是秘密存储格式；压缩后的 egg 与普通 zip 体积相当。产物
大小仍由 runtime、第三方 wheel 和 Qt 决定，减小体积请用上面的 trim、Qt 裁剪
和 `strip_native`。

## 可选 native 组件排除

个别 wheel 会带上无法在 bundle 内满足依赖的可选组件，例如 PySide6 的 macOS wheel 把 ODBC/Mimer/PostgreSQL 三个 Qt SQL 驱动链接到构建机绝对路径，并引用了它自己没有附带的 `QtQuickShapesDesignHelpers` framework。这类组件可以在打包时显式丢弃：

```toml
[tool.builder.native]
exclude = [
    "PySide6/Qt/plugins/sqldrivers/*qsqlodbc*",
    "PySide6/Qt/qml/QtQuick/Shapes/DesignHelpers/*",
]
```

模式是相对打包后 `site-packages` 的 glob。没有排除配置时，未解析的原生依赖仍然是硬错误（不会静默产出坏包）。`*.dSYM` 调试符号包不属于运行负载，始终会被移除。

## Runtime 与开发 Python

```toml
[tool.builder.runtime]
provider = "pbs"
python = "3.13.15"
```

开发 Python 可以使用独立解释器；CI按官方可安装清单选择版本，依赖遵守上游Requires-Python。选择顺序：

1. `BUILDER_PYTHON`
2. 应用目录的 `.venv`（默认示例是 `app/.venv`）
3. 当前执行 `tools/build.py` 的 Python
4. `python` / `python3`

Windows XP 场景仍必须使用真正兼容 XP 的 custom/local CPython runtime；官方 CPython 3.8.10 本身不是 XP runtime。

## 启动器与错误可见性

`launcher/` 是不链接 libpython 的 C++ 可执行文件：运行时从 bundled runtime 解析 CPython 符号，所以换目标 Python 版本不需要重新链接。**入口程序（以及 `BUILDER_SMOKE=1` 用的 smoke 程序）在打包时编译进 launcher**，所以产物里没有 `.int` 脚本，**把可执行文件改名后应用照样能起来**，也不会出现"sidecar 被删掉或被改坏"这种故障。手工构建、没有生成源可内嵌的 launcher 才回退到按 `<可执行名>.int` → `.py` → `.pyw` → `_builder_static.int` 找入口文件。

launcher 还向应用导出 `BUILDER_HOME`（入口目录）、`BUILDER_RUNTIME`、`BUILDER_SITE_PACKAGES`、`BUILDER_EXECUTABLE`，以及仅当入口真是文件时的 `BUILDER_SCRIPT`，应用不必靠数父目录猜自己在哪。

致命错误先写 stderr，再按需弹原生对话框（Windows `MessageBoxW`、macOS `CFUserNotification`、Linux `zenity`/`xmessage`）——双击启动没有终端时，这是唯一能看到失败原因的通道。应用抛未捕获异常时，bootstrap 先把 traceback 落到 `TMPDIR/builder-<pid>.log`，`Py_FinalizeEx` 之后由 launcher 上报。CI 与自动化设 `BUILDER_NO_DIALOG=1`，失败只体现为退出码，不会卡在没人能点的对话框上。

Windows 默认是 GUI 子系统（双击不弹控制台），从 cmd/CI 启动时自动 `AttachConsole` 到父控制台，并且链接静态 CRT（`/MT`），目标机不需要 VC++ 运行库。完整契约与退出码见开发指南 §10。

## 验证

应用入口会打开 Qt 主窗口。CI 与 smoke 通过 `BUILDER_HEADLESS=1` 用 offscreen 平台构建同一个窗口后立即退出，因此既证明 Qt 可用，又不会卡住无显示环境。

`--verify` 是静态检查，`--run` 之前的最后一道门是**用目标 Python 真 import**：先由 bundled runtime 导入第三方依赖（合并模式下入口由 launcher 注册后导入），再由打包好的 launcher 验证入口与依赖。这一步能抓住静态检查看不到的问题（扩展链接方式、stdlib 扩展目录、第三方依赖缺失、Qt 裁剪过度）。

CI 配置为每个原生平台执行构建链路（不代表本轮已触发）：单元测试 → 本地端到端构建（第三方 wheel、应用自带 native 库、lock/`--locked` 往返）→ doctor → 完整目标构建 → 按矩阵选择 GUI 运行。Windows x86 不运行 GUI；Linux ARM64 在独立 release 检查中解包 TGZ/DEB 后运行 offscreen GUI。本地 E2E 默认跳过，设置 `BUILDER_E2E=1` 打开。push/PR 不设分支、路径或 tag 过滤，每次均运行完整矩阵；也可用 workflow_dispatch 手动运行。

## Git

Git 历史完整保留，包括之前的 `v0.16.x` 版本；v0.17.0 是一次结构性重构，不改写旧 tag。`runtimes/`、`build/`、`dist/` 和 Python cache 均由 `.gitignore` 忽略。

当前配置读取只识别 `tool.builder`；未知工具表直接忽略，没有旧表专用判断、报错或迁移。未配置项按现有默认值执行，普通构建错误仍正常报告。


### CI 验证与外部边界（第9轮）

每次 push、PR、手动与定时触发都执行完整验证，不设置分支、tag、路径过滤。`CI / required` 等待全部版本腿、八个原生腿与七目标汇总；没有允许失败的腿。nightly 仍由 GitHub 从默认分支加载，develop 上存在 cron 不代表 main 已部署。

版本矩阵由 `actions/python-versions` 的官方安装清单生成：对 Ubuntu 22.04 x64 可安装的每个 CPython 次版本选最新补丁，包含 alpha/beta/rc，不按 `stable` 字段截断。当前解析为 **3.7.17、3.8.18、3.9.25、3.10.22、3.11.18、3.12.16、3.13.18、3.14.10、3.15.2、3.16.0-alpha.2**。每腿从仓库根目录收集全部项目测试并运行独立应用副本并上传 JUnit/日志；解析成功不等于测试通过，[版本与原生完整验收](https://github.com/upper-endcomputer/py_upper/actions/runs/46235850427) 已全部成功；后续门禁调整以最新develop run及本轮报告为准。

原生构建宿主和汇总采用清单中最新可安装版本，当前 3.16.0-alpha.2。Windows 3.8.10 专项额外安装目标兼容的 Cython 翻译器：pip 按该解释器的 Requires-Python 解析，不设置 Cython 版本区间；主宿主仍为最新版本。默认 GUI runtime 按最新 PySide6 的 Requires-Python 解析，当前为 3.15.2。模板中的精确 runtime 是可编辑的构建输入，不是支持版本上限。

依赖声明不固定 pip、pytest、Cython、setuptools、tomli、PySide6、pyserial、bleak、qasync 和 PySide2 的版本；pip 根据运行解释器、平台与上游元数据选可安装版本。PySide6 与 shiboken6 必须一致且等于安装元数据，GUI、qasync 事件循环、串口回环和 BLE API 冒烟不放行。应用模板不写 requires-python，不据此宣称任意 Python 可用。

当前外部事实：PySide6 6.12.0 要求 Python `>=3.10,<3.16`，macOS wheel 要求 ≥14，Linux x64/ARM64 的 glibc 基线分别为 2.34/2.39，且无 win32 wheel。Windows x86 保留真实32位工具链/launcher/runtime验证，Qt5/Python3.8专项也保留。3.7 SDK 缺 PEP587 隔离初始化 API，因此不把3.7宿主测试通过当成3.7打包目标已可用。macOS13托管runner退役，macOS14最低系统实机验证未做，不能用新系统CI替代。

工作流不再设置 concurrency group 或 max-parallel，旧run不被新push取消；并发受账户配额和runner容量约束。托管job上限360分钟、公开仓库artifact上限90天仍由平台限制，不等于无限。移除group后，其100个pending的组内队列规则不再适用。fail-fast=false保留，避免失败腿取消其余验证；fetch-depth=0下载完整历史。

HTTP超时/重试与缓存数量不再有项目默认上限；操作者可显式配置，磁盘和等待成本自行承担。安全输入验证、归档路径/摘要、ABI/架构、活跃缓存租约、依赖闭包、必须产出七目标的断言继续执行。它们保证正确性，不作为“外部配额”伪装，也不随解除调度/版本政策删除。
