# 配置与构建参考

完整字段与默认示例见 [配置模板](../app/pyproject.toml.example)；安装、构建与产物位置见 [README](../README.md)。以下路径示例与 glob 是配置输入或生成布局，不表示仓库已含这些文件。

## 应用与编译

| 配置段 | 字段与约束 |
| --- | --- |
| project | name、version、dependencies；依赖只由应用声明 |
| tool.builder | 必填配置表；entry 相对 src，入口导出 main() |
| tool.builder.app | name 决定产物名和窗口名；identifier 为应用标识 |
| tool.builder.cython | include/exclude 控制源码选择；merge 为 none、directory 或 all |
| tool.builder.build | jobs=0 使用 CPU 数；incremental=true 复用内容未变化的编译产物 |
| tool.builder.runtime | provider=pbs 使用下载输入；provider=local 时必须指定 runtime 与 sdk 目录 |

all 合并所有选中叶模块，directory 按顶层包合并，none 每模块一个扩展；合并模式保留包标记，只接受这三个字符串；不接受布尔值或别名。第三方 wheel 不编译。改变应用名、目标或输入后重新构建，不能直接混用旧产物。
输入锁通过 `python tools/build.py --lock` 生成，再用 `python tools/build.py --locked` 构建；锁文件需要保留；缺失的下载缓存可按锁定版本、URL 和摘要恢复。

## Target Python / PBS

PBS 模式只需要配置一个精确的目标 Python 版本。Windows 目标的发布 runtime 用 python.org 官方 embeddable ZIP，PBS full SDK 只用于编译与依赖解析；其他平台继续用 PBS `install_only_stripped` runtime。精确版本必须同时有对应官方 ZIP 与 PBS SDK（具体版本以模板与下载清单为准）。

```toml
[tool.builder.runtime]
provider = "pbs"
python = "3.13.5"
```

`[tool.builder.pbs].release` 可选。省略时，builder 使用精确版本 metadata 获取对应 PBS build tag，再读取该 release 的公开 `SHA256SUMS` 清单选择 full SDK 并验证下载。指定 release 时，runtime 与 SDK 都从同一份清单选择。整个过程不调用 GitHub API，不需要登录 GitHub、安装 `gh` 或配置 token。

如需完全固定 release：

```toml
[tool.builder.pbs]
release = "<对应精确版本的 PBS release>"
```

实际解析的 Runtime/SDK、wheel 集合和校验值可写入应用根的 `builder.lock.json`。`--locked` 优先核验本地缓存，缺失时恢复锁定输入，不进行新的依赖解析。

PBS 对临时 HTTP 408/425/429/5xx 重试，默认不限制次数和超时；可设置 BUILDER_HTTP_RETRIES/BUILDER_HTTP_TIMEOUT。下载使用 .part 中间文件，完成后才发布缓存。

## 第三方依赖

标准 Python 依赖直接写在你自己的 `app/pyproject.toml`。入库模板 `app/pyproject.toml.example` 的 `dependencies` 是空列表——具体依赖跟着应用走，克隆仓库的人不该继承别人的 pin：

```toml
[project]
dependencies = [
    "PySide6",
]
```

builder 为目标 Python/平台下载兼容 wheel，并把完整 wheel 内容安装到最终 `site-packages`。第三方包不会进入 Cython 编译流程。

解析 wheel 时使用的是**目标解释器**（`runtimes/<target>/<python>` 里的那个），而不是构建机上的 Python。pip 的 `--platform`/`--python-version` 只影响 wheel 兼容标签，环境标记（`sys_platform`、`python_full_version` 等）永远按运行 pip 的解释器求值；用宿主 Python 解析会漏掉目标版本才需要的依赖（例如只在某些 Python 版本上声明的条件依赖）。交叉目标无法执行目标解释器，此时退回宿主解释器并显式传入标签参数。

下载使用 builder 自己的 pip 缓存（`.cache/pip`），重复构建和 CI 不会重新下载几百 MB 的 wheel。项目不再覆盖 pip 自身的 socket 超时与重试默认值；实际行为由安装的 pip 决定，不等于 pip 无限等待。操作者可显式配置：

```toml
[tool.builder.dependencies]
find_links = ["wheelhouse"]
no_index = true
# 按目标 wheel 的平台标签配置接受的基线；以下仅为模板示例。
manylinux = ["manylinux_2_39", "manylinux_2_34"]
timeout = 120
retries = 10
```

也可用 `BUILDER_PIP_TIMEOUT` / `BUILDER_PIP_RETRIES` 覆盖。国内网络建议给本地构建设置镜像（CI 不受影响）：

```bash
export PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple
```

PySide6 这类带大量 Qt native libraries/plugins 的包会继续参加 native dependency scan；builder 不会只复制 Python 文件而丢掉 Qt `.dylib/.so/.pyd`。

未裁剪的 wheel 安装树按 wheel 文件名、内容摘要和安装实现复用，位于构建根的
`cache/wheel-install/<target>/current`；每个目标只保留最近一组。缓存复制到本次 staging
后再执行 Qt 和其他裁剪，避免源码导入变化沿用旧裁剪结果。应用写入与签名不修改缓存。
这是可删除的本机构建缓存，`--clean` 会清除；不把缓存当成发布完整性证明。
普通构建在临时目录重新解析并检查 wheel 结构，锁定构建按输入锁校验文件集合与 SHA256。缺失的锁定下载也在临时目录恢复。候选目录验证后才替换缓存，下载、校验或替换失败保留旧目录。安装树在解包完成后单独替换。需要固定输入、跳过解析时先 `--lock` 再 `--locked`，
需要更新依赖时重新运行 `--lock`。不额外维护第二套依赖锁或刷新开关。
公共编译输入摘要仅在单次编译阶段共享，下次构建重新读取编译器、头文件和库。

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
应用复制阶段只清理 `app/src` 对应的生成 C/C++ 文件和字节码缓存；第三方包的同类文件可能是运行时资源，删除须通过显式 trim 规则指定。

## 应用自带 native 库

可以直接放在 `app/src`：

```text
app/src/
├── main.py
└── config/
    ├── libexample.dylib
    └── ...
```

它们会进入 staging，并参加架构检查、依赖闭包和 macOS `@rpath/@loader_path` 重定位。对于 dylib 自身的 `LC_ID_DYLIB`，scanner 不会错误地当成 `LC_LOAD_DYLIB` 依赖。

如果 Cython 扩展在链接阶段直接依赖自有 `.dylib`，仍需让 target compiler 在编译阶段找到该库；发布阶段负责的是复制、闭包和重定位。

## Qt 裁剪

PySide6 的完整依赖可能带入大量 Qt 负载。模板策略是按 **import 裁剪**：读取应用 `src` 里引用的 `PySide6.Qt*` 模块，用目标 runtime 解析出传递闭包，然后删掉没用到的 wrapper 模块、Qt 库、插件类别、QML 树、shiboken 的 QML 辅助库、Qt 工具二进制和工具翻译。

```toml
[tool.builder.optimize]
qt = "imports"          # 模板选择 imports；省略该字段时为 all（完整 Qt）
# qt = ["QtWidgets", "QtCore", "QtGui"]   # 也可以显式指定，会按同样规则展开闭包
```

可选的 Qt 负载开关（不设置时使用默认值；`qt = "all"` 时全部不生效）：

```toml
[tool.builder.optimize]
qt_software_opengl = false                  # 不打包 opengl32sw.dll
qt_locales = ["zh_CN"]                     # 只保留指定语言；"all" 保留整套
qt_image_formats = ["gif", "ico", "jpeg"]  # 不写 "svg" 会同时删除 SVG 图标引擎和 Qt5Svg/Qt6Svg
qt_platforms = ["windows", "cocoa", "xcb", "wayland", "offscreen"]  # 同一份配置覆盖三平台
```

Qt 裁剪还会删除 wheel 里的 `docs`、`scripts`、`support` 和 `*.lib`，以及
shiboken 中只被 C++ 工具链使用的 `vcamp140.dll` / `concrt140.dll` /
`vcomp140.dll`。平台插件按规范化后的名字匹配（`qwindows.dll`、
`libqcocoa.dylib`、`libqxcb.so`、`libqwayland-*.so` 都适用），所以 Windows /
Linux / macOS 不需要各写一套规则。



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
`opengl32sw.dll`、`qdirect2d` / `qminimal` 平台插件、Qt 的
`translations/*.qm`，以及 `qwebp` / `qtiff` 图片插件。规则不绑定宿主布局：
`PySide*/**/...` 与 `PyQt*/**/...` 同时命中 Windows 平铺的
`PySide2/plugins/...`、macOS/Linux 的 `PySide6/Qt/plugins/...`、PyQt5 的
`PyQt5/Qt5/...` 和 PyQt6 的 `PyQt6/Qt6/...`；`examples`、`include` 也按同一方式
覆盖四种 binding。minimal 要求目标机具备可用 OpenGL 驱动，且应用不依赖删去的插件、翻译和图片格式；确认目标环境后才启用。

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
backend = "extract"       # extract / memory
compression = "deflated"  # deflated / stored / lzma
```

`key_hex` 至少 16 字节，必须为偶数位十六进制。归档成员禁止 Windows 盘符与 ADS 冒号路径，所有平台使用同一限制。

只有应用自己的代码进 egg：应用 `src` 下的 Python 模块、本次构建编译出的
`.pyd`/`.so`，以及随应用分发的其它非原生文件。第三方 wheel、runtime 和
`[tool.builder.native]` 依赖闭包需要看到的原生输入仍留在 `site-packages`，
否则闭合检查看不见它们。

后端有三档：

- `memory`：仅 Windows。扩展模块通过 vendored `_memimporter` 直接从内存映射，
  需要 Zig 工具链；编译产物缓存在 `$BUILDER_BUILD_ROOT/apps/<应用路径摘要>/<Python版本>/cache/memimporter/<target>/`。
- `extract`：所有平台。启动时解密到按内容寻址的缓存目录（目录名由认证 TAG
  派生，缓存根下另按应用标识分区）并插入 `sys.path`；首次启动解压一次，之后直接复用，重新构建的 egg 会
  自然切换到新目录。缓存是明文，所以复用前会按归档清单逐个核对 SHA-256，被改
  过的目录会被删除重建（`BUILDER_EGG_CACHE_VERIFY=0` 可关闭这项检查；不建议为性能关闭）。缓存根默认是
  `~/Library/Caches/builder/eggs`（macOS）、
  `%LOCALAPPDATA%/builder/cache/eggs`（Windows）、
  `$XDG_CACHE_HOME/builder/eggs` 或 `~/.cache/builder/eggs`（Linux），可用
  `BUILDER_EGG_CACHE` 覆盖；目录不可写时回退到 `builder_egg_*` 临时目录。
  Linux 没有稳定的内存 dlopen 接口；macOS 开启 hardened runtime 时，缓存目录
  里未签名的 `.so` 可能被 dyld 拒绝，需要
  `com.apple.security.cs.disable-library-validation`，或改用签名后的独立原生库。
默认后端为 `extract`。`memory` 必须显式选择，构建和导入失败直接报错，不支持自动回退。

单次构建可以覆盖配置，不写回文件：

```bash
python tools/build.py --egg
python tools/build.py --no-egg
python tools/build.py --egg --egg-backend extract --egg-compression lzma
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

## 启动器与错误可见性

`launcher/` 是不链接 libpython 的 C++ 可执行文件：运行时从 bundled runtime 解析 CPython 符号，但切换目标 Python 仍应通过构建器重建和验证。**入口程序（以及 `BUILDER_SMOKE=1` 用的 smoke 程序）在打包时编译进 launcher**，所以产物里没有 `.int` 脚本，**把可执行文件改名后应用照样能起来**，也不会出现"sidecar 被删掉或被改坏"这种故障。手工构建、没有生成源可内嵌的 launcher 才回退到按 `<可执行名>.int` → `.py` → `.pyw` → `_builder_static.int` 找入口文件。

launcher 还向应用导出 `BUILDER_HOME`（入口目录）、`BUILDER_RUNTIME`、`BUILDER_SITE_PACKAGES`、`BUILDER_EXECUTABLE`，以及仅当入口真是文件时的 `BUILDER_SCRIPT`，应用不必靠数父目录猜自己在哪。

致命错误先写 stderr，再按需弹原生对话框（Windows `MessageBoxW`、macOS `CFUserNotification`、Linux `zenity`/`xmessage`）——双击启动没有终端时，这是唯一能看到失败原因的通道。应用抛未捕获异常时，bootstrap 先把 traceback 落到 `TMPDIR/builder-<pid>.log`，`Py_FinalizeEx` 之后由 launcher 上报。CI 与自动化设 `BUILDER_NO_DIALOG=1`，失败只体现为退出码，不会卡在没人能点的对话框上。

Windows 默认是 GUI 子系统（双击不弹控制台），从 cmd/CI 启动时自动 `AttachConsole` 到父控制台，并且链接静态 CRT（`/MT`），目标机不需要 VC++ 运行库。

## 验证

应用入口会打开 Qt 主窗口。CI 与 smoke 通过 `BUILDER_HEADLESS=1` 用 offscreen 平台构建同一个窗口后立即退出，因此既证明 Qt 可用，又不会卡住无显示环境。

`--verify` 是静态检查，`--run` 之前的最后一道门是**用目标 Python 真 import**：先由 bundled runtime 导入第三方依赖（合并模式下入口由 launcher 注册后导入），再由打包好的 launcher 验证入口与依赖。这一步能抓住静态检查看不到的问题（扩展链接方式、stdlib 扩展目录、第三方依赖缺失、Qt 裁剪过度）。

CI 配置为每个原生平台执行构建链路（不代表本轮已触发）：单元测试 → 本地端到端构建（第三方 wheel、应用自带 native 库、lock/`--locked` 往返）→ doctor → 完整目标构建 → 按矩阵选择 GUI 运行。Windows x86 不运行 GUI；Linux ARM64 在独立 release 检查中解包 TGZ/DEB 后运行 offscreen GUI。本地 E2E 默认跳过，设置 `BUILDER_E2E=1` 打开。push/PR 不设分支、路径或 tag 过滤，每次均运行完整矩阵；也可用 workflow_dispatch 手动运行。

构建配置在首次读取时统一验证表与字段类型，未知的 builder 字段、错误布尔值和非整数 jobs 均明确报错。配置中其他工具的表不受影响。
