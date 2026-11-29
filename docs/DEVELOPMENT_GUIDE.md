# builder 开发使用指南


构建根：`BUILDER_BUILD_ROOT` 覆盖，默认 `${TMPDIR:-/tmp}/py_upper-build`；相对覆盖值以仓库为基准。下文构建子目录均相对该根，旧 `build/` 不自动清理。持久缓存请使用持久目录；`/tmp` 不保证跨重启/容器重建保留。

本文是 `builder` 的完整开发与使用手册：从环境准备、日常开发、打包发布，到 Qt 应用处理、依赖管理和排错。README 讲的是"是什么"，本文讲的是"怎么用、为什么这么设计、出问题怎么查"。

当前稳定线：**0.17.37**。各层职责与生命周期约定见 [框架总览](ARCHITECTURE.md)。

---

## 1. 心智模型

先建立三个概念，后面所有内容都围绕它们：

```
宿主 Python（Build Tool 解释器，版本取官方安装清单）
        │  只负责：解析配置、跑 Cython、调 pip、调编译器
        ▼
Target Contract（目标契约：OS / 架构 / Python 版本 / ABI / wheel 标签 / 扩展后缀）
        │  所有平台差异的唯一来源
        ▼
目标产物（.app / 目录）：bundled CPython + site-packages + launcher
```

关键点：

- **宿主 Python 和目标 Python 完全解耦。** 你可以用 3.11 的开发机给 3.10 的目标打包，甚至交叉到别的架构。目标是哪个版本，只在应用的 `pyproject.toml` 里写一次。
- **平台差异只在 Target Contract 里表达。** 代码里所有 `if target.os == ...` 都从 `Target`/`TargetPython` 取值，不再各自判断。
- **自己的代码 Cython 化，第三方库原样安装。** 应用 `src/**/*.py` 编译成 `.so/.pyd`（合并模式保留 `__init__.py` 包标记，非合并模式可编译包标记），第三方依赖按目标平台的 wheel 解包进 `site-packages`。

构建流水线（`python tools/build.py`）：

```
[1/6] Runtime + SDK        下载/复用目标 CPython（PBS 或本地目录）
[2/6] Third-party wheels   解析并安装目标平台 wheel + 增量编译应用模块
[3/6] Target launcher      CMake + Ninja 编译 C++ 启动器
[4/6] Package              复制运行时、site-packages、可选资源 + 原生依赖闭包 + 签名
[5/6] Static verification  文件、架构、ABI 后缀、依赖清单
[6/6] Runtime smoke        用 bundled Python 真 import + 启动器 smoke + 可选运行
```

---

## 2. 环境准备

### 2.1 宿主平台与工具

| 目标 | 宿主要求 | 额外工具 |
|---|---|---|
| macOS（arm64 / x86_64） | macOS | Xcode Command Line Tools（`clang`）、`cmake`、`ninja` |
| Windows（x86 / x86_64 / arm64） | Windows | Visual Studio Build Tools（含 C++）、`cmake`；无 VS 的 macOS/Linux 宿主可用 Zig 交叉构建 |
| Linux（x86_64 / arm64） | Linux | `gcc`/`g++`、`cmake`、`ninja`、`binutils`；采集外部库时需要 `ldconfig`、`patchelf` |

交叉构建依赖目标工具链、SDK 与 wheel，不能据支持矩阵推断任意宿主都能构建任意目标；已接入的 Windows Zig 路径可以 build/verify，但不会在非目标宿主运行；带平台标记的第三方依赖需要目标平台的宿主，见 §8.1。

**Windows 的 Zig 回退（无 VS 构建）：** 在 macOS/Linux 宿主上设置 `BUILDER_WINDOWS_TOOLCHAIN=zig`，构建工具会自动下载、SHA256 校验并使用**宿主原生** Zig（`BUILDER_ZIG_VERSION`，默认跟随官方 `master`），用 `zig cc -target <arch>-windows-gnu` 交叉编译 launcher 和 Cython 扩展。注意：
- 产物使用 MinGW-w64 CRT/ABI（Zig 0.16 不提供 MSVC 交叉 CRT），与 CPython 官方 `python313.lib` 兼容；
- launcher 的子系统由 `launcher/CMakeLists.txt` 显式要求（非 MSVC 链接器传 `-Wl,--subsystem,windows`）——CMake 的 `WIN32_EXECUTABLE` 只对 MSVC 生效，clang 驱动会静默丢掉 `-mwindows`；`verify` 会断言产物子系统，默认要 GUI；
- `BUILDER_LAUNCHER_CONSOLE=1` 构建控制台子系统的调试版 launcher（stdout/stderr 常连），此时 `verify` 期望的子系统随之变成 console；
- 交叉目标不执行目标运行时/launcher 冒烟，静态验证照常执行；
- 有 VS 的 Windows 宿主不受影响（MSVC 路径不变）。

### 2.2 开发 Python（Build Tool 的解释器）

不设项目版本范围；依赖按运行解释器解析可安装版本，实测结果见CI章节。选择顺序：

1. `BUILDER_PYTHON`
2. 应用目录的 `.venv`（默认示例是 `app/.venv`）
3. 当前执行 `tools/build.py` 的解释器
4. `python` / `python3`

检查当前生效的解释器：

```bash
python tools/build.py --doctor
```

Build Tool 不需要预装 Cython：缺失时会自动装到 `$BUILDER_BUILD_ROOT/host-tools/cython-py<X>_<Y>/`，不会污染你的开发环境。

### 2.3 网络

运行 `python tools/build.py` 不要求登录 GitHub，也不读取 `GH_TOKEN` / `GITHUB_TOKEN`
或 Git 的凭据。自动选择 PBS release 时先读取 uv 的公开精确版本索引，再读取 release
附带的 `SHA256SUMS`；显式指定 release 则直接读取该清单。SDK 文件名和 SHA256 来自
同一份清单，下载完成后先校验再解包；缺失版本、无效清单和校验失败都直接报错。
Windows 的发布 runtime 仍从 python.org 下载，编译 SDK 仍使用 PBS。

旧版构建若在 `api.github.com` 上报 `HTTP Error 403` / `API rate limit exceeded`，
更新构建工具后重试，不必先登录 GitHub。新链路不访问该 API，也不会在出错时回退到它。
CI 同样不再向构建步骤注入 GitHub token，使用与新机器一致的匿名下载路径。

PBS SDK、Windows python.org embeddable ZIP 与 PyPI wheel 都走 HTTPS。国内网络建议给本地构建设镜像（不影响 CI）：

```bash
export PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
```

pip 的下载缓存放在 `.cache/pip`，重复构建不会重下几百 MB 的 wheel。

---

## 3. 快速开始

```bash
# 0. 克隆后先建本地配置（app/pyproject.toml 不入库）
cp app/pyproject.toml.example app/pyproject.toml

# 0b. 或者完全使用自己的 app 目录（不修改 tools/）
python tools/build.py --app ../myapp --doctor

# 1. 写代码：app/src 就是应用源码
app/src/
├── main.py            # 入口（由 [tool.builder].entry 指定），只把控制权交给 application
├── application.py     # ★ 装配处：MVVM 的对象图在这里接起来（见 §9.6）
├── mvvm/              # MVVM 骨架：core / models / view_models / views / services
├── utils/             # 运行时胶水：paths（launcher 契约）、qt_compat（Qt 名字唯一入口）
└── ...

# 2. 声明依赖与目标
#    app/pyproject.toml（本地副本，改了不进 Git）
#    [project] dependencies = ["PySide6"]
#    [tool.builder.runtime] provider = "pbs"  python = "3.15.2"

# 3. 构建 + 运行
python tools/build.py --run

# 4. 只构建
python tools/build.py
```

`app/` 只是示例。自有应用只要是“`pyproject.toml` + `src/`”的目录即可，用 `--app DIR` 或 `BUILDER_APP_DIR=DIR` 指定；`--app` 在导入配置前生效，适用于 `build/run/verify/lock/clean/doctor` 全部命令。仓库根目录本身带 `[tool.builder]` 的 `pyproject.toml` 时，即使没有 `app/` 也会自动把根目录当应用。应用目录可以有可选的 `resources/` 和开发用 `.venv/`；构建根使用 `BUILDER_BUILD_ROOT`，`dist/` 与输入锁文件仍写在构建工具仓库。

产物：

```
dist/Upper.app/Contents/          # macOS
├── MacOS/Upper                   # launcher（可执行，入口程序编译在它里面）
└── Resources/
    ├── runtime/                  # bundled CPython
    ├── site-packages/            # 你的模块 + 第三方
    └── resources/                # app/resources 的内容（没有该目录时不生成）

dist/Upper/                       # Windows / Linux
├── Upper(.exe)                   # launcher（入口程序编译在它里面）
├── runtime/                      # Windows PBS：官方 python.org embed ZIP（pythonXY.zip、.pyd、DLL）
├── site-packages/
└── resources/                    # 同上，可选
```

---

## 4. 目录结构

```text
builder/
├── app/                       # 默认示例应用，可整体替换或删除
│   ├── pyproject.toml.example # 配置模板（入库）
│   ├── pyproject.toml         # 本地配置（Git ignored，从模板复制）
│   ├── src/                   # ★ 应用源码（直接是包根）
│   └── resources/             # 可选：随包资源，没有该目录就不打包
├── tests/                    # 根 pytest.ini 统一收集
│   ├── app/                  # 应用测试与 fake Qt helper
│   └── tools/                # 基座测试；launcher 专属模块在其 builder 子目录
├── launcher/                 # C++ 启动器（CMake）
├── tools/
│   ├── build.py              # ★ 唯一公共构建入口
│   └── builder/             # 构建工具实现（见 §15）
├── runtimes/                 # 本地 runtime 缓存（git 忽略）
├── .cache/                   # PBS / pip 缓存（git 忽略）
├── build/                    # 仅旧缓存或显式覆盖时存在（git 忽略）
└── dist/                     # 最终产物（git 忽略）
```

---

## 5. 配置参考（应用 `pyproject.toml`，默认是 `app/pyproject.toml`）

仓库里入库的是模板 `app/pyproject.toml.example`，默认示例生效的是 Git 忽略的 `app/pyproject.toml`（`cp app/pyproject.toml.example app/pyproject.toml`）。自有应用通过 `--app DIR` / `BUILDER_APP_DIR` 指向自己的 `pyproject.toml`，schema 完全相同；此时不要求存在 `.example`。模板改了就进 Git，本地副本改了只影响你这台机器。文件缺失时 Build Tool 会报错并给出复制命令，不会静默使用模板。

模板里的 `[project] dependencies` 是空列表：模板入库、依赖入库就变成"克隆的人继承维护者的 pin"。要装的包写进本地副本即可；CI 构建仓库自带示例应用时自己注入依赖集合（见 §11）。

```toml
[project]
name = "builder"
version = "0.17.37"
# requires-python 未设置；兼容范围由依赖与实测证据确定。
dependencies = ["PySide6", "pyserial==3.5"]

[tool.builder]
entry = "main.py"                 # app/src 下的入口文件

[tool.builder.app]
name = "Upper"                    # 最终应用名（.app / 可执行文件 / 窗口标题，见 §10.2 与 README「App 名称」）
identifier = "com.example.pyupper" # macOS bundle identifier

[tool.builder.runtime]
provider = "pbs"                  # pbs | local
python = "3.15.2"                # 目标 Python 精确版本（同时有 Windows 官方 embed ZIP 与 7 个 PBS SDK）
# provider = "local" 时改为：
# runtime = "runtimes/{target}/{python}"
# sdk     = "build/local-sdk/{target}/{python}"

[tool.builder.pbs]
# release = "20230507"            # 可选，固定 PBS release；省略则自动解析

[tool.builder.dependencies]
# find_links = ["wheelhouse"]     # 离线/内网 wheel 目录
# no_index = true
# index_url = "https://pypi.tuna.tsinghua.edu.cn/simple"
# extra_index_urls = ["..."]
manylinux = ["manylinux_2_39", "manylinux_2_34"]  # Linux 兼容 baseline，从新到旧
timeout = 120                     # pip socket 超时（秒）
retries = 10                      # pip 重试次数

[tool.builder.native]
exclude = [                       # 丢弃无法在包内满足依赖的可选原生组件
  "PySide6/Qt/plugins/sqldrivers/*qsqlodbc*",
]

[tool.builder.cython]
include = ["*"]                   # 相对 app/src 的模块名 glob
exclude = []
merge = "all"                     # all = 单 bundle；directory = 按顶层目录；none = 每模块一个扩展

[tool.builder.build]
jobs = 0                          # 并行编译任务数；0 = 每 CPU 一个
incremental = true                # 只重编译变化的模块；false = 每次全量

[tool.builder.optimize]
profile = "safe"                  # safe | aggressive
remove_python_caches = true       # 删 __pycache__ / *.pyc
remove_tests = false              # aggressive 时自动 true
remove_docs = false
strip_native = false              # strip 原生二进制（macOS 会重新 ad-hoc 签名）
remove_runtime_pip = true         # 从打包副本里删 pip/ensurepip
rewrite_rpath = false             # Linux：把 RPATH 改写成 $ORIGIN（需要 patchelf）
qt = "imports"                    # all | imports | ["QtWidgets", ...]
# qt_software_opengl = false      # 删除约 20 MB 的 opengl32sw.dll
# qt_locales = ["zh_CN"]         # Qt 翻译白名单；"all" 保留整套
# qt_image_formats = ["gif", "ico", "jpeg"]  # 图片/图标插件白名单
# qt_platforms = ["windows", "cocoa", "xcb", "wayland", "offscreen"]

[tool.builder.windows]
architectures = ["x86", "x86_64", "arm64"]
[tool.builder.macos]
architectures = ["arm64", "x86_64"]
[tool.builder.linux]
architectures = ["x86_64", "arm64"]
```

Windows + PBS：发布 runtime 来自 python.org 官方 embeddable ZIP；PBS full SDK 只用于编译、目标 pip 解析和 Qt import 闭包，不会进入 dist。编译侧读的一切（`Python.h`、`libs/python3XX.lib`）都只从 SDK 取：发布 runtime 是嵌入形状，没有 `libs/`，也不是链接输入。官方 embed ZIP 的 `_pth` 和根目录 `.pyd` 布局由 launcher 处理，打包后的 launcher smoke 验证依赖 import。精确版本必须同时存在官方 ZIP 与 PBS SDK（例如 3.13.5；3.11.13 无官方 ZIP）。

### 环境变量

| 变量 | 作用 |
|---|---|
| `BUILDER_PYTHON` | 指定 Build Tool 解释器 |
| `BUILDER_TRACEBACK=1` | 构建失败时打印完整 traceback |
| `BUILDER_LOCKED=1` | 等价 `--locked` |
| `BUILDER_HTTP_TIMEOUT` / `BUILDER_HTTP_RETRIES` | PBS 下载超时/重试 |
| `BUILDER_PIP_TIMEOUT` / `BUILDER_PIP_RETRIES` | pip 传输超时/重试 |
| `BUILDER_HEADLESS=1` | 应用以 offscreen 方式建 Qt 窗口后退出（CI/smoke 用） |
| `BUILDER_NO_DIALOG=1` | launcher 不弹原生错误对话框，失败只走 stderr + 退出码（CI/smoke 必须设） |
| `BUILDER_LAUNCHER_CONSOLE=1` | Windows：构建控制台子系统 launcher，用于调试（等价 `-DBUILDER_LAUNCHER_CONSOLE=ON`） |
| `BUILDER_E2E=1` | 打开本地端到端测试 |

launcher 运行时还会向应用导出 `BUILDER_HOME` / `BUILDER_RUNTIME` / `BUILDER_SITE_PACKAGES` / `BUILDER_EXECUTABLE`，以及（仅当入口真是文件时）`BUILDER_SCRIPT`，见 §10.2。

---

## 6. 日常开发

### 6.1 直接开发，不打包

应用目录的 `src/` 就是普通 Python 包根（默认示例是 `app/src`），日常开发不需要打包：

```bash
cd app
PYTHONPATH=src python -c "from application import main; main()"
# 或
PYTHONPATH=src python src/main.py
```

注意：直接运行 `main()` 会尝试打开 Qt 窗口；CI/无显示环境加 `BUILDER_HEADLESS=1`。

还没装 Qt 时也能导入装配入口：`import application` 不加载任何 binding（见 §9.6），
`PYTHONPATH=src python -c "from application import run_application; run_application()"` 只打印问候语，不碰 Qt。

### 6.2 测试

```bash
python -m pytest tests -q                 # 单元 + 兼容性测试
BUILDER_E2E=1 python -m pytest tests -q  # 额外跑真实端到端（较慢，需 C 编译器）
```

单元测试用 Build Tool 的解释器跑；`test_e2e_local.py` 默认跳过。

### 6.3 VS Code

`.vscode/` 已内置：

- `launch.json`
  - **Python: app/src/main.py**：直接调试应用（`PYTHONPATH=app/src`，cwd=`app`）
  - **builder: packaged app**：执行 `tools/build.py --run`，构建并启动打包后的应用
- `tasks.json`
  - **builder: build** / **builder: run packaged app**
- `settings.json`：pytest 与 `app/src` 分析路径，并把 `build/`、`dist/`、`runtimes/` 排除出文件监视与搜索

`settings.json` 里的 `files.watcherExclude` / `search.exclude` 不是可选的整理项，删掉它们本机构建会重新变得不稳定：

1. Python 扩展会为每个工作区注册 `**/python` 的文件监视（`createPythonWatcher`）。构建过程中 runtime 的解释器一被创建或改写，扩展就把这个路径交给 `python-env-tools` 去 resolve。
2. resolve 会**真的执行**那个解释器（`python -c "import json, sys; ..."`），解释器启动时把 bytecode 写进自己所在的 runtime。
3. 构建随后清理这棵树，就撞上这些新写入：`FileNotFoundError: .../utf_8.cpython-311.pyc.<随机数>` 或 `OSError: [Errno 66] Directory not empty: .../__pycache__`。

`runtimes/` 同理：它是目标 runtime 缓存，构建会执行其中的解释器。`files.watcherExclude` 是唯一能挡住这条链路的东西（`search.exclude` 只影响搜索与扩展的 `findFiles` 扫描），`tests/tools/test_build_tool_compat.py` 有用例锁住这三项。

调试建议：

- 想调试 **打包结果**：用 "builder: packaged app"；想调试 **源码**：用第一个配置。
- 调试 Build Tool 自身：给 `tools/build.py` 打断点，`BUILDER_TRACEBACK=1` 让异常完整抛出。
- 打包后的 App 里源码已被 Cython 化，无法直接断点；要断点就调试源码配置。

### 6.4 增量编译

构建工具把每个应用模块的 Cython 产物与目标扩展缓存在 `$BUILDER_BUILD_ROOT/cache/`，并按内容判定是否需要重建：

- 生成的 `.c` 由源码、模块路径、Cython 版本与应用内 `.pxd/.pxi/.h/.hpp` 内容决定；当前声明文件采用保守全体失效策略；
- 目标扩展由**完整的编译命令行**（编译器、架构、ABI 后缀、SDK include 目录、优化开关）与**被编译的 `.c` 内容**决定。

所以只有真正变化的模块会重新 Cython 化并编译，其余直接从缓存复制。编译缓存还校验显式编译器、include 和 library 输入内容。两层是链式的：改一个 `.py` 只会让它的 `.c` 和它自己的扩展失效，删掉或改名的模块不会留下会被打包的旧产物（staging 只处理当前源码）。

合并模式仍按模块缓存生成的 `.c`，然后把组内的 `.c` 与生成的 `register.c` 一起构建为一个 bundle。缓存 key（`builder-merged-native-1`）包含翻译单元内容、链接命令和 MSVC 环境。`directory` 只重建改动所在的组；`all` 则需重建这个唯一的 bundle，但没改过的模块不必重新生成 `.c`。频繁迭代的大型项目可按需保留 `directory`。

Cython 与编译器调用都在线程池里并发执行，并行度由 `[tool.builder.build].jobs` 控制（默认 `0` = 每 CPU 一个任务）。

缓存是纯产物，随应用增长：`python tools/build.py --clean` 只删除解析后的构建根，保留 `dist/`。需要强制全量重编译时用 `incremental = false` 或先 `--clean`。

---

## 7. 命令参考

```bash
python tools/build.py                 # 完整构建（默认）
python tools/build.py --run           # 构建并运行（仅宿主平台目标）
python tools/build.py --verify        # 只做静态校验（可重复执行）
python tools/build.py --doctor        # 打印宿主/目标/工具链信息
python tools/build.py --lock          # 解析并写入 builder.lock.json
python tools/build.py --locked        # 只使用锁文件与本地缓存构建
python tools/build.py --release       # 构建 + 签名（+ macOS 公证）
python tools/build.py --clean         # 清空解析后的构建根，保留 dist/
python tools/build.py --target linux-arm64     # 指定目标
```

`--run` 只允许运行宿主平台目标；交叉目标可以 build/verify。

锁文件：`builder.lock.json` 记录 runtime/SDK 与 wheel 集合及校验值。`--locked` 不重新解析依赖，适合 CI 与可复现发布。

---

## 8. 依赖管理

### 8.1 解析语义（重要）

pip 的 `--platform` / `--python-version` **只影响 wheel 兼容标签**，环境标记（`sys_platform`、`python_full_version` 等）永远按**运行 pip 的那个解释器**求值。

因此 builder 在**宿主可执行目标 runtime** 时，直接用**目标解释器**解析依赖：

```
目标 3.10 + 宿主 3.11 时，bleak 需要 async-timeout（marker: python_full_version < "3.11"）
→ 用目标解释器解析才能正确带上它
```

交叉目标无法执行目标解释器，退回宿主解释器 + 显式标签参数；此时平台/版本标记按宿主求值，带平台标记的依赖可能解析失败。

### 8.2 Linux 兼容基线

`manylinux` 接受字符串或列表（从新到旧）。列表是必要的：PySide6 的 x86_64 wheel 是 `manylinux_2_34`，aarch64 是 `manylinux_2_39`。它约束 wheel 的 glibc 基线；完整产物还受 runtime、编译输出和采集的宿主库 ABI 约束，发布构建应在支持的最低发行版上执行。

### 8.3 离线 / 内网

```toml
[tool.builder.dependencies]
find_links = ["wheelhouse"]
no_index = true
```

### 8.4 原生依赖闭包

打包时会扫描 site-packages 里的原生文件，递归解析依赖并复制缺失库，macOS 上把 install name 改写成 `@loader_path/...` 并重新 ad-hoc 签名。找不到的依赖是**硬错误**（不会静默产出坏包），可用 `[tool.builder.native].exclude` 显式丢弃可选组件。

runtime 的 libpython、stdlib 扩展也参加闭包；找到已在包内的库后继续递归检查。
文件发现按目标格式的文件头进行，覆盖 Linux `.so.N`、SONAME 符号链接和无后缀 ELF。
Windows 的 `vcruntime140*.dll` 属于需随包解析的运行库，不再假设目标电脑已安装 VC runtime。
Linux 仍要求库的 RPATH/运行环境符合目标系统契约；仅在文件树中找到库不等于动态加载器能加载。
原生 Linux 构建还会从 `ldconfig -p` 读取缺失的非系统库（例如 GLib、zlib、zstd、
D-Bus、Fontconfig），筛选目标架构并排除 CPU 专用 hwcaps 变体，复制后继续检查传递依赖。
交叉构建不借用宿主库；静态验证始终只检查产物。新增库及其调用者用 `patchelf`
补齐包内相对搜索路径，保留已有 RPATH/RUNPATH 条目与继承语义。未引入外部库的
wheel 不受影响；`rewrite_rpath=true` 才显式请求整体替换。库或必要工具缺失会明确失败。

可重定位 ELF/Mach-O 对象、universal 容器里的 LLVM bitcode 和调试镜像属于编译输入，
不进入加载依赖闭包。使用 `local` runtime 时，需连同标准库扩展依赖的非系统库一起提供；
复制宿主 Python 的 stdlib 目录并不等于完整运行时。Linux E2E 夹具用 `ldd` 收集可信宿主
解释器的依赖，再用 `patchelf` 改为包内相对搜索路径；生产缺库检查不因此放宽。

自带的原生输入保持散文件，只有本次编译出的扩展进入 egg。扩展若直接链接自定义库，
当前 egg 独立缓存布局不能保证这些相对链接有效，`--verify` 会明确失败并提示 `--no-egg`；
关闭 egg 后按正常闭包处理，不能靠构建机已有的库冒充可部署产物。

---

## 9. Qt 应用

### 9.1 引用 Qt：只 import `utils.qt_compat`

应用代码不直接 import binding，而是从这个 shim 拿模块对象：

```python
from utils.qt_compat import QtCore, QtWidgets, Signal

class Window(QtWidgets.QMainWindow):
    closed = Signal()
```

`utils.qt_compat` 是**模块代理**，不是函数表：`QtWidgets`、`QtCore`、`QtNetwork` 这类名字在被访问时才解析成当前 binding 的同名子模块，返回的是真正的模块对象，所以 IDE 能补全 `QtWidgets.QMainWindow`、能跳转定义、类型检查读 `TYPE_CHECKING` 分支里的 PySide6 stub（开发环境装 PySide6 就够）。运行期按 `PySide6` → `PyQt6` → `PySide2` → `PyQt5` 取第一个可用的，并在进程内固定——同一个解释器加载两个 binding 会直接崩，所以这个选择不做动态切换。

规则：

1. import `utils.qt_compat` 本身不加载任何 binding，没装 Qt 的环境里也能 import、lint、Cython 编译；
2. 拼错的子模块（`QtWidget`）在 import 那一行就报 `ImportError`，不会拖到用的时候；
3. `Signal` / `Slot` 由这里转出：PySide 侧是 `Signal`/`Slot`，PyQt 侧是 `pyqtSignal`/`pyqtSlot`，应用代码只写一种拼法；
4. 整个 `app/src` 里只有 `utils/qt_compat.py` 允许出现 binding 名，`tests/app/test_qt_compat.py` 用 ast 不变式锁住这条；换 binding 只改 `app/pyproject.toml` 的依赖，应用代码与 Qt 剪枝都跟着走；
5. 应用自己的模块也别在模块级 import Qt：`mvvm/views/*.py` 和 `mvvm/mvvm_bootstrap.py` 把 Qt 名字放在真正建窗口的那个函数里（见 §9.6）。模块级 import 会让「import 应用入口」变成「必须装 Qt」——pytest、pyflakes、Cython 编译全被拖进来，而它们本来不需要 binding。
6. 事件循环也从这里进：Qt6 的入口叫 `exec`，Qt5 只有 `exec_`，应用代码写死任一个就等于绑死一个 Qt 大版本（PySide2 包会开完窗口再崩在 `AttributeError: ... has no attribute 'exec'`）。唯一入口是 `utils.qt_compat.exec_loop(app)`，`app/src` 里再出现 `.exec(`/`.exec_(` 会被 `tests/app/test_qt_compat.py` 的 ast 不变式拦下。

### 9.2 窗口与 headless

应用入口建议：

```python
def main() -> int:
    run_application()      # 打印/初始化
    return run_gui()       # 打开 Qt 主窗口
```

`run_gui()` 在 `BUILDER_HEADLESS=1` 时用 offscreen 平台建同一个窗口、跑一次事件循环后退出并打印 `GUI OK offscreen`。CI 与 smoke 靠这个在不接显示器的环境里验证 Qt 真的可用。

### 9.3 按 import 裁剪（体积关键）

PySide6 的 wheel 会带上整个 Qt，`QtWebEngineCore` 一个约 450 MB。开启：

```toml
[tool.builder.optimize]
qt = "imports"
```

规则：

1. 用 `ast` 读 `app/src` 每个文件的 import 语句（多行括号 import 一样算；函数内的 import 也在遍历范围里，所以 `mvvm/views` 在 `__init__` 里 import 的 Qt 名字不会被漏掉）：直接写 binding 前缀（`PySide6.QtWidgets`）和走 shim（`from utils.qt_compat import QtWidgets`）归到同一个 Qt 模块名，具体是哪个 binding 由 site-packages 里实际存在的那个决定；解析不了的源文件直接报错，不静默降级；
2. 用目标解释器导入并解析**传递闭包**；
3. 删除未用到的 wrapper 模块、Qt 库、插件类别、QML 树、shiboken QML 辅助库、Qt 工具二进制、工具翻译；
4. 插件按**依赖的 Qt 模块**判定：需要额外 Qt 模块的插件（如虚拟键盘输入法插件拉 QtQml/QtQuick、`libqpdf` 拉 QtPdf）会被删除；**平台插件类别永不裁剪**（删了应用起不来）；SVG 图标插件走例外保留。

实测（PySide6 6.11.0，macOS arm64）：staging 的 `site-packages` **1.2 GB → 109 MB**（PySide6 本体 1.2 GB → 105 MB），打包后 `dist/Upper.app` 100 MB、其中 PySide6 58 MB。

`strip_native = true` 的实测收益（同一产物，macOS arm64）：

| | `dist/Upper.app` | `bundle/builder.dat` |
| --- | --- | --- |
| `strip_native = false`（默认） | 75 MB | 981 KB |
| `strip_native = true` | **68 MB（−9.3%）** | **832 KB（−15.2%）** |

启动耗时不受影响（交错 A/B 各 12 次：未 strip 301–326 ms，strip 300–314 ms，落在噪声内）。
`strip_native` 同时覆盖 runtime 的 `libpython`、第三方扩展，以及**本次构建产出的应用扩展**——
最后一项需要 `strip_packed_extensions()` 在 `pack_egg()` 之前执行：`bundle_native_dependencies`
在更晚的步骤才跑，只能看到仍散落在 `site-packages` 的文件，已经封进 egg 的扩展它永远看不到。
在 egg 之前 strip 也让认证 tag 计算在字节定稿之后，不会出现"签名后改字节"的问题。
macOS 上 strip 会使 Cython 链接时产生的 ad-hoc 签名失效，因此随即重新 ad-hoc 签名。

限制：动态加载（`importlib`、QML 内 import）静态看不到，这类应用请显式写模块列表；交叉目标无法执行目标解释器，会保留完整 Qt。

#### Qt 可选负载开关

`qt = "imports"` 只决定“保留哪些 Qt 模块”。wheel 里仍有几类按名字动态加载、
import 永远看不到的负载，可以用下列开关继续裁剪；不写时保持旧行为，
`qt = "all"` 时这些开关全部不生效：

```toml
[tool.builder.optimize]
qt_software_opengl = false                  # 删除 opengl32sw.dll（约 20 MB）
qt_locales = ["zh_CN"]                     # 翻译白名单；"all" 为全部
qt_image_formats = ["gif", "ico", "jpeg"]  # 图片/图标插件白名单
qt_platforms = ["windows", "cocoa", "xcb", "wayland", "offscreen"]
```

- `qt_locales` 写精确 locale（`zh_CN`）只保留该变体；写语言（`zh`）还会保留
  `zh_TW` 等地区变体；glob 也可以。
- `qt_image_formats` 对应 Qt 的 imageformats 插件。PNG 编译在 QtGui 内，不需要
  插件；列表里没有 `svg` 时，`qsvgicon`、`qsvg` 以及只被它们引用的
  `Qt5Svg`/`Qt6Svg` 一起删除。
- `qt_platforms` 按去掉 `q`/`lib` 前缀和扩展名后的名字匹配，因此
  `qwindows.dll`、`libqcocoa.dylib`、`libqxcb.so`、`libqwayland-*.so` 和
  `qoffscreen.dll` 共用一份配置。`qwebgl` 始终删除，`qoffscreen` 供无头 smoke
  测试使用。
- 与开关无关，Qt 裁剪还会删除绑定包里的 `docs`、`scripts`、`support`、
  `*.lib`，以及 shiboken 里只服务 C++ 工具链的 `vcamp140.dll`、
  `concrt140.dll`、`vcomp140.dll`。

### 9.4 通用裁剪接口（`[tool.builder.trim]`）

按 import 裁剪只能处理 Qt 能通过 import 证明的负载。开发负载由代码内置的
全局规则直接删除，不写进配置：

- `site-packages`：`**/*.pyi`（类型存根），以及
  `PySide*/`、`PyQt*/` 下的 `examples` 和 `include`；
- `runtime`：`**/idlelib`、`**/test`、`**/tests`、`**/include`、
  `**/pkgconfig`（CPython 的开发工具、测试和 C 头文件）。

全局规则先于 preset 和项目配置生效，Windows / macOS / Linux 行为一致。`keep`
仍然优先。默认 `safe` 保留 `dist-info` / `egg-info`：版本查询和插件 entry points
都依赖这些运行时数据。需要保留某个包自带的 tests 或 Tk 时，用
`site_packages_keep` / `runtime_keep` 把路径保护起来。

Tk/Tcl 是否保留取决于应用，所以留在配置里按项目选择：

```toml
[tool.builder.trim]
preset = "safe"
site_packages = []
site_packages_keep = []
runtime = [
  "**/tkinter",
  "**/tcl[0-9]*",
  "**/tk[0-9]*",
  "**/itcl[0-9]*",
  "**/thread[0-9]*",
]
runtime_keep = []
```

两棵树的模式分别相对 `site-packages` 与打包副本里的 `runtime` 根目录。规则：

- `*`、`?`、`[...]` 只匹配单层目录，`**` 跨目录；`**/*.pyi` 也匹配根目录下的存根；
- 命中目录时删除整棵子树；
- `keep` 优先于删除，并保护匹配路径的整个子树；
- 删除父目录但 keep 了其中某个文件时，父目录保留，其余子项仍然删除（不会因为
  父目录被 keep 就整棵留下）；
- 只接受相对路径。绝对路径、盘符、`.`、`..`、空段和空模式在构建开始前报错，
  避免配置错误删到裁剪根之外；
- 裁剪只作用于 staging 的构建副本，不改 `runtimes/`、wheel 缓存或 `app/src`。

`preset` 有三档：`safe`（默认）只使用全局规则加显式规则；`release` 显式删除
安装元数据；`minimal` 在 release 之上再展开
`opengl32sw.dll`、`qdirect2d`/`qminimal` 平台插件、`translations/*.qm`、
`qwebp`/`qtiff` 图片插件和 Tk/Tcl runtime 目录。预设模式与显式模式合并后去重，
`keep` 仍然优先；未知预设名在构建开始前报错。也可以只在本次构建使用
`--trim-preset minimal`，不写回配置文件。

minimal 的模式不能按某一种 wheel 布局写死。Qt 的 wheel 至少有三类布局：
Windows 的 PySide 把 DLL 和 `plugins` 平铺在 binding 目录下；macOS/Linux 的
PySide 把它们嵌在 `PySide6/Qt/`；PyQt5/PyQt6 在**所有平台**都嵌在
`PyQt5/Qt5/`、`PyQt6/Qt6/`。因此预设写成 `PySide*/**/plugins/...`、
`PyQt*/**/plugins/...`，`**/` 允许零层或多层目录，四种布局用同一组规则命中；
`examples`、`include`、`opengl32sw.dll` 和翻译目录同理。单层的
`*/plugins/...` 只能命中 Windows 平铺布局，在 POSIX 和 PyQt 上会静默变成
no-op。`qt_prune._qt_layout()` 也按 `Qt`、`Qt5`、`Qt6` 探测 payload 根目录，
不再假设它一定叫 `Qt`。

实测 Windows x86_64/PySide2 包从 92.4 MB/279 文件降到 64.6 MB/221 文件；
Windows 平铺、`PySide6/Qt`、`PyQt5/Qt5`、`PyQt6/Qt6` 四种布局由单元测试覆盖。
风险：minimal 会让没有可用 OpenGL 驱动的 VM/RDP 机器起不来，并移除 Qt 翻译和
WebP/TIFF 解码；默认保持 `safe`。完整构建只在 Windows x86_64 上跑过，
macOS/Linux 需要在对应宿主执行一次全量构建确认。

删除 `dist-info` / `egg-info` 后，运行时调用 `importlib.metadata.version(...)` 或
`pkg_resources.require(...)` 和插件 entry points 会失去数据。默认 safe 保留它们；
选择 release/minimal 的项目用 `site_packages_keep` 保住对应分发，例如：

```toml
site_packages_keep = ["pkg-1.0.dist-info/**"]
```

单次构建可以追加规则，四个参数都可重复，并叠加在全局规则和配置之上：

```bash
python tools/build.py \
  --trim-site "PySide2/translations/*.qm" \
  --trim-site-keep "PySide2/translations/qtbase_*.qm" \
  --trim-runtime "**/tkinter" \
  --trim-runtime-keep "**/tkinter/__init__.py"
```

`--trim-preset minimal` 选择激进预设，同样只作用于本次构建。日志会分别打印
site-packages 与 runtime 释放的文件数、目录数和字节数。自定义规则
仍需避开运行时真正依赖的内容：动态 import、按文件名加载的插件、`opengl32sw.dll`
和 `qoffscreen` 平台插件都有独立的保留逻辑，不要用删除规则覆盖它们。

Qt 自动裁剪本身也覆盖了这些固定负载：`PySide*/` 与 `PyQt*/` 下的
`examples`、`include`，未使用 `QtWebEngineCore` 时的 `resources`，以及
`qwebgl` 平台插件（它会牵连 QtQuick/QtQml；`qoffscreen` 保留给 headless 冒烟）。

### 9.5 加密 egg（默认开启）

`[tool.builder.egg]` 把应用自己的 Python 模块与本次构建产出的扩展收进一个
`bundle/builder.dat`，不再以散文件留在 `site-packages`。格式是
`MAGIC2 (8 字节) + SALT (16) + TAG (32) + XOR(zip, SHAKE-256(key + SALT))`，
`TAG = SHAKE-256(key + MAGIC2 + SALT + ciphertext)[:32]`。launcher 在导入入口前
安装 loader。

**认证（0.17.34 起）**：`TAG` 让归档具备完整性校验。重打包、改一个字节、
或用自己的 zip 顶替 `bundle/builder.dat`，都会在导入任何模块之前失败
（`egg authentication failed` / `egg is not authenticated`）。认证是强制的：
launcher 与构建期工具都只接受 MAGIC2，v1 归档（只有 `MAGIC`）与手搓普通 zip
一律被拒绝。

**性能**：launcher 在初始化 CPython 前读取、验证 TAG 并解密一次，再在进程内把
同一份 ZIP 字节和 TAG 交给 Python loader。两个阶段不再各自读盘和解密，也不会额外
写一份明文 ZIP；已有 extract 缓存键不变。构建期单独调用 loader 仍自行打开归档。
TAG 取代了旧格式解密后的全量缓存哈希，`sha3.h` 也改为按 64 位 lane 处理。
历史实测同一 1.4 MB 产物（macOS arm64，`BUILDER_SMOKE=1`）：

| 版本 | egg 读取 | 启动总耗时 |
| --- | --- | --- |
| 0.17.32（v1，无认证） | 13.1 ms | 308–328 ms |
| 0.17.34（v2，带认证） | 10.1 ms | 286–294 ms |

Windows x86_64、1.4 MB 产物上，launcher 验签解密后把明文直接交给 Python loader，
Python 侧 `install()`（不含解释器启动）从 20.4 ms 降到 2.9 ms；这避免了同一次启动
对 egg 做第二遍 SHAKE-256，实测 bootstrap 阶段约减少 12–15 ms。剩余热启动成本
主要在 CPython 初始化、loader/`zipfile` 导入和 PySide2 导入；首次启动还要写
bundle 缓存。

**密钥**：`key_hex` 仍编译进 launcher（否则 loader 无法解密），但不再以可读的
十六进制字符串存在——生成器写成 `key ^ mask` 与 `mask` 两个字节数组，launcher 在
运行时重组成字符串。这让 `strings launcher | grep` 找不到密钥；挡不住调试器，
这是本地解密器的固有边界。

加密默认开启：配置里没有 `[tool.builder.egg]` 段时也按 `enabled = true`
处理；`--no-egg` 只对本次构建关闭，配置里写 `enabled = false` 才会长期关闭。

```toml
[tool.builder.egg]
enabled = true
key_hex = "047636cf3ddbaae2346f597256416e858ee0b7c8b7448221e5babfbb4f74c20d"
backend = "auto"          # auto | memory | extract
compression = "deflated"  # deflated | stored | lzma
```

**进 egg 的东西**：应用 `src` 下的 `.py` 和应用自带的其它非原生文件、本次构建
编译出的 `.pyd`/`.so`。**不进 egg 的东西**：第三方 wheel、runtime，以及
`[tool.builder.native]` 依赖闭包要检查的 `.dll`/`.so` 等原生输入——它们必须
留在 `site-packages`，否则 `bundle_native_dependencies` 看不到。

后端：

- `memory`：仅 Windows。扩展用 vendored `_memimporter` 从内存映射，需要 PATH
  里能找到 Zig，`$BUILDER_BUILD_ROOT/cache/memimporter/<target>/_memimporter.pyd` 会缓存。
- `extract`：所有平台。启动时解密到按内容寻址的缓存目录并插入 `sys.path`。
  目录名是认证 TAG：首次启动解压一次并写入 `.complete` 标记，后续启动直接复用；
  egg 内容变化时目录名随之变化，不存在的缓存会重新解压。
  缓存是**明文**，所以复用前会按归档内的成员清单逐个核对 SHA-256——被改过的
  缓存目录会被删除重建，而不是带着改动继续运行（`BUILDER_EGG_CACHE_VERIFY=0`
  可关闭这项检查，换取一点启动时间）。实测开启校验与关闭校验的启动耗时落在
  测量噪声内（277–294 ms vs 280–306 ms），默认保持开启。
  缓存根默认是 `~/Library/Caches/builder/eggs`（macOS）、
  `%LOCALAPPDATA%/builder/cache/eggs`（Windows）、
  `$XDG_CACHE_HOME/builder/eggs` 或 `~/.cache/builder/eggs`（Linux），
  `BUILDER_EGG_CACHE` 可覆盖；目录无法创建，或现有目录因权限、只读文件系统无法
  创建解压 staging 时，Python loader 改用系统的 `builder_egg_*` 临时目录。
  归档读取、解压及其他写入错误不会按权限问题隐藏。
  缓存目录名就是认证 TAG，因此每次发布都会产生新目录；loader 发布新条目后会删掉
  更早的条目，只保留当前和上一版（`CACHE_KEEP = 2`），上一版留着是为了回滚时仍能
  热启动。launcher 的 `merged-<tag>` 缓存同理（保留当前 + 最新一个旧条目）。删除是
  尽力而为：另一个实例可能正在用旧条目，残留目录只占磁盘，不影响启动。
  Linux 没有稳定的内存 dlopen 接口；macOS 的 hardened runtime 还要求缓存
  目录里的 `.so` 通过签名校验，否则需要
  `com.apple.security.cs.disable-library-validation`。
- `auto`：Windows 且 `_memimporter` 能导入时用 memory，否则 extract。Windows
  上编译失败只打印 warning；显式 `memory` 则报错。

**合并扩展**：模板使用 `merge = "all"`，把选中的应用叶子模块链接为一个
`builder__all<扩展后缀>`，启动时只加载一个应用原生 bundle。
`merge = "directory"` 仍按顶层目录分组，根目录模块单独成组；已有配置不会自动迁移。
两种模式的 bundle 都放在
`site-packages/builder_bundles/`，再以 **`ZIP_STORED`** 写进 `builder.dat`
（launcher 在 `Py_Initialize` 之前读归档，没有 zlib/lzma 可用，所以这些 entry
不能压缩）。`__init__.py` 不参与合并，仍以 `.py` 包标记进入 egg。launcher
启动时从 egg 取出 bundle 到内容寻址缓存
（`<cache>/eggs/merged-<TAG 前 16 字节的十六进制>/`），`dlopen` 后调用
`builder_register_modules()`，由它用 `PyImport_ExtendInittab` 在解释器初始化
前注册所有模块名。Python 层的 egg loader 会跳过 `builder_bundles/`，不会重复
解压。`--verify` 会检查 bundle 在 egg 内、`site-packages` 没有散落副本、entry
是 `ZIP_STORED`、架构与 target 一致。

launcher 内嵌 loader 源码、key 与 backend，并在运行入口前调用
`install_from_launcher()` 交接已认证的归档；`BUILDER_EGG` 指向包内的
`bundle/builder.dat`
（Windows/Linux 在可执行文件旁，macOS 在 `Contents/Resources/`）。stage 下的
`egg.json` 记录本次构建实际使用的 key/backend/compression；`--verify` 和冒烟
以它为准，因为 `--egg-key` 等覆盖不会写回项目配置。

单次构建覆盖：

```bash
python tools/build.py --egg
python tools/build.py --no-egg
python tools/build.py --egg --egg-key <HEX> --egg-backend extract --egg-compression lzma
```

验证点：`--verify` 检查 `bundle/builder.dat` 存在、MAGIC2 正确、**认证 TAG 通过**、
成员可解、成员清单覆盖每个成员且摘要为 SHA-256，并确认已打包的应用文件不再以散文件
出现；它还断言 launcher 二进制里不含明文十六进制密钥（`egg key not stored as plain
hex`）。`backend = memory` 的 stage 还必须带 `_memimporter.pyd`。冒烟脚本内嵌同一份
loader，先 `install()` 再导入入口。

边界：这是混淆而不是现代密码学——key 编在 launcher 里，有决心的逆向者仍能
取回；它也不会显著缩小产物，runtime/第三方 wheel/Qt 才是体积大头，裁剪仍用
§9.3/§9.4。memory 后端下模块的 `__file__` 是 `bundle/builder.dat` 内的虚拟路径，依赖
真实文件路径的代码需要自己处理；extract 后端则指向临时目录。

### 9.6 MVVM 应用骨架

`app/src/mvvm/` 是一个能跑的最小 MVVM 骨架，依赖方向单向：View → ViewModel → Model/Service，反向靠属性的变更通知回来。

```text
app/src/
├── main.py                  # 入口，只把控制权交给 application.py
├── application.py           # ★ 装配处：唯一同时认识下面四层的文件
├── utils/qt_compat.py       # Qt 名字的唯一入口（见 §9.1）；utils/ 也是 launcher 契约的家
└── mvvm/
    ├── core/                # ObservableProperty / RelayCommand / 工厂 / ViewModel 基类
    ├── models/              # 数据与业务规则
    ├── view_models/         # 界面状态与命令
    ├── views/               # 渲染与绑定
    └── services/            # 被注入的能力（通信、仓库、后端）
```

规则：

1. `application.py` 负责创建与连接对象；View 可以引用 ViewModel 类型，ViewModel 可以引用 Model/Service 类型，下层不反向 import View。替换依赖时在装配处传入新实现；
2. `models/`、`view_models/`、`services/` 不 import Qt——它们只持有数据和命令，界面能不能显示与它们无关；
3. Qt 名字在真正建窗口的地方才 import（`MainWindow.__init__`、`create_application()`），所以 `import application` 不加载任何 binding；
4. 「服务」是注入进去的能力，不是全局单例：`GreetingService` 由装配处注册进容器，再传给 ViewModel；
5. 一个 ViewModel 可以配多个 View。绑的是属性与命令，不是控件——同一份状态换一个窗口照样能用。

容器 API（`mvvm/mvvm_application.py`）：

```python
application.register_service("greeting", GreetingService())
application.resolve_service(GreetingService)          # 按类型取；按名字取用 get_service()
application.register_viewmodel("main", MainViewModel(...))
application.get_viewmodel("main")
application.register_view("main", MainWindow(...))
application.get_view("main")
application.start()   # 置位运行标记 + 依次 show 所有已注册 View
application.stop()    # 逐个 close/dispose View → dispose ViewModel → 清空两类注册表
```

`MVVMQtApplication`（`mvvm/mvvm_bootstrap.py`）固定顺序：`setup()` 建容器 → `initialize_viewmodels()` → `initialize_views()` → `start()`。运行中的 `prepare()` 复用当前对象图。`run()` 通过 `utils.qt_compat.exec_loop()` 进入事件循环；`run(headless=True)` 只调用一次 `processEvents()`。两条路径均在 `finally` 中停止容器，装配或事件处理抛异常也清理已注册对象。Qt6 的循环入口叫 `exec`、Qt5 只有 `exec_`，适配由 shim 负责（见 §9.1）。子类只写两个初始化钩子；headless 的平台环境变量必须在创建 QApplication 前设置，示例 `run_gui()` 已负责此步骤。

资源归属：View 只解除自己创建的属性绑定、命令信号和额外订阅，不能销毁共享 ViewModel；容器在所有 View 清理之后释放已注册的 ViewModel。手工创建、未注册到容器的 ViewModel 由创建方调用 `dispose()`。直接调用 `prepare()` 的嵌入者负责最终 `quit()`；通常使用自带清理的 `run()`。

绑定 API（`mvvm/views/base_view.py`，View 继承 `ViewBase`）：

```python
self.bind_property("message", label, "setText")       # 属性 → 控件：setter 方法被调用，普通属性才 setattr
self.bind_command("show_about", button)               # 命令 → 控件事件（默认 clicked）
binding = self.bind_property("title", line_edit, "setText", getter_name="text")
binding.update_viewmodel_from_ui()                    # 反向：UI → ViewModel
```

双向绑定必须显式给 `getter_name`，缺了直接抛 `ValueError`：Qt 的 setter 与 getter 不同形（`setText`/`text`、`setWindowTitle`/`windowTitle`），从 setter 反推 getter 猜错了就是静默读错值。

示例：桌面上的「关于 MVVM 架构」按钮。它是这个骨架的参考实现，整条链路没有一处绕过 ViewModel：

```text
MainWindow 的按钮 ─CommandBinding→ MainViewModel.show_about_command
                                        └─ about_visible = True
                                                │（ObservableProperty 通知）
MainWindow._on_viewmodel_property_changed ─────→ AboutWindow.show()
AboutWindow 的「关闭」按钮 ─CommandBinding→ MainViewModel.hide_about_command → about_visible = False → AboutWindow.close()
```

按钮链路通过 `about_visible` 驱动窗口：ViewModel 不认识具体窗口。主窗口拿到的「关于」视图是构造参数（`MainWindow(viewmodel, about_window)`），不是自己创建它；主窗口的额外属性订阅会在 `dispose()` 中解除。
原生关闭或拒绝对话框通过 `finished` 信号绑定同一个 `hide_about` 命令，避免窗口已经关闭但 `about_visible` 仍为 True，导致按钮无法再次打开。信号语义见 [Qt QDialog 文档](https://doc.qt.io/qtforpython-6/PySide6/QtWidgets/QDialog.html#PySide6.QtWidgets.QDialog.finished)。
「关于」视图照常注册，但首次显示才创建 Qt 控件并读取最新的 ViewModel 内容。同步命令
不加载异步运行时；`AsyncRelayCommand.execute()` 首次调度时才导入 `asyncio`。

---

## 10. 启动器契约（launcher）

`launcher/` 是一个**不链接 libpython** 的 C++ 可执行文件：它在运行时用 `dlopen`/`LoadLibraryEx` 从 bundled runtime 里解析 CPython 符号（`PyConfig_InitIsolatedConfig` 等），因此同一份 launcher 源码可以为任意目标 Python 版本构建，换 runtime 不需要重新链接。

### 10.1 入口解析

安装根由操作系统报告的真实可执行路径派生（Windows `GetModuleFileNameW`、macOS
`_NSGetExecutablePath`、Linux `/proc/self/exe`），不使用调用方可任意指定的 `argv[0]`。
因此从 PATH、不同工作目录或符号链接启动仍能找到同一 runtime；导出的 executable
和 Python 的 `sys.executable` 也是该绝对路径。Windows 缓存路径用宽字符环境 API 读取。
launcher 不修改安装目录中的 `python*._pth`；显式 PyConfig 路径生效，原 sidecar 保持原样。
在任何 `PyConfig_SetString` 调用之前，launcher 通过隔离的 `PyPreConfig` 显式启用
UTF-8，避免 Linux 的默认 C locale 把中文安装路径按 ASCII 编码；不依赖用户 locale
或 `PYTHONUTF8` 环境变量，也不修改进程 locale。

入口程序**编译在 launcher 里**。打包时 `package.write_embedded_source()` 生成 `builder_embedded.cpp`（入口程序 + smoke 程序的 C++ raw string 字面量），CMake 通过 `-DBUILDER_EMBEDDED_SOURCE=` 把它编进 launcher，并定义 `BUILDER_HAS_EMBEDDED_SOURCE` 让 `PyUpper.cpp` 知道符号存在。入口本来就是从 `[tool.builder].entry` 生成的那三行，没有第二份手写副本，改个名字（`Upper.app` → `Renamed.app`、`Upper.exe` → `Renamed.exe`）也不用动任何东西。

产物因此**不再有 `.int` 文件**：老布局里的 `<App>.int`、改名安全副本 `_builder_static.int`、以及构建验证数据 `<App>.smoke.int` 都是同一个程序的冗余副本，现在都只在 launcher 里存在一份。`--verify` 断言两件事：产物里没有 `.int` sidecar，且 launcher 二进制里能读到 `entry_source()` 的字节——后者是"编译进去的入口就是配置里那个入口"的证明，文件存在性检查做不到这点。

**只有手工构建的 launcher（没有生成源可内嵌）才走文件链**，用自身文件名（stem）在 bundle 根目录按顺序找：

1. `<stem>.int`（文档化布局）
2. `<stem>.py`
3. `<stem>.pyw`
4. `_builder_static.int`（**改名安全兜底**）

内嵌优先于文件链：打包的 launcher 不看旁边有没有脚本，老布局残留的 sidecar 不能 shadow 编译进去的入口。`BUILDER_SMOKE=1` 时跑内嵌 smoke 程序（手工构建回退到 `<stem>.smoke.int`）。

内嵌入口用 `exec(compile(source, ENTRY_FILE, "exec"))` 执行，`__file__` 就是 launcher 自身；文件入口仍走 `runpy.run_path()`。差别之一：`runpy` 的 `_ModifiedArgv0` 会把 `sys.argv[0]` 临时改成入口文件路径，内嵌执行时 `sys.argv[0]` 保持 launcher 路径。

### 10.2 导出给应用的变量

| 变量 | 值 |
|---|---|
| `BUILDER_HOME` | 入口所在目录（macOS：`Contents/Resources`） |
| `BUILDER_RUNTIME` | bundled runtime 根 |
| `BUILDER_SITE_PACKAGES` | `site-packages` |
| `BUILDER_SCRIPT` | 实际选中的入口文件；入口编译在 launcher 里时**不导出**（指向不存在的文件比不说更糟） |
| `BUILDER_EXECUTABLE` | launcher 绝对路径 |
| `BUILDER_APP_NAME` | 打包时编译进 launcher 的应用名（改名不会变） |

应用侧取资源目录用 `utils.paths.resource_root()`：优先 `BUILDER_HOME/resources`，没有该变量时才回退到"数父目录"。数父目录只对某一天的目录布局成立，launcher 才知道真实答案。`app/resources` 是**可选**的：目录不存在时产物里就没有 `resources/`，调用方要按"可能不存在"处理。

应用名同理只有一个来源：`app/pyproject.toml` 的 `[tool.builder.app].name`（改应用名只改这一行，工作副本与 `app/pyproject.toml.example` 两份都要动，操作步骤与旧产物残留的坑见 README「App 名称」）。打包链由它派生 `.app`/可执行文件/`Info.plist`/Windows 版本资源的名字，并把它编译进 launcher；运行时应用统一调 `utils.paths.app_name()` 读取（先看 `BUILDER_APP_NAME`，开发态没有 launcher 时回读同一个 `pyproject.toml`）。**不要**从 `BUILDER_EXECUTABLE` 或 `argv[0]` 推名字——可执行文件是允许改名的，也不要在应用代码里硬编码第二份。

### 10.3 失败可见性

- 致命错误（入口缺失、runtime 加载失败、解释器初始化失败、应用抛未捕获异常）先写 stderr，再按需弹**原生对话框**：Windows `MessageBoxW`、macOS `CFUserNotification`、Linux `zenity`（退回 `xmessage`）。macOS 的对话框有 120 s 超时，无人值守不会挂死。
- 已经能看到 stderr 时不弹窗：设置了 `BUILDER_NO_DIALOG`，或 stdout/stderr 是 tty。**CI 与 smoke 必须设 `BUILDER_NO_DIALOG=1`**。
- 应用抛未捕获异常时，bootstrap 按需导入 traceback 并将错误写进 `TMPDIR/builder-<pid>.log`；`Py_FinalizeEx` 之后 launcher 检查该文件并把它作为致命错误上报，然后删除。双击启动（没有终端）也能看到 traceback，且不会在包里留下垃圾文件；正常的内嵌入口也不会导入仅文件入口使用的 `runpy`。
- 退出码：1 无 argv / 未捕获异常，3 入口缺失，4 libpython 加载失败，5 符号缺失，6 配置失败，7 初始化失败，8 `PyRun_SimpleString` 缺失，9 launcher 内部异常。

### 10.4 平台差异

- **Windows**：默认编译成 GUI 子系统（`WIN32_EXECUTABLE`），双击不弹控制台；从 cmd/PowerShell/CI 启动时用 `AttachConsole(ATTACH_PARENT_PROCESS)` 接管父控制台，**已有的重定向优先**（`> run.log` 不会被抢走）。入口是 `wWinMain`，宽命令行统一转 UTF-8 后再处理，非 ASCII 安装路径不会乱码。链接静态 CRT（`/MT`），目标机不需要 VC++ 运行库。调试时用 `BUILDER_LAUNCHER_CONSOLE=1` 构建控制台版本。runtime 目录里的 `python3.dll` 是稳定 ABI 转发层，只再导出受限 API，`PyConfig_*` 不在其中；launcher 会把该目录下所有 `python*.dll` 都加载（abi3 扩展按名字 import 转发层，必须留在已加载模块表里），入口点则从真正导出它们的那一个（`python3XX.dll`）解析。官方 embeddable runtime 没有 `DLLs/`，标准扩展（`_socket.pyd`、`_ssl.pyd` 等）直接躺在 `python3XX.dll` 旁边，所以 launcher 在 `DLLs/` 不存在时把 runtime 根目录当作扩展目录。
- **macOS**：入口在 `Contents/MacOS`，资源 / runtime / site-packages 都在 `Contents/Resources`；链接 CoreFoundation 以使用 `CFUserNotification`。
- **Linux**：单目录布局，`libpython3.x.so` 以 `RTLD_GLOBAL` 加载，保证后续导入的扩展能解析 CPython 符号。

### 10.5 Windows 版本资源

打包时生成 `builder_resource.rc`（`VERSIONINFO`：FileDescription / FileVersion / ProductName / ProductVersion / OriginalFilename）并交给 CMake 编译，可执行文件属性里能看到产品名与版本。**当前不嵌入图标**：仓库里没有图标资源，`Info.plist` 也没有 `CFBundleIconFile`；需要时新建 `app/resources`（可选目录，存在就会被打进包）把 `.ico`/`.icns` 放进去，再扩展这条链路。

---

## 11. 验证与 CI

两道门：

1. **静态校验**（`--verify`）：文件存在、架构匹配、扩展 ABI 后缀、依赖清单、包布局。staging 和成品分别验签解密一次，各项归档检查复用这一份 ZIP；再次运行会重新读取并检查文件。
2. **真 import smoke**（`--run` 之前自动执行）：
   - 用 bundled Python 导入入口模块 + 所有直接声明的第三方依赖；
   - 用打包好的 launcher 再导入一次（`BUILDER_SMOKE=1`）；
   - 最后才真正运行应用。

launcher 相关步骤一律带 `BUILDER_NO_DIALOG=1`：CI 里一次失败必须是退出码，而不是一个没人能点的对话框。


### CI 验证与外部边界（第9轮）

每次 push、PR、手动与定时触发都执行完整验证，不设置分支、tag、路径过滤。`CI / required` 等待全部版本腿、八个原生腿与七目标汇总；没有允许失败的腿。nightly 仍由 GitHub 从默认分支加载，develop 上存在 cron 不代表 main 已部署。

版本矩阵由 `actions/python-versions` 的官方安装清单生成：对 Ubuntu 22.04 x64 可安装的每个 CPython 次版本选最新补丁，包含 alpha/beta/rc，不按 `stable` 字段截断。当前解析为 **3.7.17、3.8.18、3.9.25、3.10.22、3.11.18、3.12.16、3.13.18、3.14.10、3.15.2、3.16.0-alpha.2**。每腿从仓库根目录收集全部项目测试并运行独立应用副本并上传 JUnit/日志；解析成功不等于测试通过，[版本与原生完整验收](https://github.com/upper-endcomputer/py_upper/actions/runs/46235850427) 已全部成功；后续门禁调整以最新develop run及本轮报告为准。

原生构建宿主和汇总采用清单中最新可安装版本，当前 3.16.0-alpha.2。Windows 3.8.10 专项额外安装目标兼容的 Cython 翻译器：pip 按该解释器的 Requires-Python 解析，不设置 Cython 版本区间；主宿主仍为最新版本。默认 GUI runtime 按最新 PySide6 的 Requires-Python 解析，当前为 3.15.2。模板中的精确 runtime 是可编辑的构建输入，不是支持版本上限。

<a id="dependency-policy"></a>

依赖声明不固定 pip、pytest、Cython、setuptools、tomli、PySide6、pyserial、bleak、qasync 和 PySide2 的版本；pip 根据运行解释器、平台与上游元数据选可安装版本。PySide6 与 shiboken6 必须一致且等于安装元数据，GUI、qasync 事件循环、串口回环和 BLE API 冒烟不放行。应用模板不写 requires-python，不据此宣称任意 Python 可用。

当前外部事实：PySide6 6.12.0 要求 Python `>=3.10,<3.16`，macOS wheel 要求 ≥14，Linux x64/ARM64 的 glibc 基线分别为 2.34/2.39，且无 win32 wheel。Windows x86 保留真实32位工具链/launcher/runtime验证，Qt5/Python3.8专项也保留。3.7 SDK 缺 PEP587 隔离初始化 API，因此不把3.7宿主测试通过当成3.7打包目标已可用。macOS13托管runner退役，macOS14最低系统实机验证未做，不能用新系统CI替代。

工作流不再设置 concurrency group 或 max-parallel，旧run不被新push取消；并发受账户配额和runner容量约束。托管job上限360分钟、公开仓库artifact上限90天仍由平台限制，不等于无限。移除group后，其100个pending的组内队列规则不再适用。fail-fast=false保留，避免失败腿取消其余验证；fetch-depth=0下载完整历史。

HTTP超时/重试与缓存数量不再有项目默认上限；操作者可显式配置，磁盘和等待成本自行承担。安全输入验证、归档路径/摘要、ABI/架构、活跃缓存租约、依赖闭包、必须产出七目标的断言继续执行。它们保证正确性，不作为“外部配额”伪装，也不随解除调度/版本政策删除。

GitHub 的 schedule 只从默认分支加载；当前默认分支为 main。本次只部署 develop，因此 nightly **需维护者将该workflow正常合入main后才生效**，不能把develop上的cron当已运行。手动触发：`gh workflow run validate.yml --ref develop`。本仓库仅启用触发器，不自动创建tag或发布release。

原生集成 job 从模板生成 `app/pyproject.toml` 时会把仓库自身示例应用的依赖集合填进 `[project] dependencies`（模板里是空列表），否则集成运行没有 PySide6 可用；纯测试与聚合 job 只需要文件存在，直接复制模板。E2E 夹具同样自己重写这一段依赖。

本地 E2E 还会复制产物到含中文和空格的目录，改名后隐藏构建仓库，从无开发 PATH、
新用户缓存和无关工作目录分别运行真实入口与 launcher smoke，并比较包内文件摘要。
POSIX 测试把复制的安装目录设为只读；Windows 测试保留 `_pth` 并验证启动未改名或删除它。
迁移启动还设置 `LC_ALL=C`、`PYTHONUTF8=0`，确认隔离解释器不依赖宿主的 UTF-8 配置。
用 `BUILDER_E2E=1 python -m pytest tests/tools/test_e2e_local.py -q` 运行这组验证。

必需检查建议：develop 的 branch protection/ruleset 只要求 `CI / required`（GitHub Actions app）。该门禁必须等待兼容/单测成功；完整模式还必须等待八腿和汇总成功，任何失败/取消都不会通过。

必需检查名保持 `CI / required`；实际保护规则需管理员权限回读确认，不以工作流成功冒充远端设置已修改。

---

## 12. 发布

```bash
python tools/build.py --release --identity "Developer ID Application: ..." --notary-profile <profile>
```

- **macOS**：对嵌套 dylib/so 与应用本体签名，`--notary-profile` 时提交公证并 staple。
- **Windows**：需要 `signtool` 与 `BUILDER_SIGN_CERT`。
- **Linux**：CPack 生成 TGZ/DEB，可用 `--linux-format RPM` 选择 RPM；依赖、目标输出和验证边界见 [发布与异步说明](RELEASE_AND_ASYNC.md)。

macOS 正式发布会在入 egg 前签名应用扩展，散落的可加载 Mach-O 按路径深度签名，应用本体最后封签。公证先用 ditto 创建 ZIP，检查 Accepted 后再 staple；发布清单位于应用包外，避免修改签名后的 bundle。

---

## 13. 排错手册

| 症状 | 根因 | 处理 |
|---|---|---|
| `Could not find the Qt platform plugin "cocoa"` / 窗口打不开 | 平台插件被裁剪或缺失 | 升级到 ≥0.17.3；平台插件类别现在永不裁剪。临时可把 `qt` 设为 `"all"` |
| 打包后双击报 `AttributeError: 'PySide2.QtWidgets.QApplication' object has no attribute 'exec'`（窗口还没出现就弹对话框） | 应用把 Qt6 的 `exec()` 写死了，而 Qt5 binding 只发布 `exec_()` | ≥0.17.11 用 `utils.qt_compat.exec_loop(app)` 进事件循环；`app/src` 里再写 `.exec(`/`.exec_(` 会被 ast 不变式拦下 |
| `symbol not found: _PyArg_ValidateKeywordArguments` | launcher 用 `RTLD_LOCAL` 加载 libpython | ≥0.16.15 已改为 `RTLD_GLOBAL` |
| `No module named 'main'` | 扩展后缀不是 CPython 识别的形式 | 应为 `.cpython-310-darwin.so`（macOS）/`.cp310-win_amd64.pyd` |
| `import zlib` 失败 / Cython 字符串压缩报错 | 搜索路径缺 `lib-dynload`（Unix）或 `DLLs`（Windows） | ≥0.17.1 已加入 launcher 搜索路径 |
| `PermissionError: ... python3.10` | runtime 拷贝丢了可执行位 | ≥0.17.1 拷贝时保留执行位 |
| `PermissionError: [WinError 5] ... dist\Upper -> build\retired\...` | 上一轮打包出的程序、解析 `dist/**/python` 解释器的编辑器进程、或杀软扫描仍持有 `dist/<app>`；Windows 把“还被占用”和“没权限”都报成 WinError 5 | 构建会先等待这类短命占用再失败，并在失败信息里列出可能的占用者；按提示关掉该进程后重试 |
| `Errno 1: Operation not permitted` 打包时 | 回放源文件权限/元数据 | ≥0.16.10 只拷内容 + 执行位 |
| `Unresolved native dependencies` | 原生依赖闭包里有找不到的库 | 看清单；可选组件用 `[tool.builder.native].exclude`；自带库放 `app/src` 会被自动纳入 |
| Linux 上 `Unresolved native dependencies` 里全是 `libGL` / `libEGL` / `libxcb*` / `libxkbcommon` / `libwayland*` / `libwebp*` / `libtiff` | Qt 平台插件无条件链接宿主桌面栈，这些库属于目标机 | 已在 `deps.py` 的 `LINUX_HOST_LIBRARIES` 白名单，不再算未解析；目标机需装运行库（Debian/Ubuntu：`libgl1 libegl1 libxkbcommon0 libwayland-client0 libtiff6 libwebp7`） |
| `@rpath/xxx.dylib` 被当成依赖 | 把 `LC_ID_DYLIB` 当 `LC_LOAD_DYLIB` | ≥0.16.13 已区分 identity 与依赖 |
| `No PBS runtime metadata for exact Python X` | 元数据缓存被污染或版本不存在 | 删除 `.cache/pbs/uv-download-metadata.json` 重试；确认 PBS 有该精确版本 |
| 构建卡在 native dependency 很久 | 依赖闭包退化成全树扫描 | ≥0.17.1 已改为一次建索引 |
| `codesign` 报 `code object is not signed at all` | 嵌套 bundle 未按由内向外签名 | ≥0.17.2 按路径深度倒序签名 |
| 应用体积 1 GB+ | 完整 Qt 被打包 | 设 `qt = "imports"` |
| 构建日志出现 `app/src does not reference a Qt binding, keeping the full Qt payload` | 剪枝没在 `app/src` 找到任何 Qt import（binding 前缀或 `utils.qt_compat` 前缀），于是整块保留 | ≥0.17.9 用 `ast` 读 import 并认识 `utils.qt_compat`；仍有这行说明应用确实没 import Qt，或者 `qt` 设成了 `"all"` |
| pip 下载大 wheel 超时 | 默认 15s socket 超时 | 设 `timeout`/`retries` 或 `BUILDER_PIP_TIMEOUT` |
| VS Code 调试报 `No module named 'Cython'` | 探测 Cython 时抛预期异常 | ≥0.16.8 改用 `importlib.metadata`，不会停在异常上 |
| 双击打包好的应用"没反应" | 入口/runtime/初始化失败，而 GUI 子系统没有控制台 | ≥0.17.5 会弹原生错误对话框显示原因；自动化场景设 `BUILDER_NO_DIALOG=1` 只取退出码 |
| 应用启动即退出，看不到 traceback | 未捕获异常被解释器写到不存在的 stderr | ≥0.17.5 bootstrap 先落 `TMPDIR/builder-<pid>.log`，launcher 在 `Py_FinalizeEx` 后据此上报；双击时会弹对话框 |
| 把可执行文件改名后起不来 | 入口名跟随可执行文件名 | ≥0.17.11 入口编译在 launcher 里，改名无影响（≥0.17.5 靠 `_builder_static.int` 兜底） |
| Windows 上从 cmd 运行看不到输出 | GUI 子系统没有自己的控制台 | ≥0.17.5 自动 `AttachConsole` 到父控制台（已有重定向优先）；要无条件控制台用 `BUILDER_LAUNCHER_CONSOLE=1` 重新构建 |
| Windows 目标机报缺 `VCRUNTIME140.dll` | launcher 动态链接 CRT | ≥0.17.5 launcher 使用静态 CRT（`/MT`） |
| 非 ASCII 安装路径下应用起不来 | 窄字符路径按 ANSI 代码页解释 | ≥0.17.5 入口/路径全程 UTF-8，`std::filesystem` 走 `u8path` |
| 改了 `[tool.builder.app].name` 但产物还是旧名，或 `dist/` 里旧名 bundle 还在 | 名字是构建期编译进 launcher 的，且构建不会清理 `dist/` 里的旧产物 | ≥0.17.11 用 `python tools/build.py --clean`（仅清构建根，保留 `dist/`）重新构建，或手工删掉 `dist/` 下的旧 bundle；只改配置文件不重新构建不生效，见 README「App 名称」 |
| 改了代码但该模块没有重新编译 | 增量缓存命中（源码文本与上次一致） | 确认文件内容真的变了；强制全量用 `[tool.builder.build].incremental = false` 或 `--clean` |
| Windows 编译扩展报 `Import library of target Python ... not found under the SDK tree` | 导库是编译器输入，只从 SDK 取；发布 runtime 是嵌入形状，没有 `libs/` | ≥0.17.8 已从 SDK 取；SDK 缓存不完整时删 `.cache/pbs-sdk/<target>/<python>` 重新下载 |

调试技巧：`BUILDER_TRACEBACK=1 python tools/build.py`；`python tools/build.py --doctor` 看宿主/目标/工具链；`--verify` 可反复执行定位到具体失败项。

---

## 14. 版本与提交约定

- 每个版本一个提交 + 一个 tag（`v0.17.x`），提交信息包含 Problem / Root cause / Changes / Verification / Impact。
- `CHANGELOG.md` 记录面向使用者的变更与限制，`HISTORY.md` 记录简版演进。
- 版本号在 `app/pyproject.toml` 的 `[project].version`；测试从配置读取，不再硬编码。
- `runtimes/`、`build/`、`dist/`、`.cache/` 均不入库。

---

## 15. 模块职责

| 模块 | 职责 |
|---|---|
| `appdir.py` | 应用目录选择：`--app`（导入 config 前解析）、`BUILDER_APP_DIR`、根目录自动发现 |
| `config.py` | 目标契约、配置解析、平台标签、pip 传输参数 |
| `toolchain.py` | 宿主工具链解析（clang/gcc/MSVC，以及无 VS 宿主上的 Zig 交叉路径） |
| `pbs.py` | PBS 解析：release 元数据、资产匹配、runtime/SDK 获取与校验 |
| `runtime.py` | 目标 runtime：provider 分发（pbs/local）、获取、release 安全裁剪 |
| `wheels.py` | wheel 解析/安装、site 优化、依赖清单 |
| `qt_prune.py` | 按 import 裁剪 Qt 负载（用 `ast` 读语句，认识 binding 前缀与 `utils.qt_compat`） |
| `trim.py` | 声明式负载裁剪：相对 glob、keep 优先、site-packages / runtime 两棵树 |
| `application_build.py` | Cython 化、目标扩展编译（Unix/Windows）、增量产物缓存、并行调度、staging |
| `native/inspect.py` | 二进制格式与架构识别 |
| `native/deps.py` | 依赖解析（otool/readelf/dumpbin + 索引/缓存） |
| `native/bundle.py` | 依赖闭包、install name 重写、ad-hoc 签名 |
| `package.py` | launcher 构建（含内嵌入口源码与 Windows 版本资源）、产物组装、原生排除、发布清单 |
| `verify.py` | 静态校验 + 目标 runtime/launcher 真 import smoke |
| `launcher/` | C++ launcher 实现（CMake 由 `package.build_launcher` 驱动） |
| `input_lock.py` | 固定和校验 runtime、SDK、wheel 构建输入，区别于工作区互斥锁 |
| `manifest.py` | runtime 清单校验及 build-info 构建来源记录 |
| `release.py` | Linux 安装包生成、Windows/macOS 签名与 macOS 公证 |
| `fs.py` / `net.py` / `compat.py` | 文件拷贝、哈希与工作区锁、HTTP 重试下载、tomllib 兼容 |

## 接口变更与移植约定

本项目直接升级到当前接口，不为旧版本保留导入别名、配置回退或环境变量别名。应用配置只使用 `[tool.builder]`，构建及启动环境变量只使用 `BUILDER_*`；锁文件为 `builder.lock.json`。升级后按当前模板更新本机 `app/pyproject.toml` 并重新构建产物；不要混用不同版本的 launcher、egg 和 manifest。

移植到新项目时复制 `tools/`、`launcher/` 及所需 CI 配置；业务名由应用 TOML 定义，无需改构建包名。所有回归集中在 `tests/`，替换业务代码时保留构建器回归和 `conftest.py`。此约定不改变已经声明的 Python 版本、Qt binding 和目标平台支持。


### CI 验证与外部边界（第9轮）

每次 push、PR、手动与定时触发都执行完整验证，不设置分支、tag、路径过滤。`CI / required` 等待全部版本腿、八个原生腿与七目标汇总；没有允许失败的腿。nightly 仍由 GitHub 从默认分支加载，develop 上存在 cron 不代表 main 已部署。

版本矩阵由 `actions/python-versions` 的官方安装清单生成：对 Ubuntu 22.04 x64 可安装的每个 CPython 次版本选最新补丁，包含 alpha/beta/rc，不按 `stable` 字段截断。当前解析为 **3.7.17、3.8.18、3.9.25、3.10.22、3.11.18、3.12.16、3.13.18、3.14.10、3.15.2、3.16.0-alpha.2**。每腿从仓库根目录收集全部项目测试并运行独立应用副本并上传 JUnit/日志；解析成功不等于测试通过，[版本与原生完整验收](https://github.com/upper-endcomputer/py_upper/actions/runs/46235850427) 已全部成功；后续门禁调整以最新develop run及本轮报告为准。

原生构建宿主和汇总采用清单中最新可安装版本，当前 3.16.0-alpha.2。Windows 3.8.10 专项额外安装目标兼容的 Cython 翻译器：pip 按该解释器的 Requires-Python 解析，不设置 Cython 版本区间；主宿主仍为最新版本。默认 GUI runtime 按最新 PySide6 的 Requires-Python 解析，当前为 3.15.2。模板中的精确 runtime 是可编辑的构建输入，不是支持版本上限。

依赖解析策略见前文 [依赖策略](#dependency-policy)，此处不重复维护。

当前外部事实：PySide6 6.12.0 要求 Python `>=3.10,<3.16`，macOS wheel 要求 ≥14，Linux x64/ARM64 的 glibc 基线分别为 2.34/2.39，且无 win32 wheel。Windows x86 保留真实32位工具链/launcher/runtime验证，Qt5/Python3.8专项也保留。3.7 SDK 缺 PEP587 隔离初始化 API，因此不把3.7宿主测试通过当成3.7打包目标已可用。macOS13托管runner退役，macOS14最低系统实机验证未做，不能用新系统CI替代。

工作流不再设置 concurrency group 或 max-parallel，旧run不被新push取消；并发受账户配额和runner容量约束。托管job上限360分钟、公开仓库artifact上限90天仍由平台限制，不等于无限。移除group后，其100个pending的组内队列规则不再适用。fail-fast=false保留，避免失败腿取消其余验证；fetch-depth=0下载完整历史。

HTTP超时/重试与缓存数量不再有项目默认上限；操作者可显式配置，磁盘和等待成本自行承担。安全输入验证、归档路径/摘要、ABI/架构、活跃缓存租约、依赖闭包、必须产出七目标的断言继续执行。它们保证正确性，不作为“外部配额”伪装，也不随解除调度/版本政策删除。


## 本地质量与覆盖采集

在仓库根运行；临时环境均位于 `.tmp/`，不需要 root，不改变应用依赖：

```bash
python -m venv .tmp/quality-venv
.tmp/quality-venv/bin/python -m pip install pytest coverage ruff==0.17.6 Cython setuptools wheel PyYAML
.tmp/quality-venv/bin/python -m pytest -q
.tmp/quality-venv/bin/python tools/check_comments.py
.tmp/quality-venv/bin/ruff check --isolated --select E9,F app/src tools tests conftest.py
mkdir -p .tmp/optimization-audit/coverage-data
.tmp/quality-venv/bin/python -m coverage run -m pytest -q
.tmp/quality-venv/bin/python -m coverage combine
.tmp/quality-venv/bin/python -m coverage report
```

Windows 使用该虚拟环境的 `Scripts/python.exe` / `Scripts/ruff.exe`。
`.coveragerc` 启用 branch、parallel 与 subprocess patch，要求支持该 patch 的 coverage 7.x（本次验证 7.17.5）。
coverage 必须安装到运行测试的虚拟环境；仅 `--target` 后加 PYTHONPATH 不会执行其启动 .pth，不能据此声称采集到了子进程。
官方机制见 https://coverage.readthedocs.io/en/latest/subprocess.html 。
单独入口需实际运行才能有覆盖；`-I`、清空环境、另一解释器、C++/Cython 产物不保证自动采集。
分别报告 `covered_lines/num_statements` 和 `covered_branches/num_branches`，不能拿混合 percent_covered 当行覆盖。

CI 仅 scope job 执行固定 Ruff 0.17.6 的 E9,F 检查，阻断语法、未定义名称与无用绑定。
E402 不纳入，因为 build.py 必须先选择 app 再导入配置；E7xx 的格式和 lambda 偏好不是此次门禁目的。
Ruff 是开发期独立二进制，不进入目标 Python 3.8–3.13 的 runtime；既有版本矩阵和真实编译测试继续验证兼容。
未启用全仓 mypy/pyright strict。动态 Qt 代理、旧解释器和延迟导入需分模块试点，不通过升级最低版本或全仓 autofix 消除提示。

## Linux GUI 宿主依赖与失败定位

```bash
ldd dist/Upper/site-packages/PySide6/QtWidgets.abi3.so
ldd dist/Upper/site-packages/PySide6/Qt/lib/libQt6Gui.so.6
PYTHONDONTWRITEBYTECODE=1 dist/Upper/runtime/bin/python3.13 -I -c 'import sys; sys.path.insert(0,"dist/Upper/site-packages"); from PySide6 import QtWidgets'
```

解释器文件名按实际产物调整。若缺 libEGL.so.1、libGL、libxkbcommon 等，offscreen 也不能绕过动态链接。
无 root 时可在 `.tmp/` 下载目标系统/架构匹配的发行版 deb，`dpkg-deb -x package.deb .tmp/gui-libs`，
仅对探针设置 `LD_LIBRARY_PATH` 指向解包的 lib 目录；先用 ldd 查缺项。不要复制不匹配架构的库进 dist。
成功需同时满足退出码 0 和 `GUI OK offscreen`；失败退出耗时不是启动性能数据。
readiness 表示窗口创建并处理事件，不代表真实显示器首帧、交互或完整桌面验收。
