# builder 命名迁移（未发布）

- `tools/appbuild` → `tools/builder`；`[tool.appbuild]` → `[tool.builder]`；`APPBUILD_*` → `BUILDER_*`。
- 旧配置表作为普通未知 TOML 段直接忽略，不读取、不迁移、不警告，旧变量不再生效，无兼容层；现有应用须手工迁移本地 TOML、CI、启动脚本、运行环境与自有导入。
- `tests/tools/launcher` → `tests/tools/builder`；公共命令仍为 `python tools/build.py`。
- 缓存、锁文件、生成模块及归档命名同步更新；旧缓存不自动迁移，新命名空间首次启动重新解包/编译缓存，需重新构建整套产物，不能混装旧 launcher 与新归档。

## 0.17.37

### Problem
- Linux 安装归档未接入正式 CLI；共享 ViewModel 清理、原生关闭 About、异步退出缺少一致的资源归属。
- Linux 启动重复编译标准库，构建缓存、发布回滚和 runtime 解包存在可靠性问题。

### Root cause
- 发布归档在工具外手工生成；View 与容器重复释放共享状态，交互与 headless 退出路径分离。
- 缺少受管异步任务与服务关闭协议；宿主 Cython 与缓存优先级、安全解包和发布顺序未统一。

### Changes
- CLI 增加 CPack TGZ/DEB/RPM 发布和独立目标清单，支持显式 Debian Depends；全部成功后替换发布目录。
- 统一视图订阅释放与 Qt 生命周期，修复 About 原生关闭重开；增加可选 qasync 入口、受管任务取消和服务逆序关闭。
- Linux 本机构建预编译 checked-hash 标准库字节码；修复 Cython 缓存优先级、重试等待、安全解包、发布失败恢复和 Linux E2E runtime 依赖。
- 增加框架说明、桌面验证探针和对应回归测试，E2E 排除项目内临时目录。

### Verification
- Linux ARM64 全量含 E2E：473 passed，2 Windows 专属 skipped；发布最终参数调整后相关回归 99 passed，2 skipped。
- 三格式正式 CLI 发布成功；DEB 解压后 4,780 项文件一致且 GUI offscreen 启动通过，RPM 元数据查询通过。
- Python 3.13.5 / Qt / qasync 真实事件循环验证任务取消、服务关闭与容器清理顺序。
- 当前记录为本地验证；本提交的远端 CI 结果以 GitHub Actions 对应 SHA 为准。

### Impact
- 默认同步示例不强制新增 qasync 依赖；异步应用需自行声明依赖并注册任务和服务关闭。
- DEB 自动扫描可能受 sysroot/PBS 引用影响，显式 Depends 必须针对目标负载核对；干净发行版安装升级卸载尚未实测。
- 桌面探针不代替真实显示延迟，Wayland、Windows/macOS 桌面实机验证仍待完成；临时文件和安装包不入库。

## 未发布

- 清理冗余 MVVM 工厂和旧依赖扫描入口；构建来源与工作区锁并入 manifest/fs，发布功能合入 release，模块改名为 application_build、wheels、input_lock，测试与文档同步迁移，不保留旧模块别名。
- CI 对同一 ref 取消过时运行，维护文档检查仅执行一次，合并 Linux apt 安装；保留全部 Python 与原生平台验证矩阵。


- 构建器统一为 `tools/appbuild`、`[tool.appbuild]` 和 `APPBUILD_*`，测试统一到 `app/tests`。旧包名、配置、环境变量与旧归档格式不提供兼容；迁移配置后重新构建，仓库及示例产品名称仍为 py_upper。
- 复用文件 SHA-256 和 Windows import library 查找逻辑，签名编排集中到 signing 模块，移除未使用的 keep 子树扫描；补充 Python 接口与原生函数中文说明。
- 修复 Python 3.8 wheel 标签、PBS SDK include 目录识别、Windows 内存模块卸载链表及导出序号边界；无名称导出表仍支持按序号解析。


- 修复声明依赖和 native 输入缓存失效、候选包验证后发布、macOS ZIP 公证与入 egg 前签名、发布清单范围和 plist 转义。
- 修复并发异步关闭及清理错误隔离；新增工作区写锁、运行缓存应用分区和存活 lease。
- 保留 launcher 增量构建树，优化 keep 子树遍历，增加构建 provenance 与阶段计时；工具测试迁到 app/tests。验证与平台限制见 docs/OPTIMIZATION_IMPLEMENTATION.md。

- 优化打包应用的正常启动：故障报告、脚本旁路启动和异步命令按需加载；egg 导入器不再加载未用到的抽象基类，示例的「关于」对话框在首次打开时创建。
- 静态校验对 staging 和成品的 egg 各读取并验签解密一次，复用同一份 ZIP 做成员、架构与依赖检查；GUI 集成 CI 不再重复完整打包。
- 新增 `[tool.appbuild.cython].merge = "all"`，将应用扩展合为一个原生 bundle，减少冷启动时的加载次数；示例配置启用此模式，已有 `directory` 和 `none` 配置行为不变。
- 打包应用启动时只读取并认证解密 egg 一次，launcher 与 Python loader 在进程内复用结果。不改变归档格式、现有缓存键或完整性检查。
- 修复 extract 缓存目录已存在但因权限或只读挂载无法创建 staging 时启动失败的问题；此时改用系统临时目录，其他写入和解压错误仍报错。

## 0.17.36

### Problem
- `strip_native = true` 对**应用自己的扩展完全无效**。`bundle_native_dependencies` 在 `[4/6]` 才运行，而应用扩展在 `[2/6]` 就被打进 `bundle/appbuild.dat` 了——已经封进归档的文件它永远看不到。开启后 `dist/Upper.app` 只从 75 MB 降到 68 MB，而 egg 里那 977 KB 的 bundle 一个字节都没变。
- egg 缓存的淘汰职责串了：`_prune_cache()` 把 `merged-*` 也纳入清理范围，但 `merged-*` 是 launcher 在 `Py_Initialize` 之前写入并正在使用的目录。多版本共存时会删掉活着的缓存，下次启动被迫重新解压。

### Root cause
- 打包顺序：`pack_egg()` → `remove_packed_files()` → 后续步骤做 strip/签名。strip 的实现（`_strip_native`）只遍历仍在 `site-packages` 的原生镜像。
- `_prune_cache()` 的前缀过滤写成了 `(CACHE_PREFIX, 'merged-')`，把 launcher 的命名空间也算进自己的淘汰范围。

### Changes
- `application_build.py`：新增 `strip_packed_extensions()`，在 `pack_egg()` 之前对即将入包的 `.so/.pyd/.dylib` 执行 strip；macOS 随即 `ad_hoc_sign()`（strip 会让 Cython 链接时的 ad-hoc 签名失效，dyld 会拒绝加载）。
- `egg_loader.py`：`_prune_cache()` 只清理 `egg-*`，`merged-*` 交给 launcher 自己的 `prune_bundle_cache()`。
- 文档补上 `strip_native` 的真实收益表与启动 A/B 结果。

### Verification
- `strip_native = true`：`dist/Upper.app` 75 MB → **68 MB（−9.3%）**；`bundle/appbuild.dat` 981 KB → **832 KB（−15.2%）**。
- 启动不受影响：交错 A/B 各 12 次，未 strip 301–326 ms，strip 300–314 ms。
- 签名：`codesign -v --deep --strict` 通过；`--verify` 169 项 PASS，含 3 个 bundle 的 arm64 架构校验。
- 缓存命名空间：新增回归测试确认 loader 不再删 `merged-*`。
- `python -m pytest app/tests -q`：393 passed, 6 skipped。

### Impact
- 想让产物更小，把 `strip_native` 打开即可（默认仍是 `false`，保持保守）。
- 已发布产物需要重新构建才能拿到这两项收益。
- 加密与防篡改行为不变；strip 在 tag 计算之前完成，归档仍然可认证。

## 0.17.35

### Problem
- egg 缓存按认证 TAG 命名，因此**每次发布都会留下一个新目录**，且从不清理。实测两次构建后 `~/Library/Caches/py_upper/eggs` 里已有两套 `egg-*` + `merged-*`（约 2 MB），随发布次数线性增长。`--verify` 还会为每个 merged bundle 重复解密整个归档（3 个 bundle = 3 次，每次约 3.6 ms）。

### Root cause
- 缓存目录名来自内容哈希/TAG，设计上就是"新版本 = 新目录"，但没有任何淘汰路径：loader 的 `_extract()` 与 launcher 的 `publish_bundle_cache()` 都只在缺失时创建，从不删除旧条目。`verify._egg_payload()` 每次调用都重新读文件并解密，而 `_verify_egg_bundle()` 按 bundle 逐个调用它。

### Changes
- `egg_loader.py`：新增 `_prune_cache()`，发布新条目后只保留当前与上一版（`CACHE_KEEP = 2`）。上一版留着，回滚到前一版本仍能热启动。删除尽力而为，失败不影响启动。
- `PyUpper.cpp`：新增 `prune_bundle_cache()`，`merged-<tag>` 缓存保留当前 + 最新一个旧条目，在三条发布成功路径上调用。
- `egg_bundles.h`：把"读取+解密"拆成 `read_egg()`，与 `read_bundles_from_payload()` 分开；`read_egg_bundles()` 保留为一次性包装。**没有**把明文交给 Python 侧复用——实测只省约 3 ms（~1%），却要在磁盘上留一份解密后的 zip，与加密的目的相悖。
- `verify.py`：`_egg_payload()` 增加进程内缓存，按（路径、mtime、size、key）判定；manifest 读取改走同一份已解密归档。
- `PyUpper.cpp`：新增 `cache_root_usable()` / `usable_cache_root()`。缓存目录**存在但不可写**时（只读 home、漫游配置、无写权限的容器）此前会直接报 `Could not create the bundle cache staging directory: Permission denied` 并在 `Py_Initialize` 前退出，现在改为回退到系统临时目录下的按进程目录。Python 侧 `_cache_root()` 本来就有这个回退，C++ 侧缺失。

### Verification
- 连续 4 次发布实测：缓存条目数 1 → 2 → 2 → 2，不再线性增长。
- `--verify`：169 项 PASS，无 FAIL。
- 启动（macOS arm64，cocoa，warm，8 次）：267–273 ms，此前 287–304 ms。
- `python -m pytest app/tests -q`：389 passed, 6 skipped。

### Impact
- 磁盘占用不再随发布次数增长；升级后旧缓存会在首次启动时被清到 2 个。
- 回滚到上一版本仍命中缓存，不会因清理而变慢。
- 启动耗时的小幅改善来自 verify 缓存与代码整理；**加密强度与防篡改行为不变**。
- 只读缓存环境从"无法启动"变为"可启动，缓存落在临时目录"；临时目录每次进程独立，因此这类环境没有热启动缓存复用。

## 0.17.35（应用目录解耦）

### Problem
- 构建工具把应用目录硬编码成仓库内的 `app/`。fork 后想换一个应用，必须改 `tools/appbuild/config.py` 里的路径，或者把应用塞进示例目录；应用放在仓库外、甚至和仓库不在同一个 Windows 盘符时无法使用。

### Changes
- 新增 `tools/appbuild/appdir.py`：应用目录统一由 `--app DIR` 或 `APPBUILD_APP_DIR` 选择，默认仍是 `<repo>/app`；`--app` 在导入 `appbuild.config` 之前解析。
- 没有 `app/` 子目录时，如果仓库根 `pyproject.toml` 带 `[tool.appbuild]`，自动把仓库根目录当作应用，便于把 `tools/` 直接放进自己的应用仓库。
- `--doctor` 输出实际选中的 app 路径；锁文件、原生依赖、Qt 剪枝和 Cython 的相对路径错误信息改为读取当前应用的配置路径。
- 修复应用与 `build/` 不在同一个 Windows 盘符时 Cython 生成 `.c` 的 `os.path.relpath` 抛 `ValueError`：跨盘时退回绝对输出路径。
- 新增外部应用、根目录自动发现、`--app` 帮助文本和跨盘路径的回归测试；README / DEVELOPMENT_GUIDE 增加自有 app 契约和 fork 用法。

### Verification
- `python -m pytest app/tests -q`：387 passed, 15 skipped（Python 3.11）。
- 在仓库外的临时应用上执行 `python tools/build.py --app <tmp> --target windows-x86_64 --no-egg`：6 个阶段全部通过，`PASS native binaries checked=29`，launcher smoke `READY`。应用位于 C:、仓库位于 D:，验证了跨盘路径；同一外部应用不传 `--no-egg` 的默认 encrypted egg 构建也通过。
- 默认 `app/` 配置的完整构建与 `--verify` 通过；外部应用构建不读取示例源码。

### Impact
- 默认行为不变：继续使用 `app/` 的现有命令和产物路径完全兼容。
- 自有应用只需提供 `pyproject.toml`、`src/`，可选 `resources/` 和开发 `.venv/`；构建产物、锁文件和缓存仍归属于构建工具仓库。
- `--app` 与 `APPBUILD_APP_DIR` 二选一即可；通过 `tools/build.py` 的 `main([...])` 传 `--app` 时会在子进程中按同一选择重新执行，避免与已导入的配置常量冲突。

## 0.17.34

### Problem
- `bundle/appbuild.dat` 只做了 XOR 混淆，没有任何完整性校验：用自己的 zip 顶替它、改一个字节、或换掉 extract 缓存里的明文文件，应用都会照常加载。密钥还以明文十六进制字符串编进 launcher，`strings` 一秒就能拿到。用户明确要求加固，但**不能降低打包后的启动速度**。

### Root cause
- v1 格式是 `MAGIC + XOR(zip, SHAKE-256(key))`，没有 MAC，也没有成员摘要；loader 甚至把不带 MAGIC 的普通 zip 当作合法归档接受。缓存目录名来自明文哈希，`.complete` 标记一旦存在就直接复用，从不核对内容。
- 密钥同时存在于 `egg_loader.py` 的 `DEFAULT_KEY_HEX` 与生成的翻译单元里，而 loader 源码会被整体嵌入 launcher，所以即使把生成端改成掩码也仍会泄漏。

### Changes
- egg 升级为 v2：`MAGIC2 + SALT + TAG + ciphertext`，`TAG = SHAKE-256(key + header + ciphertext)[:32]`，比较使用常数时间。salt 由 payload 派生，重建同样输入仍得到同样字节，release manifest 保持可复现。
- 归档内新增 `py_upper_manifest.json`（逐成员 SHA-256），打包时用刚读入的字节计算，不做第二遍 I/O。
- `egg_loader.py`：`open_egg()` 统一解密+验签；v1 与普通 zip 一律拒绝，认证没有关闭开关；extract 缓存复用前按清单校验成员摘要，不匹配则删除重建。`install()`/`EncryptedEggImporter` 只接受 MAGIC2。
- `egg_bundles.h`：launcher 在 `Py_Initialize` 之前验签，认证失败/未认证归档直接报错退出；TAG 直接作为 bundle 缓存键。
- `sha3.h`：absorb/squeeze 从逐字节改为按 64 位 lane 批量处理（memcpy 读入）。
- `DEFAULT_KEY_HEX` 移出 loader，只留在构建工具里；生成器写入 `key ^ mask` 与 `mask` 两个数组，launcher 运行时重组成十六进制字符串。
- `--verify` 新增：MAGIC2、认证 TAG、成员清单覆盖与摘要长度、`egg key not stored as plain hex`。
- launcher 把已验签解密的 egg 明文直接交给 Python loader，避免启动时第二次 SHAKE-256；Windows 1.4 MB 产物上 Python 侧 `install()` 从 20.4 ms 降到 2.9 ms。

### Verification
- 实测同一 1.4 MB 产物（macOS arm64，`APPBUILD_SMOKE=1`，各 5 次）：egg 读取 13.1 ms → 10.1 ms；启动总耗时 308–328 ms → 286–294 ms。认证没有带来净开销，因为 TAG 取代了原本“解密后再对明文做一遍哈希”的遍历。
- 缓存校验开销落在噪声内：开启 277–294 ms，`APPBUILD_EGG_CACHE_VERIFY=0` 时 280–306 ms。
- 端到端：改一个字节 → `egg authentication failed`；换成攻击者自己的 zip → `egg is not authenticated`；篡改 extract 缓存里的 `.py` → 目录被重建，注入内容消失。
- `strings` 检查编译后的 launcher：明文密钥命中数 0。
- `python -m pytest app/tests -q`：381 passed, 15 skipped（Python 3.8 与 3.11）。
- 启动（Windows x86_64，1.4 MB 产物）：Python 侧 `install()` 20.4 ms → 2.9 ms；完整 smoke 热启动约 150–190 ms，受磁盘/杀软影响会有波动。

### Impact
- 发布产物需要重新构建才会带认证（旧 v1 归档会被 launcher 与构建工具拒绝，报错信息指明要重新构建）。
- 构建期工具也只接受 MAGIC2；v1 与普通 zip 一律拒绝，没有 `require_auth=False` 之类的诊断入口。
- 启动性能不回退；`APPBUILD_EGG_CACHE_VERIFY=0` 是留给极端性能敏感场景的开关，默认关闭篡改检测不是默认行为。
- 边界不变：这是提高逆向成本，不是现代密码学。密钥必须在本地可解密，调试器仍可取回。

## 0.17.33

### Problem
- The 0.17.31 `metadata-full` fallback uses the same `.tar.zst` full build as both runtime and SDK. `ensure_pbs_runtime` still unpacked it with `tarfile.open(..., "r:gz")`, so pinning Python 3.8.10 on Linux/macOS failed at `[1/6] Runtime + SDK` with `ReadError: not a gzip file`. The Windows 3.8 compatibility job did not see this because its runtime comes from python.org's embeddable ZIP.

### Root cause
- `safe_extract` only reads gzip, while PBS full builds from releases before 20210724 are zstd-compressed. The 0.17.31 regression test built a `.tar.gz` fixture, so it never exercised the real archive format.

### Changes
- When the resolved source is `metadata-full`, `ensure_pbs_runtime` now reuses the `install/` tree of the SDK that `ensure_pbs_sdk` already unpacked through the zstd-capable tar path. This also avoids downloading and extracting the same archive twice.
- `app/tests/test_pbs.py` now uses a real `.tar.zst` metadata-full asset and asserts the runtime path never calls `download`.
- `app/tests/test_launcher_deployment.py` skips its compiler fixture when MSVC `cl.exe` is unavailable instead of producing three errors, matching the other native-compiler tests.
- Version moves to 0.17.33; README and the configuration template follow.

### Verification
- `python -m pytest app/tests -q`: 367 passed, 15 skipped, 0 errors; the former three errors are now skips.
- `python tools/build.py --target windows-x86_64 --egg`: `[1/6]`-`[6/6]` pass, 55 native binaries checked, `READY: dist/Upper`.
- Packaged headless launch exits 0 with `GUI OK offscreen`; interactive launch creates the `Upper` window.
- A real zstd `.tar.zst` fixture reproduces the former `ReadError`, while the new path copies the SDK `install/` tree.

### Impact
- Old PBS releases now work as both runtime and SDK on POSIX as well as Windows. Current releases keep the install-only runtime path unchanged.


## 0.17.32

### Problem
- With 0.17.31's PBS inventory fix in place, `py38-compat-windows-x86_64` advanced to `[3/6] Target launcher` and failed with `PyUpper.cpp(371): error C2039: '_snprintf': is not a member of 'std'`.

### Root cause
- CPython 3.8's `Include/pyerrors.h` runs `#if defined(MS_WIN32) && !defined(HAVE_SNPRINTF)`, then defines `snprintf` as `_snprintf` (and `vsnprintf` as `_vsnprintf`) for the pre-C99 MSVC CRT. The launcher's `std::snprintf` therefore expanded to `std::_snprintf`, which VS 18 / MSVC 14.51 no longer exposes from `<cstdio>` in namespace `std`. CPython 3.13's header dropped the alias, so only the 3.8 compatibility job reached this path. The Zig/MinGW frontend already passed `-DHAVE_SNPRINTF`; the native MSVC launcher build did not.

### Changes
- `launcher/CMakeLists.txt` defines `HAVE_SNPRINTF` for MSVC launcher builds so `pyerrors.h` leaves `snprintf` untouched.
- `app/tests/test_build_tool_compat.py` pins the definition next to the existing launcher contract checks.
- Version moves to 0.17.32; README and the configuration template follow.

### Verification
- `python -m pytest app/tests -q`: 376 passed, 6 skipped; `git diff --check` and `compileall` pass.
- The Windows 3.8.10 launcher compile is verified by the pushed CI run.

### Impact
- Native MSVC launchers compile against Python 3.8 headers again. Runtime behavior is unchanged, and the Zig/MinGW path keeps its existing define.

## 0.17.31

### Problem
- The 0.17.30 `py38-compat-windows-x86_64` job failed at `[1/6] Runtime + SDK` with `urllib.error.HTTPError: HTTP Error 404: Not Found`. CPython 3.8.10 only exists in python-build-standalone release 20210506, and releases before 20210724 publish no `SHA256SUMS` file.

### Root cause
- `resolve_pbs_inputs` unconditionally fetched `<release>/SHA256SUMS` to select an SDK matching the runtime. Old PBS releases carry no inventory, so that request 404'd before any asset was resolved. Those releases publish full builds only, and uv's `download-metadata.json` entry already points at the full build — an archive that contains both the runtime (`install/`) and the SDK (headers and import libraries).

### Changes
- When a release publishes no `SHA256SUMS` and the metadata asset is a full build (not `install_only`, `debug` or `freethreaded`), py_upper uses that one asset as both runtime and SDK with `source="metadata-full"`. The SHA256 from uv metadata is still verified after download.
- An install-only metadata asset in a checksum-less release now raises an actionable error instead of being mistaken for an SDK.
- An explicitly configured pre-20210724 release reports that it predates the inventory and instructs the user to leave `[tool.appbuild.pbs].release` empty so the metadata index can select the full build.
- `ensure_pbs_runtime` descends into the `python/install` tree of a full build; install-only archive handling is unchanged.
- `app/tests/test_pbs.py` adds four tests covering the metadata fallback, rejection of install-only assets, the explicit-release error and the full-build runtime layout.

### Verification
- Real network resolution for 3.8.10 selects tag 20210506 with `metadata-full` on windows-x86_64, macos-x86_64 and linux-x86_64; the Windows SDK downloads, matches the metadata SHA256 and yields `install/python.exe` and `install/include/Python.h`.
- `python -m pytest app/tests -q`: 375 passed, 6 skipped.

### Impact
- PBS releases before 20210724 can now supply both runtime and SDK. Current releases keep the existing checksum-verified inventory path, and Windows runtime selection is unchanged.

## 0.17.30

### Problem
- The Windows packaging matrix only built with Python 3.13.5. Python 3.8-3.12 embeddable runtimes carry `_msi.pyd` and therefore exercise a native-closure path that 3.13 never sees; the 0.17.29 `msi.dll`/`Cabinet.dll` regression escaped CI for exactly that reason.

### Changes
- `.github/workflows/validate.yml` adds a second `windows-x86_64` matrix entry pinned to runtime Python 3.8.10 and installs `PySide2==5.15.2.1` (PySide6 has no cp38 wheel) so the job builds and runs a real GUI package.
- The generated configuration now honours `APPBUILD_CI_RUNTIME_PYTHON`; matrix entries without an override keep the template's 3.13.5.
- The compatibility artifact is named `py38-compat-windows-x86_64` and stays out of the seven-target release manifest, so release aggregation is unchanged.
- `app/tests/test_build_tool_compat.py` pins the new matrix entry and configuration hook.
- `app/pyproject.toml.example` now also lists the PySide2/shiboken2 native payload exclusions (ARM32 `vccorlib140.dll`, 32-bit `ucrtbase.dll`, optional SQL/DesignHelpers plugins) so the 3.8 job can build a real PySide2 GUI package without tripping the payload architecture guard.

### Verification
- Workflow YAML parses; the matrix expands to eight native entries (seven release targets plus the 3.8 compatibility build); the generation script produces `python = "3.8.10"` and `dependencies = ["PySide2==5.15.2.1"]`.
- The same runtime/dependency combination completed `[1/6]` through `[6/6]` locally in 0.17.29 and passed the packaged headless launch. The new GitHub Actions job itself needs a push/PR run to confirm runner-level execution.

### Impact
- CI gains one Windows job and therefore takes longer, by design. A regression that only exists on Python 3.8-3.12 Windows packaging can no longer pass a 3.13-only matrix.

## 0.17.29

### Problem
- Windows builds using the Python 3.8-3.12 embeddable runtimes stopped at `[4/6] Package + native dependency closure` with `Unresolved native dependencies: runtime\_msi.pyd: Cabinet.dll, msi.dll`.

### Root cause
- CPython's `_msi` extension ships in those embeddable runtimes and imports the Windows Installer (`msi.dll`) and cabinet (`Cabinet.dll`) APIs from System32. `WINDOWS_HOST_LIBRARIES` listed neither DLL, so the closure counted OS-provided libraries as missing wheel payloads. Python 3.13's embeddable runtime no longer ships `_msi.pyd`, which is why the pinned 3.13.5 CI jobs never exercised the case.

### Changes
- `tools/appbuild/native/deps.py` marks `msi.dll` and `cabinet.dll` as Windows host libraries. Both continue to load from the operating system and are never copied into the bundle.
- `app/tests/test_native_deployment.py` adds a closure test with a runtime `_msi.pyd` importing both DLLs; it fails with the old list and passes with the new one.
- The version moves to 0.17.29; README and the configuration template are synchronized.

### Verification
- `python tools/build.py --target windows-x86_64 --egg`: `[1/6]` through `[6/6]` pass, 55 native binaries checked, `READY: dist/Upper`.
- Packaged headless launch prints `Hello from appbuild` and `GUI OK offscreen` and exits 0.
- Interactive launch creates a responsive top-level window titled `Upper`.
- `python -m pytest app/tests -q`: 361 passed, 12 skipped; 3 environment-only errors remain because this host has no MSVC `cl.exe` for the launcher-probe fixtures. `git diff --check` passes.

### Impact
- Windows packages built on Python 3.8-3.12 no longer fail the native closure over two System32 DLLs. The fix is metadata only: no DLL is bundled and runtime behavior is unchanged.

## 0.17.28

### Problem
- The macOS ARM64 job was cancelled before any step ran: `The configuration 'macos-14-arm64-us-default' is not supported`. This also prevented artifact aggregation.

### Root cause
- GitHub Actions retired its macOS 14 images on November 2, 2026 (`actions/runner-images#15226`); the workflow still selected `macos-14` for the ARM64 target.

### Changes
- `.github/workflows/validate.yml` selects the supported `macos-15` ARM64 runner. All seven targets, test stages and headless launch checks remain in the matrix.
- The build-tool syntax check uses `compileall` directly, removing unquoted shell expansion of the source-file list and its ShellCheck warning.
- The version moves to 0.17.28; README and the configuration template are synchronized.

### Verification
- The failure is recorded by CI run 42138274797, job 127631856573, with no executed steps and an unsupported-runner annotation.
- Local unit suite: 369 passed, 6 skipped, with a 60-second hard timeout. `actionlint`, build-tool compilation and `git diff --check` pass; the macOS bundle is built and launched with version 0.17.28. The replacement runner is verified by the new commit's native CI job.

### Impact
- The macOS ARM64 build host moves from macOS 14 to macOS 15. Application and build-tool source code are unchanged.

## 0.17.27

### Problem
- Full Linux Qt builds could not resolve GLib, zlib, zstd, D-Bus and Fontconfig even though local-runtime relocation tests passed.

### Root cause
- Closure discovery indexed only package files and explicit paths, omitting the host loader cache. Copied libraries and their callers also needed relative loader search paths.

### Changes
- Linux Qt closure follow-up: native builds collect missing non-system libraries from `ldconfig`, reject foreign architectures and CPU-specific hwcaps variants, and recursively bundle their dependencies. Only newly copied libraries and their callers receive required relative search paths; existing RPATH/RUNPATH entries and inheritance are preserved. Cross builds and package verification never resolve dependencies from the host cache.
- The version moves to 0.17.27; README and the configuration template are synchronized.

### Verification
- Linux library collection follow-up: 369 unit tests pass on macOS (6 skipped), 370 on Linux ARM64 (5 skipped), including a compiled transitive library chain that loads after its original directory is hidden. The same functional code passed all 14 jobs in CI run 42023763182 (commit b92368a), including all seven native build targets and artifact aggregation. The versioned commit is revalidated separately.

### Impact
- Native Linux collection requires ldconfig and patchelf. Build releases on the oldest supported distribution because copied host libraries also set the ABI requirement; cross builds and static verification never use the host cache.

## 0.17.26

### Problem
- Linux packages failed to import encodings after relocation to a Unicode directory under the C locale; Linux fixture assertions also failed on Windows path separators.

### Root cause
- Isolated PyConfig preinitialization retained ASCII filesystem encoding before paths were decoded. The Linux fixture used the host platform separator in RPATHs.

### Changes
- Relocation CI follow-up: isolated CPython is preinitialized in UTF-8 mode before setting paths, so Linux can import its stdlib from Unicode install directories under the C locale. Relocation tests explicitly set `LC_ALL=C` and `PYTHONUTF8=0`; the Linux fixture uses POSIX RPATH separators when its unit tests run on Windows.
- The version moves to 0.17.26; README and the configuration template are synchronized.

### Verification
- UTF-8 follow-up: macOS and Linux ARM64 each pass 361 unit tests (5 skipped) and both E2E tests, including relocation under the C locale with `PYTHONUTF8=0`.

### Impact
- Unicode installation paths no longer depend on the user locale. Isolation and read-only installation behavior remain unchanged.

## 0.17.25

### Problem
- Cold builds selected the public PBS SDK through `api.github.com`. Anonymous API rate limits could stop a Windows first build with HTTP 403 even while release downloads were reachable. CI's injected `GITHUB_TOKEN` masked that dependency.
- A packaged app launched by its bare PATH name searched for runtime relative to the caller's working directory and exited before startup.
- Default safe trimming deleted distribution metadata, breaking runtime version queries and entry-point discovery.
- Native closure missed versioned ELF libraries, runtime libraries and transitive dependencies already inside the package. Windows VC runtime DLLs were incorrectly treated as OS-provided.
- Native files moved into the encrypted egg could escape dependency validation, and the Windows launcher renamed installed `_pth` files at startup.

### Root cause
- Executable-path discovery, installed metadata and native closure assumed the build machine. Public SDK selection also depended on the GitHub API quota.
- Native-image discovery treated ELF/Mach-O object files as loadable images; the Linux local-runtime fixture omitted host Python dependencies.

### Changes
- `tools/appbuild/pbs.py` selects exact runtime/SDK assets from the release's public `SHA256SUMS`, with SDK hashes checked before extraction. Automatic release selection still uses uv's public exact-version index; no GitHub API or login is involved in either mode.
- `tools/appbuild/net.py` adds plain-text retrieval and removes implicit GitHub credential use. `runtime.py` reuses the common PBS resolver; CI removes the obsolete build token injection.
- Regression tests cover absent/stale credentials with the API unavailable, all seven targets, explicit releases, old Windows shared SDK pairing, malformed checksums, version mismatch and corrupt downloads. Download errors remain visible.
- README and development guide explain anonymous first builds and the old API 403 failure.
- `launcher/src/PyUpper.cpp` derives all paths from the OS-reported executable, reads Windows environment paths through Unicode APIs, and leaves installed runtime files untouched.
- `tools/appbuild/trim.py` preserves metadata under the default `safe` preset. Explicit `release`/`minimal` presets still remove it; keep rules remain authoritative.
- `tools/appbuild/native/{inspect,deps,bundle}.py` share format-based discovery, scan runtime libraries, follow bundled dependencies, preserve SONAME aliases and reuse byte-identical external libraries without masking real basename collisions. Missing VC runtime DLLs now fail packaging.
- `tools/appbuild/egg.py` keeps versioned and suffixless application native inputs visible to closure. `verify.py` inspects native entries inside the egg; unsupported custom links fail with a `--no-egg` remedy because cached extensions cannot rely on paths relative to site-packages.
- Native closure CI follow-up: loadable-image discovery excludes ELF/Mach-O relocatable objects and checks universal slices, including LLVM bitcode in Python's `config/python.o`. Alias lookup and package verification share that classification. The Linux local-runtime E2E fixture copies its host interpreter's non-system dependencies and relocates RPATHs with `patchelf`; production missing-library checks remain strict.
- `test_launcher_deployment.py`, `test_native_deployment.py`, `test_trim.py`, `test_verify.py` and `test_e2e_local.py` cover the failures and relocation with a new user cache, Unicode paths, an unrelated cwd, a hidden source checkout, a renamed executable and an unchanged installed bundle. POSIX also exercises read-only installation directories.
- Updated README, development guide and configuration-template comments. Version is 0.17.25; application name and machine-specific settings are unchanged.

### Verification
- Anonymous-download regression suite: 348 passed, 5 skipped with a 60-second hard timeout. Python compile checks and `git diff --check` pass.
- Fresh temporary cache, no GitHub credentials, and assertions rejecting any API request or Authorization header: all seven targets resolve; Windows x86, x64 and ARM64 Python 3.13.5 SDKs and python.org runtimes download and extract successfully, including SDK checksum verification.
- Public checksum manifests from 20230507, 20241016 and 20250723 parse successfully. Explicit releases also resolve Windows/macOS assets without the API.
- Windows x64 Zig cross build passes without GitHub tokens; native Windows execution remains unverified on this macOS host.
- Initial portability regression suite: 323 passed, 5 skipped, under a 60-second hard timeout; Python compile checks and `git diff --check` pass.
- macOS arm64 full build and static verification pass. The real Qt application also starts from a copied read-only Unicode path with a fresh cache and clean PATH (`GUI OK offscreen`); files remain unchanged.
- Local end-to-end build/lock/relocation and app-native closure tests: 2 passed (62.11 s). `codesign --verify --deep --strict dist/Upper.app` also passes.
- Windows x64 Zig cross build and static verification pass. Native execution on Windows/Linux is not verified in this local macOS run; their CI jobs run the added regression tests.
- CI follow-up: 361 unit tests pass (5 skipped); macOS full build, runtime/launcher smoke, strict code-signature verification and both relocation E2E tests pass. Full remote platform verification follows the pushed commit.

### Impact
- Public runtime/SDK downloads need no GitHub login. Default safe trimming preserves installed metadata, and missing native dependencies remain hard errors.
- Linux local-runtime E2E requires patchelf. This version precedes the UTF-8 and Linux Qt closure fixes recorded in their respective versions.

## 0.17.24

### Problem
- Every Windows CI job (`windows-2025` x86_64, `windows-2025` x86 and `windows-11-arm` arm64) failed in `Local end-to-end build with third-party wheel`. macOS, Linux and the Python-matrix build jobs passed.
- Linking the merged `_root` bundle failed with `LNK2001: unresolved external symbol PyInit_py_upper__root`, followed by `LNK1120: 1 unresolved externals`.

### Root cause
- `windows_merged_setup_script()` creates one setuptools `Extension` per top-level group. On Windows, `build_ext` derives the exported entry point from the extension name and appends `/EXPORT:PyInit_<name>` unless `get_export_symbols()` is overridden.
- Merged bundles intentionally have no `PyInit_<bundle>` symbol: `prepare_merged_group()` rewrites every Cython unit to `PyInit_py_upper_<sanitized>_<digest>`, and the generated `register.c` exports `py_upper_register_modules()`. MSVC treats `/EXPORT:...` as a required symbol, so the link failed before producing a `.pyd`.
- The Zig cross path does not use setuptools and never emitted that flag. Local macOS builds exercised Zig, while CI Windows hosts use native MSVC.

### Changes
- `tools/appbuild/application_build.py` overrides `TargetBuildExt.get_export_symbols()` in the generated merged `setup.py` to return `py_upper_register_modules` instead of the implicit `PyInit_<bundle>`.
- `app/tests/test_merged_build.py` pins the generated setup script: the override must exist and must not reference `PyInit_py_upper`.
- The version moves to 0.17.24.

### Verification
1. `python -m pytest app/tests -q`: 290 passed, 5 skipped.
2. `python -m pytest app/tests/test_merged_build.py -q`: 9 passed.
3. Windows MSVC link validation is delegated to the `native-integration` CI jobs, which previously failed at this exact step.

## 0.17.23

### Problem
- The 0.17.22 launcher smoke passed, but the real Windows application still exited immediately with code 1 before any window appeared. Both headless and interactive launches failed.
- The failure was in application code, not in the merged-bundle import path: `ModuleNotFoundError` was gone, but `utils.paths.app_name()` raised `IndexError: 2`.

### Root cause
- A merged Cython bundle is registered as a built-in module, so CPython reports its spec origin, `built-in`, as `__file__`. `utils/paths.py` counted `Path(__file__).resolve().parents[2]`, which is not a source path and has no third parent. macOS never reached it because the launcher export was visible and the early return won.
- On Windows the launcher exported `APPBUILD_HOME` and `APPBUILD_APP_NAME` with `SetEnvironmentVariableW`. That updates the process environment block but not the CRT environment snapshot Python copies into `os.environ`, so the application saw none of the exported values. POSIX `setenv` updates `environ` directly, which is why the same code worked on macOS and Linux.
- The crash report used the launcher executable as the embedded entry's `__file__`. `traceback.print_exc` tried to decode the PE image as Python source, raising `SyntaxError` while reporting the original exception, so the useful traceback was lost.

### Changes
- `launcher/src/PyUpper.cpp` collects every exported `APPBUILD_*` value while calling `set_env`, embeds a `LAUNCHER_ENV` dictionary in the bootstrap and runs `os.environ.update(LAUNCHER_ENV)` before installing the egg or the entry. The native `SetEnvironmentVariableW` call stays for child processes and native consumers.
- The bootstrap caches the embedded entry source in `linecache` under `ENTRY_FILE`, so a crash report can show the entry line without reading the executable.
- `app/src/utils/paths.py` adds `_module_file()` and `_project_root()`: parent directories are counted only when `__file__` names a real file. `app_name()` and `_declared_app_name()` fall back to the compiled default when there is no source tree, and `resource_root()` falls back to the executable directory.
- `app/tests/test_app.py` covers the built-in `__file__` case; `app/tests/test_build_tool_compat.py` asserts the bootstrap republishes the launcher environment and caches the entry source.
- The version moves to 0.17.23.

### Verification
1. `python -m pytest app/tests -q`: 287 passed, 7 skipped.
2. `python tools/build.py --target windows-x86_64 --egg`: all static checks PASS, `SMOKE PASS launcher`, `READY: dist/Upper`.
3. `APPBUILD_HEADLESS=1 dist/Upper/Upper.exe` exits 0 with `Hello from appbuild` and `GUI OK offscreen`, and an empty stderr.
4. Interactive launch stays alive with a real top-level window: `MainWindowHandle` is non-zero and the title is `Upper`.
## 0.17.22

### Problem
- The Windows x86_64 bundle built with CPython 3.8.10 started but could not import any merged application module, so the launcher exited with `ModuleNotFoundError: No module named 'mvvm.views.base_view'`. The same layout worked on macOS with CPython 3.13.
- A merged bundle registers leaf modules by dotted name through `PyImport_ExtendInittab`. Importing a child passes the parent package's `__path__` to every meta-path finder.

### Root cause
- `BuiltinImporter.find_spec()` on CPython 3.8-3.12 returns `None` whenever `path is not None`, even when `_imp.is_builtin(fullname)` is true. Package markers stay as `.py` files, so a bundled leaf is always imported through its parent package and always receives a non-`None` path. CPython 3.13 removed the check, which is why the macOS build hid the defect.

### Changes
- `tools/appbuild/egg_loader.py` adds `BuiltinSubmoduleFinder`, which resolves only dotted built-in names and only when a parent path is present, delegating to `BuiltinImporter.find_spec(name)` with no path. `install()` inserts one instance immediately before `BuiltinImporter` for both the memory and extract backends and after the egg importer, so loose modules shipped in the egg still take precedence.
- `app/tests/test_egg.py` covers finder ordering and idempotence, dotted-only resolution, and removes the finder between tests.

### Verification
1. `python -m pytest app/tests -q`: 286 passed, 7 skipped.
2. `python tools/build.py --target windows-x86_64 --egg`: all static checks PASS, `SMOKE PASS launcher`, `READY: dist/Upper`.
3. `appbuild.dat` contains the `_root`, `mvvm` and `utils` merged bundles; `dist/Upper/site-packages/appbuild_bundles` does not exist.
## 0.17.21

### Problem
- macOS validates every Mach-O image it maps into a process. The application was compiled one extension per source file, so cold-start cost grew with the module count: 24 independent `.so` files took 8.76-8.90 s, and a pure `dlopen` loop over 1001 extensions took 305.6 s. The 0.17.20 content-addressed egg cache removed repeated extraction, but it could not remove the per-image dyld and code-signing checks.
- The cache only helped after the archive had been unpacked, and the archive still carried one Mach-O per module. A project with a thousand modules therefore paid a thousand first-seen validations on every fresh cache.
- Putting merged bundles directly under `site-packages` would have fixed the image count but broken the packaging contract: the release would grow a loose `appbuild_bundles/` directory, and the application's native code would exist both inside and outside `bundle/appbuild.dat`.

### Root cause
- CPython's extension importer maps a module name to an extension file, so the historical layout had to emit one `PyInit_<module>` image per file. Multiple modules cannot share an image unless their entry points are renamed and registered through another mechanism.
- `PyImport_ExtendInittab` only accepts built-in modules before the interpreter is initialized. The launcher therefore has to read, decrypt and load the bundles before `Py_InitializeFromConfig`, which rules out reusing the Python-level egg loader (by then the inittab is frozen).
- A bundle stored with deflate or LZMA would require zlib/lzma in the launcher before CPython exists. The launcher deliberately links only the platform loader, so compressed bundle entries are not readable at that point.

### Changes
- `[tool.appbuild.cython]` gains `merge = "none" | "directory"`. `none` keeps the historical one-extension-per-module layout; `directory` links every leaf module of a top-level package into one bundle. Root modules (`main.py`, `application.py`) share the `_root` group; `__init__.py` files never merge and stay as `.py` package markers. `tools/appbuild/config.py` exposes `MERGE_MODES`, `BUNDLE_DIR = "appbuild_bundles"` and `cython_merge_mode()`.
- `tools/appbuild/application_build.py` renames each generated `PyInit_*` to a unique `PyInit_py_upper_<sanitized>_<sha256[:12]>` before compilation and rejects translation units with zero or more than one entry point. Each group gets a generated `register.c` with a static `_inittab` and an exported `py_upper_register_modules()` that calls `PyImport_ExtendInittab`. Translation units are materialized under `build/merged/<target>/<group>/`, so the shared Cython cache is never edited in place and stale units from deleted modules are removed.
- Merged linking has its own content-addressed cache (`py_upper-merged-native-1`) keyed by every translation unit, `register.c`, the full link command and the MSVC environment. A module edit invalidates its bundle even when the module name is unchanged.
- `tools/appbuild/egg.py` forces every `appbuild_bundles/` entry to `ZIP_STORED`; all other entries keep the configured compression. The launcher can then read bundles from the decrypted archive without linking zlib or lzma.
- `launcher/src/sha3.h` implements Keccak/SHAKE-256 in-tree, so the launcher derives the same cache key as the Python loader without depending on OpenSSL or libcrypto.
- `launcher/src/egg_bundles.h` reads `bundle/appbuild.dat`, verifies the MAGIC prefix, decrypts with the embedded key, parses the ZIP central directory and returns only stored `appbuild_bundles/` members. The cache key is `shake256(payload)[:16]`.
- `launcher/src/PyUpper.cpp` publishes the extracted bundles into a content-addressed cache (`~/Library/Caches/py_upper/eggs/merged-<32hex>/` on macOS, `%LOCALAPPDATA%/py_upper/cache/eggs/` on Windows, `$XDG_CACHE_HOME/py_upper/eggs/` or `~/.cache/py_upper/eggs/` elsewhere), using a staging directory, a `.complete` marker and an atomic rename. `load_module_bundles()` runs before `Py_InitializeFromConfig`, `dlopen`s each bundle and calls `py_upper_register_modules()`; `RuntimeGuard` unloads the bundles in reverse order before libpython.
- `tools/appbuild/egg_loader.py` skips the `appbuild_bundles/` prefix when it extracts the egg, so the Python loader does not duplicate what the launcher already published.
- `tools/appbuild/verify.py` understands both layouts. In merged mode it checks that each bundle is present in the egg, that `site-packages` has no loose copy, that the entry is `ZIP_STORED`, that the architecture matches the target, that package markers remain `.py`, and that no per-module extension is produced. The plain-interpreter smoke test drops the application entry point in merged mode (a normal interpreter cannot extend the inittab); the launcher smoke test covers it.
- `app/tests/test_merged_build.py` covers grouping, root modules, package markers, entry-point renaming, rejection of ambiguous units, bundle storage, loader skipping, architecture checks and a C++/Python cross-check of the egg bundle reader.
- `app/pyproject.toml.example`, `README.md`, `docs/DEVELOPMENT_GUIDE.md` and the working copy document the new mode; the version moves to 0.17.21.

### Verification
1. `python -m pytest app/tests -q`: 286 passed, 5 skipped.
2. macOS arm64 rebuild with `APPBUILD_HEADLESS=1 python3 tools/build.py --target macos-arm64`: `READY: dist/Upper.app`. The current application has 17 leaf modules, grouped into `_root` (2), `mvvm` (13) and `utils` (2).
3. `--verify` reports `PASS packaged egg merged bundle _root/mvvm/utils`, `PASS packaged merged bundle not loose ...`, `PASS merged bundle stored ...` and `PASS arch bundle ...=arm64`; `appbuild.dat` is 941 KB with 10 entries (3 bundles plus package markers), and `dist/Upper.app` contains no `appbuild_bundles` directory.
4. Headless cold start is 1.22 s and a warm start is 0.55 s, down from minutes with a thousand independent extensions and from about 6.6 s for the 24-extension 0.17.20 layout.
5. `codesign --verify --deep --strict` passes and `git diff --check` is clean.

## 0.17.20

### Problem
- Package markers were the only application Python left readable in the egg. `selected_sources()` skipped every `__init__.py`, so `mvvm/__init__.py` and the other package files shipped as source while their siblings were compiled.
- Every launch on macOS/Linux extracted the egg into a brand-new `py_upper_egg_*` temporary directory. dyld then treated all 17 `.so` files as first-seen objects and revalidated them, so a warm launch still took about 6.6 seconds.
- CPython 3.13 removed `_Py_PackageContext` and `_PyImport_FixupExtensionObject`. The vendored `_memimporter` failed to compile on the Windows build and the `auto` backend silently fell back to `extract`.
- On macOS the newly created window could stay behind the previously active app. A slow cold start outlasts the activation LaunchServices requested, so Finder looked like it did nothing until the window was raised manually.

### Root cause
- Source selection and setuptools naming shared one helper. `module_name()` has to return `mvvm` for a package marker, but the extension file still has to be named `mvvm.__init__` with a `PyInit___init__` entry point; the old code avoided the conflict by dropping the file entirely.
- The extract backend used `tempfile.mkdtemp()` per process, so neither the extracted bytes nor their filesystem metadata could be reused across launches.
- `_memimporter` used the pre-3.13 package-context API unconditionally.
- `MainWindow.show()` only called `QMainWindow.show()`. Qt creates and orders the window but does not force the application to become active, and macOS will not hand focus to a process that no longer holds a fresh launch activation.

### Changes
- `tools/appbuild/application_build.py` now compiles `__init__.py` files. `module_name()` strips the marker for include/exclude matching, `extension_name()` keeps `pkg.__init__` for setuptools, and `windows_setup_script()` uses the latter. `app/tests/test_build_tool_compat.py` asserts both names and the presence of the marker.
- `tools/appbuild/egg_loader.py` extracts into a content-addressed cache: `egg-<sha256 of the decrypted zip>`. A staging directory under the cache root is populated, marked with `.complete`, and published with `os.replace`; a marker hit reuses the directory without reading the zip. The cache root is `~/Library/Caches/py_upper/eggs` on macOS, `%LOCALAPPDATA%/py_upper/cache/eggs` on Windows, `$XDG_CACHE_HOME/py_upper/eggs` or `~/.cache/py_upper/eggs` elsewhere, and `APPBUILD_EGG_CACHE` overrides it. An unwritable cache falls back to the old `py_upper_egg_*` temporary directory and `atexit` cleanup.
- `app/tests/test_egg.py` covers same-content reuse, different-content separation, marker hits without extraction, recovery from a partial cache, and rejection of `../escape.py` without leaving staging directories.
- `tools/appbuild/vendor/memimporter/_memimporter.c` keeps the package context on Python < 3.13 and registers single-phase modules directly in `sys.modules` on 3.13+. `do_import()` returns the module object instead of re-importing it by name, and multi-phase initialization always checks `PyModule_ExecDef`.
- `app/src/mvvm/views/main_window.py` raises and activates the main window after showing it (`raise_()`, `activateWindow()`). The fake window in `app/tests/test_mvvm_example.py` records both calls, and the composition-root test asserts they happen.
- `README.md` and `docs/DEVELOPMENT_GUIDE.md` document the cache layout and `APPBUILD_EGG_CACHE`; the version moves to 0.17.20.

### Verification
1. `python -m pytest app/tests -q`: 276 passed, 5 skipped. The new cases include the egg cache behavior and the package-marker assertions.
2. macOS arm64 rebuild: `python3 tools/build.py --target macos-arm64` reports `READY: dist/Upper.app`, `native binaries checked=21`. Headless startup with `APPBUILD_HEADLESS=1` takes 6.6-10.0 s with an empty cache and 0.58-0.64 s on cache hits (10-17x; the cold number varies with disk state and first-time dyld validation).
3. Windows x86_64 Zig cross-build: `READY: dist/Upper`, `native binaries checked=420`, no `_memimporter unavailable` warning. `dist/Upper/site-packages/_memimporter.pyd` exists and contains `PyInit__memimporter`.
4. Real Finder launch of `dist/Upper.app`: the window reaches the front and the menu bar switches to Upper. Cold check-in was 1.13 s (1.70 s until observed from the polling loop); a warm launch checked in in 0.47 s and was frontmost in 0.69 s. The `关于 MVVM 架构` button opens the second window correctly.
5. Limit: the Windows artifact was cross-compiled on macOS; compilation and layout are verified, but it was not executed on a Windows host.

## 0.17.19

### Problem
- Both shipped bundles still carried readable Python source for third-party packages. On Windows, `PySide6` kept `scripts/`, `support/`, `doc/`, `docs/` and `lib/`; `shiboken6` kept the same trees plus `include/`. These are deployment tooling shipped inside the importable package, not runtime code.
- The global trim rules only named Qt `examples/` and `include/`, so every preset kept the tooling directories.

### Root cause
- `tools/appbuild/trim.py` matched whole Qt payload families but never named the binding tooling trees. A recursive `**/lib` rule would also delete `PySide6/Qt/lib`, which holds the runtime libraries, so the rule has to be anchored at the binding root.

### Changes
- Global rules now remove `PySide*/scripts|support|doc|docs|lib` and `shiboken*/scripts|support|doc|docs|lib|include`. `PySide6/Qt/lib` is deliberately not matched.
- `app/tests/test_trim.py` covers the new rules and asserts `PySide6/Qt/lib` and `shiboken6/libshiboken6.abi3.so` survive.
- `app/pyproject.toml.example` documents the additional global rules; the version moves to 0.17.19.

### Verification
1. `python -m pytest app/tests -q`: 272 passed, 5 skipped (same count as 0.17.18; the new assertions extend existing cases).
2. macOS arm64 rebuild with the current defaults: `[1/6]`...`[6/6]` PASS, `codesign --verify --deep --strict` and the launcher smoke test pass. `dist/Upper.app` is 74 MB; `PySide6` keeps 7 runtime `.py` files and 59 `.pyd`, `shiboken6` 3 `.py` and 1 `.pyd`, `dist-info` is 0.
3. Windows x86_64 Zig cross-build: `[1/6]`...`[6/6]` PASS; `dist/Upper` reports the same package counts and 0 `dist-info` directories.

### Not included: in-place Cython compilation of third-party packages
- A `packages`/`package_exclude` implementation was built and measured, then removed before release. pyserial grew from about 300 KB of source to 7.9 MB of extensions (28 `.pyd` files); PySide6/shiboken6 gained no speed because their Qt modules are already native and the remaining `.py` files are runtime shims. Cython also breaks `inspect.getsource`, `importlib.resources`, `pkgutil.get_data`, `python -m package`, monkeypatching and traceback source lines. The tool does not expose this switch; the trim rules remove what can be removed safely.

## 0.17.18

### Problem
- 0.17.17 still produced a ~90 MB `dist/Upper`: 71.9 MB of it was `site-packages` and 67.5 MB of that was PySide2. The Qt payload carried files a desktop build can never use -- `opengl32sw.dll` (~20 MB), every Qt translation, platform plugins for the other two operating systems, unused image formats, `docs`/`scripts`/`support`, import `.lib` files and the extra MSVC runtimes shiboken2 needs only for its tooling.
- `[tool.appbuild.optimize]` exposed only `qt = "imports"`. There was no way to say which locales, image formats or platform plugins the application needs, and the translation filter matched a single coarse prefix.

### Root cause
- The Qt prune pass had no per-payload switches. It removed whole modules, libraries and plugins that the import closure proved unused, but kept everything inside a retained plugin directory or translation family, because wheel layout differs per platform and a wrong guess would break startup.
- Static artifacts (`docs`, `scripts`, `support`, `*.lib`) and the MSVC runtimes that only shiboken2's build tooling loads are never imported at runtime, yet no rule named them.

### Changes
- `tools/appbuild/qt_prune.py` gains four optional `[tool.appbuild.optimize]` keys:
  - `qt_software_opengl` (bool, default `true`): `false` deletes `opengl32sw.dll`.
  - `qt_locales` (`"all"` or a list, default all): keeps translation families by locale. An exact locale keeps only that variant; a bare language also matches its regional variants; glob patterns are accepted.
  - `qt_image_formats` (`"all"` or a list, default all): keeps only the listed `imageformats` plugins. PNG is built into QtGui, and a list without `svg` also drops `qsvgicon`/`qsvg` plus `Qt5Svg`/`Qt6Svg` when nothing else references them.
  - `qt_platforms` (`"all"` or a list, default `windows`, `cocoa`, `xcb`, `wayland`, `offscreen`): matches platform plugin names after stripping the `q`/`lib` prefix and the extension, so one list covers Windows, Linux and macOS wheels. `qwebgl` is always dropped.
- When Qt pruning is enabled, binding packages now always lose `docs`, `scripts`, `support` and `*.lib`; shiboken packages also lose those directories/`.lib` files and `vcamp140.dll`, `concrt140.dll`, `vcomp140.dll`. Invalid values (wrong type, empty list, unsafe path segments) fail before anything is deleted.
- The working `app/pyproject.toml` selects `qt_software_opengl = false`, `qt_locales = ["zh_CN"]` and `qt_image_formats = ["gif", "ico", "jpeg"]`; the tracked template keeps every payload and documents all four switches. `README.md` and `docs/DEVELOPMENT_GUIDE.md` describe the switches, the multi-platform name matching and the unconditional cuts. Version moves to 0.17.18.

- `tools/appbuild/trim.py` now applies global rules before presets and project configuration: `**/*.dist-info`, `**/*.egg-info`, `**/*.pyi`, Qt `examples`/`include`, and runtime `idlelib`/`test`/`tests`/`include`/`pkgconfig`. The tracked template only lists project-specific cuts; Tk/Tcl stays opt-in because an application may use it. `release` is kept as a compatibility alias, and `site_packages_keep` / `runtime_keep` still win over every global rule.

- `[tool.appbuild.egg]` now defaults to enabled: a project without the section still packs `bundle/appbuild.dat`, and the tracked template sets `enabled = true`. `--no-egg` remains the per-build escape hatch; `enabled = false` turns encryption off persistently. `README.md` and `docs/DEVELOPMENT_GUIDE.md` now describe encryption as the default instead of an opt-in.

### Verification
1. `python -m pytest app/tests -q`: 272 passed, 5 skipped (0.17.17: 256 passed, 7 skipped). New cases cover docs/`.lib`/MSVC removal, platform allowlists, image-format allowlists together with the SVG engine, locale matching (`zh_CN`, `zh`, `de`), disabling software OpenGL, rejected values, the global trim rules (metadata/stubs/examples/include, keep override, release alias), and the egg default/`--no-egg` override.
2. Full Windows x86_64 build (`python tools/build.py --target windows-x86_64 --egg`, PySide2 5.15.2.1, CPython 3.8.10) completes `[1/6]`...`[6/6]`; launcher and target-runtime smoke both pass. The log reports `Qt pruning: removed 432 file(s) and 32 director(ies), freed 299 MB`, then the trim pass removes another 66 files / 2 directories (4.9 MB).
3. `dist/Upper` drops from 90.0 MB to 58.85 MB (-34.6%). `site-packages` 71.91 -> 40.73 MB, PySide2 67.5 -> 39.21 MB, shiboken2 4.22 -> 1.34 MB; `runtime` (15.3 MB) is unchanged. The bundle keeps only `Qt5Core/Gui/Widgets/Network/Qml`, `qwindows`/`qoffscreen`, `qico`/`qgif`/`qjpeg`, `qwindowsvistastyle`, `qtuiotouchplugin` and `qt_zh_CN.qm`.
4. Manual launch with `APPBUILD_HEADLESS=1` and `QT_QPA_PLATFORM=offscreen` exits 0.
5. macOS arm64 rebuild with the current defaults: `codesign --verify --deep --strict dist/Upper.app` exits 0; the headless launcher prints `GUI OK offscreen` and exits 0. `dist/Upper.app` is 74 MB (`site-packages` 44 MB, `runtime` 29 MB); `dist-info`/`egg-info`/`.pyi`/Qt `examples`/`include` counts are all 0.
6. Windows x86_64 cross-build with the current defaults (PySide6 6.11.0, CPython 3.13.5, Zig): `[1/6]`...`[6/6]` PASS, 24 application files packed into `bundle/appbuild.dat`, and `dist/Upper` has 0 application `.py`, 0 `*.dist-info`, 0 `*.egg-info`, 0 `*.pyi`. Qt pruning is skipped on a macOS host because it cannot run the Windows Qt tooling, so the cross-build keeps the full Qt payload (656 MB); build on Windows to apply import-based Qt pruning. `_memimporter` cannot compile against CPython 3.13 (removed private C-API symbols), so the default `auto` backend falls back to `extract`; the egg is still encrypted at rest.
7. Limits: `qt_software_opengl = false` removes the software OpenGL fallback, so a machine without a usable GL driver may fail to start; the locale and image-format allowlists drop every translation/format not listed. `runtime` is still 15.3 MB and is not trimmed here.

## 0.17.17

### Problem
- 0.17.16 put the encrypted archive next to the executable as `app.egg`. The name advertises both the format and the fact that the payload is an archive, and a loose file in the bundle root is easy to confuse with the runtime/site-packages trees.
- `site-packages` still carried every wheel's `*.dist-info` / `*.egg-info`, which no frozen application imports but which pip and `importlib.metadata` read.

### Root cause
- The archive location and name were a single constant shared by the build and the launcher; 0.17.16 did not separate the directory from the file name.
- The trim presets covered optional Qt payload but had no rule for distribution metadata, so the only way to remove it was a hand-written `--trim-site` pattern.

### Changes
- New `EGG_DIR = "bundle"`; the archive is now `bundle/appbuild.dat` in the output. Windows/Linux place it beside the executable, macOS under `Contents/Resources/bundle/`. The stage mirrors the same layout, and `kEggDir` / `kEggFile` in the launcher resolve it.
- New `release` trim preset: safe plus `**/*.dist-info` and `**/*.egg-info`. `minimal` now also includes those two patterns. `safe` is unchanged, so nothing is stripped unless the project opts in.
- The working `app/pyproject.toml` selects `preset = "release"`; the tracked template stays on `safe` and documents all three presets.
- `README.md`, `docs/DEVELOPMENT_GUIDE.md`, both project files and the version move to 0.17.17.
- The wheel manifest now records third-party import names before the trim pass, so `release`/`minimal` can delete `*.dist-info` without leaving the smoke-test import list empty.
- Tests: `EGG_DIR` / renamed archive assertions, a `release` preset case, and a manifest-ordering case; 256 passed, 7 skipped.

### Verification
1. `python -m pytest app/tests -q`: 256 passed, 7 skipped (0.17.16: 254 passed, 7 skipped). `python -m compileall -q tools/appbuild tools/build.py` and `git diff --check` are clean.
2. Full Windows x86_64 build (`python tools/build.py --target windows-x86_64 --egg`, PySide2 5.15.2.1, CPython 3.8.10) completes `[1/6]`...`[6/6]`. The output contains `bundle/appbuild.dat` (1,970,782 bytes) and no `app.egg`; `site-packages` contains no `*.dist-info` / `*.egg-info` (0.6 MB less than 0.17.16); launcher and target-runtime smoke both pass.
3. Limit: `importlib.metadata.version()` and `pkg_resources.require()` no longer see installed distributions under `release`/`minimal`. Projects that need them should stay on `safe` or keep the matching `*.dist-info` directory via `site_packages_keep`.

## 0.17.16

### Problem
- The application's own Python modules and the extensions this build produced shipped as loose files under `site-packages`, so the shipped code could be read and copied straight out of the bundle. There was no supported way to carry them in one envelope, and no CLI to enable that for a single build.

### Root cause
- `python_build` copied `app/src` and the compiled extensions into the stage and stopped there. `package.py` embedded only the entry source, and the launcher had no import hook before the application entry ran. Nothing in the build described an archive format, a key or a loader.

### Changes
- New `tools/appbuild/egg.py`: `[tool.appbuild.egg]` (`enabled`, `key_hex`, `backend`, `compression`), `EggConfig`, deterministic `pack_egg` (`MAGIC` + SHAKE-256 keystream XOR over a zip with sorted entries and a fixed timestamp), member listing, `application_files()` / `remove_packed_files()`, loader-source validation, the Windows `_memimporter` build (Zig only, cached under `build/cache/memimporter/<target>`), and `egg.json`, which records the key/backend/compression a stage was actually built with.
- New `tools/appbuild/egg_loader.py`: a pure-ASCII `MetaPathFinder` / `Loader` with `memory`, `extract` and `auto` backends. Windows maps extension modules from memory through the vendored `_memimporter`; POSIX decrypts into a private temporary directory and inserts it into `sys.path`. Lookup order matches CPython: extension `__init__`, source `__init__`, extension, source, namespace package.
- `python_build.build_python_package(..., egg=...)` packs the application files after `remove_compiled_source_py()`, deletes the packed originals from the stage, writes `egg.json`, and compiles `_memimporter.pyd` for Windows `auto` / `memory`. `auto` falls back to `extract` with a warning when Zig is absent; `memory` fails instead of silently shipping a backend it cannot run.
- `package.py` embeds `kEggLoader` / `kEggKey` / `kEggBackend` in the launcher and copies `app.egg` to `out/app.egg` on Windows/Linux and `Contents/Resources/app.egg` on macOS. `launcher/src/PyUpper.cpp` exports `APPBUILD_EGG` and installs the loader before the application entry, including in smoke mode.
- `verify.py` checks the egg and its members, that packed application files are gone from `site-packages`, and that `memory` stages carry `_memimporter.pyd`; package verification only requires the egg when one is present, and a stage without an archive is treated as a `--no-egg` build even when the project enables the egg. The smoke script embeds the loader and calls `install()`.
- `tools/build.py` gains `--egg` / `--no-egg`, `--egg-key`, `--egg-backend` and `--egg-compression`.
- Vendored `_memimporter` sources under `tools/appbuild/vendor/memimporter/` (py2exe `_memimporter.c` / `MyLoadLibrary.c` under MIT, `MemoryModule.c` under MPL-2.0), together with their license texts.
- Tests: new `app/tests/test_egg.py` covers the archive round trip, a wrong key, unsafe members, all three backends and the packaged layout, CLI overrides, meta precedence and the loader-source guard.
- Version 0.17.16 in both project files.

### Verification
1. `python -m pytest app/tests -q`: 254 passed, 7 skipped (0.17.15: 223 passed, 7 skipped). `python -m compileall -q tools/appbuild tools/build.py` and `git diff --check` are clean.
2. Full Windows x86_64 build (`python tools/build.py --target windows-x86_64 --egg`, PySide2 5.15.2.1, CPython 3.8.10) completes `[1/6]`...`[6/6]`; launcher and target-runtime smoke both pass. `dist/Upper/app.egg` is 1,970,782 bytes / 24 application files; `_memimporter.pyd` is 198,144 bytes; `site-packages/main.py` and `main.pyd` are gone.
3. Size is unchanged in practice: the egg replaces loose application files one-for-one and is compressed, while the runtime and third-party wheels dominate. This is obfuscation (it raises the cost of reading the shipped code), not strong cryptography; bundle size still comes from `[tool.appbuild.trim]` and Qt pruning.
4. Limits: `_memimporter` is Windows-only and needs Zig; `auto` falls back to `extract` there when Zig is missing. On macOS the `extract` backend writes unsigned `.so` files to a temporary directory, which a hardened-runtime app may refuse to load without `com.apple.security.cs.disable-library-validation`. POSIX hosts were not full-built on this Windows machine; the archive, key handling, member lookup and all backends are covered by unit tests.

## 0.17.15

### Problem
- The 0.17.14 `minimal` preset was written against one wheel layout: `*/plugins/platforms/*qminimal*`, `*/translations/*.qm`, `*/opengl32sw.dll`. A single `*` does not cross a directory, so it matched `PySide2/plugins/...` on Windows but missed `PySide6/Qt/plugins/...` on macOS/Linux and `PyQt5/Qt5/...` / `PyQt6/Qt6/...` on every platform. The strongest preset silently did nothing there.
- `qt_prune._qt_layout()` recognised only a `Qt` payload directory. A PyQt POSIX tree was therefore treated as the flat Windows layout: `plugins`, `qml`, `translations` and `metatypes` were looked up in the package root, where they do not exist, and `prune()` left the payload in place. The same hard-coded `pyside / "Qt"` in `prune()` decided where `examples`, `include` and `resources` were removed from.

### Root cause
- The preset encoded the Windows PySide wheel shape rather than the payload names. PySide POSIX adds a `Qt` level, and PyQt adds a `Qt5`/`Qt6` level on every platform, so layout-dependent patterns have to be written with `**/` between the binding directory and the payload name.
- `_QtLayout` described the pieces of the payload but not the directory that contains them, so callers re-derived that root independently and only knew the PySide name.

### Changes
- `PRESETS["minimal"]` now uses layout-independent patterns: `PySide*/**/examples`, `PySide*/**/include`, `PyQt*/**/examples`, `PyQt*/**/include`, `PySide*/**/opengl32sw.dll`, `PyQt*/**/opengl32sw.dll`, and `PySide*/**/` or `PyQt*/**/` prefixes for `plugins/platforms/*qdirect2d*`, `plugins/platforms/*qminimal*`, `translations/*.qm`, `plugins/imageformats/*qwebp*` and `plugins/imageformats/*qtiff*`. `**/` matches zero or more directories, so one rule covers the Windows flat layout, `PySide6/Qt`, `PyQt5/Qt5` and `PyQt6/Qt6`.
- The tracked `[tool.appbuild.trim]` defaults in both project files now use the same layout-independent form: `PySide*/**/examples`, `PySide*/**/include`, `PyQt*/**/examples` and `PyQt*/**/include`, so the `safe` preset also prunes PySide6 POSIX and PyQt trees instead of relying on `qt_prune` to catch them.
- `_QtLayout` gains `root`, the directory holding the Qt payload. New `_qt_payload_root()` probes `Qt`, `Qt5` and `Qt6`; `_qt_layout()` reports that root and derives `libraries`, `plugins`, `qml`, `translations`, `metatypes` and `libexec` from it. `prune()` uses `layout.root` instead of re-deriving `pyside / "Qt"`.
- Tests: the preset test asserts the new cross-layout patterns; a new trim case builds the four wheel layouts and verifies what the preset removes and what it must keep; four parametrized `_qt_layout` cases cover `PySide2/Qt`, `PySide6/Qt`, `PyQt5/Qt5` and `PyQt6/Qt6`, plus a flat-Windows fallback and a `prune()` case on a `PyQt6/Qt6` tree.
- `README.md`, `docs/DEVELOPMENT_GUIDE.md` §9.4, both project files and the version move to 0.17.15.

### Verification
1. `python -m pytest app/tests -q`: 223 passed, 7 skipped (0.17.14: 216 passed, 7 skipped). `python -m compileall -q tools/appbuild tools/build.py` and `git diff --check` are clean.
2. The new tests cover Windows flat PySide2, macOS/Linux `PySide6/Qt`, `PyQt5/Qt5` and `PyQt6/Qt6`; the prune test confirms the PyQt6 payload root is used for `examples`, `include`, translations and the reachability sweep.
3. A full `python tools/build.py --trim-preset minimal` is re-run on Windows x86_64 to confirm the existing 64.6 MB / 221-file result is unchanged.
4. Limit: macOS/Linux full builds were not run on this Windows host; the layouts are covered by unit tests, and each POSIX host still needs one `[1/6]`...`[6/6]` build.

## 0.17.14

### Problem
- 0.17.13 made the safe trim rules configurable, but the largest optional payload (the software OpenGL fallback, unused platform plugins, Qt translations and image-format plugins) still required hand-written globs in every project.
- There was no single supported way to select a stronger rule bundle while keeping `safe` as the default.

### Changes
- `TrimPolicy.from_config(config, preset=None)` expands a named `PRESETS` bundle. `safe` is empty (only explicit config patterns run); `minimal` adds `**/*.pyi`, PySide2/PySide6 `examples`/`include`, `*/opengl32sw.dll`, `*/plugins/platforms/*qdirect2d*`, `*/plugins/platforms/*qminimal*`, `*/translations/*.qm`, `*/plugins/imageformats/*qwebp*`, `*/plugins/imageformats/*qtiff*`, plus runtime `**/idlelib`, `**/tkinter`, `**/tcl`, `**/tests`, `**/test`.
- Preset patterns are merged after explicit config patterns and deduplicated; `keep` still wins.
- `[tool.appbuild.trim].preset` selects the bundle (`safe` by default), and `tools/build.py --trim-preset {safe,minimal}` overrides it for one build. `config.trim_policy(preset=None)` validates the name before any tree is touched.
- Both config files document `preset` and remain on `safe` by default; version 0.17.14.
- Tests: 4 preset cases (bundle contents, dedupe, CLI override, unknown name) plus template and CLI assertions; 216 passed, 7 skipped.

### Verification
1. `python -m pytest app/tests -q`: 216 passed, 7 skipped (0.17.13: 212 passed, 7 skipped). `python -m compileall -q tools/appbuild tools/build.py` and `git diff --check` are clean.
2. Full Windows x86_64 build with `python tools/build.py --trim-preset minimal` (PySide2 5.15.2.1, CPython 3.8.10) completes `[1/6]`...`[6/6]` and reports `READY: dist/Upper`: 64.6 MB / 221 files (safe 0.17.13: 92.4 MB / 279 files); `site-packages` 48.4 MB, runtime 15.3 MB, launcher 0.92 MB. Trim removed 103 files / 33.4 MB from site-packages (safe: 45 files / 4.2 MB).
3. `PySide2/opengl32sw.dll`, `plugins/platforms/qdirect2d.dll`, `qminimal.dll`, `plugins/imageformats/qwebp.dll` and `qtiff.dll` are absent; `qwindows.dll` and `qoffscreen.dll` remain; `translations` holds no files. Launcher and target-runtime smoke both pass.
4. Risk: `minimal` removes the software OpenGL fallback and optional platform/image plugins. Machines without a usable OpenGL driver (VM/RDP) or applications depending on those plugins, Qt translations, WebP/TIFF may fail or lose functionality; the default remains `safe`.

## 0.17.13

### Problem
- A packaged Qt application still shipped 120.2 MB in 791 files on Windows even with `qt = "imports"`: Qt pruning can only delete payload an import proves unreachable, while C++ headers, the example tree, type stubs and runtime development modules carry no import edge.
- There was no supported way to name that dead payload, so every project-specific reduction meant patching the packager.
- Qt pruning also left `PySide*/examples`, `PySide*/include`, the WebEngine `resources` directory when `QtWebEngineCore` was unused, and the `qwebgl` platform plugin, which drags QtQuick/QtQml and their libraries into the bundle.

### Root cause
- `optimize_site()` and `optimize_runtime_tree()` were fixed policies, and `tools/build.py` had no per-build override. Anything outside the built-in rules was unreachable through configuration.
- A trimmer that deletes a matched directory wholesale cannot express "remove this subtree except one file", while one that merely descends loses the parent's removal decision for descendants that no longer match the original pattern. The keep rule had to be carried down the walk as a forced-removal prefix.

### Changes
- New `tools/appbuild/trim.py`:
  - `TrimPolicy` reads `site_packages`, `site_packages_keep`, `runtime` and `runtime_keep`; validates that every pattern is relative to the trim root (no absolute path, drive letter, empty/`.`/`..` segment); and merges one build's command-line patterns without mutating the configured policy.
  - `trim_tree()` implements relative globs (`*`, `?` and `[...]` within one segment; `**` across directories), removes a matched directory with its whole subtree, gives `keep` priority, and propagates a forced-removal prefix so a kept file under a removed parent preserves only itself and its ancestor chain.
  - `TrimReport` counts removed files, directories and bytes and prints a per-tree summary.
- `[tool.appbuild.trim]` is read by `config.trim_policy()` and threaded through `third_party.install_wheels()` / `optimize_site()`, `runtime.optimize_runtime_tree()`, `python_build.build_python_package()` and `package.package()`.
- `tools/build.py` adds repeatable `--trim-site`, `--trim-site-keep`, `--trim-runtime` and `--trim-runtime-keep`; the patterns are merged onto the configured policy for that build only.
- `qt_prune.prune()` drops `examples` and `include` beside the binding/Qt root, drops `resources` when `QtWebEngineCore` is not kept, and drops `qwebgl` while retaining `qoffscreen` and the rest of the platform category.
- Both `app/pyproject.toml` and the tracked template declare the safe defaults (`**/*.pyi`, PySide2/PySide6 examples and include, `**/idlelib`, `**/tkinter`, `**/tcl`, `**/tests`, `**/test`), document `*_keep`, and move the project version to 0.17.13.
- Tests: `app/tests/test_trim.py` adds 18 cases (glob semantics, subtree deletion, keep precedence including a kept file under a removed parent, relative-path validation, policy merge, runtime/site optimizer integration, template and CLI surface); `app/tests/test_qt_prune.py` adds cases for build payload, WebEngine resources, `qwebgl` and `qoffscreen`.
- Docs: `README.md` and `docs/DEVELOPMENT_GUIDE.md` §9.4 document the interface, glob rules, keep semantics and CLI overrides.

### Verification
1. `python -m pytest app/tests -q`: 212 passed, 7 skipped (at 0.17.12: 192 passed, 7 skipped; 20 cases were added). `python -m compileall -q tools/appbuild tools/build.py` and `git diff --check` are clean.
2. Full Windows x86_64 build (PySide2 5.15.2.1, CPython 3.8.10) completes `[1/6]`…`[6/6]` and reports `READY: dist/Upper`: the bundle falls from 120.2 MB / 791 files to 92.4 MB / 279 files; `site-packages` falls from 104.0 MB to 77.4 MB and the runtime stays at 15.3 MB. Qt pruning removes 364 files and 29 directories (266 MB before compression), the trim pass removes 45 `.pyi` files (4.2 MB), and the launcher is 0.96 MB.
3. In the packaged payload `PySide2/examples`, `PySide2/include`, `PySide2/resources` and `plugins/platforms/qwebgl.dll` are absent, while `plugins/platforms/qoffscreen.dll` remains; the launcher smoke and target runtime smoke both pass.
4. The runtime trim prints nothing on this target because the Windows embeddable runtime keeps its stdlib inside `python38.zip`; the POSIX runtime tree, where `tkinter`/`idlelib`/`tests` are directories, exercises the same code path.

## 0.17.12

### Problem
- The VS Code launch configuration could not build the packaged application on a Windows host: `python tools/build.py --run` stopped at `[4/6] Package + native dependency closure` with `ERROR: PermissionError: [WinError 5] access denied: '...\dist\Upper' -> '...\build\retired\Upper.37880'`, and every stage that leads to it had failed at least once on the way.
- The Qt pruning step died before it could report anything: on Windows the staged target interpreter aborted in preinit with `Fatal Python error: _Py_HashRandomization_Init: failed to get random numbers to initialize Python`.
- The target extensions and the launcher did not compile against the SDK's headers: Cython's own ABI guard, `1 / (int)(SIZEOF_VOID_P == sizeof(void*))`, failed, and `std::snprintf` resolved to a `std::_snprintf` that the GNU C++ library does not have.
- CMake configuration ended in `Invalid character escape` before the resource compiler was ever invoked.
- The payload's architecture guard rejected the whole `windows-x86_64` bundle over a 32-bit `ucrtbase.dll` that no bundled image can load.
- The native dependency closure refused the bundle over Qt libraries the packager had already deleted, because the only executable linking them had been left behind.
- `[6/6]` ran the packaged application and reported `No module named 'QtCore'`, on a payload that was intact.
- Retiring the previous bundle at `[4/6]` read "another process still has this tree open" as "this tree may not be touched", which turns an ordinary rebuild over a running application into a hard failure that names no culprit.

### Root cause
- `qt_prune._runtime_closure()` handed its child probe a hand-built environment block: `PYTHONPATH`, `PYTHONDONTWRITEBYTECODE` and `PATH=/usr/bin:/bin:/usr/local/bin`. That is a POSIX environment, not a smaller copy of the host's, and the interpreter being started is a Windows CPython: without `SystemRoot` it aborts in preinit while initializing hash randomization. Every Windows host build with `qt = "imports"` failed inside pruning, before the launcher was even configured.
- The SDK ships the MSVC-shaped `pyconfig.h` of the official Windows build, and two of its statements describe the wrong ABI for a MinGW-w64 driver. The pointer width is defined only on the branch `pyconfig.h` reaches through `_MSC_VER`, which a GNU driver never defines, so a 64-bit target fell through to the 32-bit view of a runtime whose `PyConfig` the launcher shares. Separately, `pyerrors.h` renames `snprintf` to `_snprintf` under `MS_WIN32 && !HAVE_SNPRINTF` -- right for MSVC's pre-C99 CRT, wrong for MinGW-w64's C99 one.
- CMake copies some `-D` values verbatim into the cache-reload scripts it generates. `CMAKE_RC_COMPILER` lands in `CMakeRCCompiler.cmake` as `set(CMAKE_RC_COMPILER "...")`, where a Windows path is re-read as a CMake string literal and `D:\XY_Project\...` is the invalid escape `\X`. A compiler path CMake finds for itself is normalized; one handed in through `-D` is not, so the tool has to spell it.
- The `win_amd64` PySide2/shiboken2 wheels ship a 32-bit `ucrtbase.dll`. The UCRT belongs to Windows: it is on the closure's host-library list (`native/deps.py`), so it is never resolved and copied, the loader takes it from `System32`, and no image in either wheel maps the copy the wheel carries. Leaving it in makes the arch guard reject an otherwise correct bundle.
- PySide ships each tool it does not import twice, once bare and once under a binding-prefixed name: `lupdate.exe` beside `pyside2-lupdate.exe`. The prefixed copy is a full build of the same tool, and it links the Qt modules that tool needs (`lupdate` reads `Qt5Xml`) rather than the ones the application imports, so the reachability sweep removed those libraries while leaving the only executable that referenced them.
- `top_level.txt` is a claim about a wheel rather than a record of it, and wheels do get it wrong: PySide2's and shiboken2's both declare a bare `QtCore` that neither distribution installs, because their modules live under `PySide2/` and `shiboken2/`. Trusting the claim made the build's own smoke test import a module no distribution provides, so an intact payload failed `[6/6]`.
- Windows reports "another process still holds this tree" as a bare access-denied on the tree itself. At the call site that is indistinguishable from a real permission problem, and the holders are ordinary and short-lived: the application the previous `--run` is still closing, an editor or indexer that resolved and executed `dist/**/python`, an antivirus scan of a freshly written payload.

### Changes
- `qt_prune._runtime_closure()` inherits `os.environ` and overrides only the two variables the probe actually needs, the way every other subprocess in the build tool does; the comment states why a hand-built block is not a smaller host environment.
- `toolchain.windows_gnu_cpython_defines(target)` holds the ABI correction in one place: `-DHAVE_SNPRINTF` always, plus `-DMS_WIN64` for `x86_64` and `arm64` (the 32-bit `pyconfig.h` already reaches the `MS_WIN32` branch, so adding it there would be a second, wrong story). `ensure_zig()` spells them into both the `CC`/`CXX` frontends and `Toolchain.compiler_args`, so the launcher's CMake build and the Cython extensions compile against one view of the headers instead of two.
- `python_build.compile_windows_extensions_with_zig()` forwards `tc.compiler_args`; without it the defines reach the launcher but not the extensions.
- `package._cmake_path()` spells every path a `-D` value carries for CMake (`CMAKE_RC_COMPILER`, `APPBUILD_PYTHON_INCLUDE`, `APPBUILD_EMBEDDED_SOURCE`, `APPBUILD_RESOURCE_RC`). `Path.as_posix()` is the identity on POSIX, so only Windows changes.
- `app/pyproject.toml.example`'s `[tool.appbuild.native].exclude` drops `PySide6/ucrtbase.dll` and `shiboken6/ucrtbase.dll` beside the `vccorlib140.dll` entries, with the reason written above them and a test pinning both lines. The patterns match nothing on Linux or macOS: these are wheel defects, not platform requirements.
- `native/inspect.py` appends `_ARCH_MISMATCH_REMEDY` to both architecture-mismatch messages. The guard is still the right answer for a foreign payload, but the reader has to be told that `[tool.appbuild.native].exclude` is the door out of it, or the tempting move is to weaken the guard.
- `qt_prune.prune()` drops the binding-prefixed spelling beside the bare one, from the same `binding.lower()` prefix the rest of the module already derives.
- `third_party._record_import_roots()` is the RECORD scan the old fallback already had, extracted and promoted to the deciding one: a declared name now counts only if RECORD installs it, and RECORD alone describes the distribution when nothing declared survives. The dist-name fallback stays for distributions with no RECORD at all, and the scan stays platform-neutral because RECORD entries are always `/`-separated.
- `fs.retire_tree()` runs its three steps through `_housekeeping()`, which retries only `winerror` 5/32/33 (access denied, sharing violation, lock violation) up to 30 times at 0.25 s, re-raises anything else immediately, and fails with a message naming the processes that plausibly hold the tree. A POSIX `PermissionError` carries no `winerror`, so nothing is retried there and that behavior is unchanged.
- Tests: `test_runtime_closure_probe_inherits_the_host_environment`, `test_zig_windows_frontend_carries_the_cpython_header_corrections`, `test_zig_compiled_windows_extensions_name_the_64_bit_abi`, `test_launcher_configure_spells_every_path_for_cmake`, `test_template_drops_the_32_bit_ucrt_orphan`, `test_arch_mismatch_names_the_documented_remedy`, `test_windows_pruning_drops_the_binding_prefixed_tool_copy`, `test_direct_import_discovery_rejects_a_declared_module_the_wheel_does_not_install`, and the three retirement cases (`test_retire_tree_waits_out_a_tree_windows_still_holds`, `test_retire_tree_names_what_holds_a_tree_it_cannot_retire`, `test_retire_tree_does_not_retry_a_real_permission_error`). Each was confirmed to fail against the unfixed source.
- `docs/DEVELOPMENT_GUIDE.md` §13 maps the retirement `WinError 5` failure to what holds the tree and to the wait that now precedes the failure.

### Verification
1. `python -m pytest app/tests -q`: 192 passed, 7 skipped (at 0.17.11: 183 passed, 5 skipped; 11 cases were added). `pyflakes` over `app/src`, `app/tests` and `tools/appbuild`, `compileall` over `tools/appbuild` and `tools/build.py`, and `git diff --check` are clean.
2. The launch configuration that was failing now completes end to end: `python tools/build.py --run` on a Windows host with the PBS build SDK (CPython 3.8.10) and `PySide2==5.15.2.1` runs `[1/6]`…`[6/6]`, launches the packaged application, reports `Application exit code: 0`, and leaves `dist/Upper` behind.
3. `python tools/build.py doctor` exits 0.
4. Red before green, per fix: with the change reverted, the corresponding test fails on the unmodified source (the extension build reports `SIZEOF_VOID_P 4`, the generated configure command carries a backslash in a `-D` value, the arch guard rejects the wheel's `ucrtbase.dll`, the prefixed tool copy survives pruning and its Qt5Xml dependency is therefore swept, the smoke test dies on `QtCore`, and the retirement step raises on its first attempt).

## 0.17.11

### Problem
- A packaged Windows application died the moment its window was built: `AttributeError: 'PySide2.QtWidgets.QApplication' object has no attribute 'exec'`, raised from `mvvm/mvvm_bootstrap.py:65` in `MVVMQtApplication.run`. The launcher started, the interpreter came up, Qt imported, `QApplication` was constructed — and then the process ended before anything was shown, with only a native crash dialog to explain it.
- The Qt5 side of the desktop had a second silent defect behind that one: the high-DPI attributes were set on the `QApplication` instance after it existed, which Qt5 ignores once the application is built.
- A packaged bundle carried three `.int` files next to the launcher: `<App>.int` (the entry), `_py_upper_static.int` (a byte-identical copy of the same entry under a name that survives renaming the executable) and `<App>.smoke.int` (the program the build runs under `APPBUILD_SMOKE=1`). One of them was the application and two were copies of it, and the third was build-verification data that no user installs.
- `py_quote()` in `launcher/src/PyUpper.cpp` wrapped every value it handed to Python in a raw literal (`r'...'`) and then escaped the backslash as `\\`. A raw literal keeps both characters, so a Windows path reached Python with every separator written twice. Nothing depended on it being right — the launcher only passes UTF-8 paths and Python accepts the doubled form — so it sat there looking like correct escaping while doing the opposite.
- The application name was the placeholder `MyApp` in the tracked template and in both fallback defaults, and `app/tests/test_e2e_local.py` spelled `dist/MyApp.app` by hand. The name is configuration, but the local end-to-end test carried a second copy of it, so renaming the application did not mean changing one line: it made that test point at a directory that no longer exists.

### Root cause
- `MVVMQtApplication.run()` named the event-loop entry itself: `self.qt_app.exec()`. `exec` is the Qt6 spelling; the Qt5 wrappers were generated while `exec` was still a Python 2 statement, so PySide2 and PyQt5 only publish `exec_`. Writing either name binds the application to one Qt major, and the failure appears only when the loop is actually entered.
- Nothing exercised that line. The build's smoke step, the unit tests and the manual runs all took the headless branch, which calls `processEvents()` and never opens a loop, and every real-Qt leg on this host had PySide6 installed — the binding where `exec` happens to be right. The first Qt5 runtime to run the interactive path was the user's packaged application, which is why a one-word difference reached `dist/`.
- The high-DPI call had the same shape of bug: `app.setAttribute(...)` after `QApplication(...)` is a no-op on Qt5, which reads those attributes while the application object is constructed and logs `Attribute Qt::AA_EnableHighDpiScaling must be set before QCoreApplication is created`. The setting looked present, the warning was easy to read past, and the scaling never applied.
- Entry resolution was inherited from PyStand, whose layout is "the entry is a file next to the executable". That makes renaming the executable a problem for the launcher, and the fix was to write the same program a second time under a name that does not follow the executable. The smoke program reused the same mechanism — write a script, let the launcher run it — which is why verification data ended up in `dist/`.
- The three files were three copies of one program. Both reasons they existed (rename safety, and a smoke program the launcher can run) are answered by putting the programs *in* the launcher, which is where the entry effectively already lived: the packaged entry is generated from `[tool.appbuild].entry` and has no hand-written copy to keep in sync.
- `py_quote` mixed two escaping schemes in one function. A raw literal means "no escapes at all", and the loop below it escaped anyway; only one of the two can own the job.

### Changes
- `utils/qt_compat.py` gained `exec_loop(target, *args, **kwargs)`: it probes the object for `exec` then `exec_`, calls whichever the binding ships, forwards arguments and the return code, and raises `AttributeError: <type> has neither exec nor exec_ (binding X, Qt N)` when neither exists. It is the same capability probe `Signal`/`Slot` already use, and it makes the shim the one place that knows the difference — the module docstring now says so.
- `mvvm/mvvm_bootstrap.py` enters the loop through `exec_loop(self.qt_app)`, so the bootstrap no longer names a Qt major anywhere.
- The Qt5 high-DPI branch sets the attribute where Qt5 reads it: `QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)` — the static, before `QApplication(...)` is constructed. The comment states why the order matters instead of leaving the next reader to rediscover the warning.
- `app/tests/test_qt_compat.py` covers `exec_loop` dispatching on the binding's spelling, argument/return-code pass-through, the missing-entry error, and a new AST invariant (`test_only_the_shim_names_the_event_loop_entry`) that fails on any `.exec(`/`.exec_(` call in `app/src` outside the shim — the same guard shape as the existing single-file binding rule.
- `app/tests/test_mvvm_example.py` splits the fake into `FakeApplicationSurface` (the shared surface, with a class-level `setAttribute` that records into `CREATED["qt_attributes"]`) plus `FakeApplication` (Qt6, `exec`) and `FakeQt5Application` (Qt5, only `exec_`, whose constructor asserts the high-DPI attribute was already set). Two tests use them: `test_run_gui_enters_the_loop_the_binding_ships` drives the whole `run_gui()` path against a PySide2-shaped binding — the historical version reproduces the reported `AttributeError` there — and `test_the_qt5_high_dpi_attribute_is_set_before_the_window` pins the ordering.
- `docs/DEVELOPMENT_GUIDE.md` §9.1 gained rule 6 (the loop is entered through `exec_loop`, enforced by the AST invariant), §9.4's `MVVMQtApplication` paragraph names `exec_loop`, and the §13 table maps the `AttributeError` to ≥0.17.11.
- `package.write_embedded_source()` generates `py_upper_embedded.cpp`: `py_upper_embedded::kEntry` and `::kSmoke` as C++ raw string literals carrying the entry program and the smoke program. `build_launcher()` writes it into the build directory and passes `-DAPPBUILD_EMBEDDED_SOURCE=`, and `launcher/CMakeLists.txt` compiles it in and defines `APPBUILD_HAS_EMBEDDED_SOURCE` so `PyUpper.cpp` knows the symbols exist. `write_entry_scripts()` and `_entry_script()` are gone and `package()` writes no `.int` file at all.
- `config.entry_source()` is the single source of the entry program, shared by `package.py` and `verify.py` (which cannot import the packager without a cycle). `STATIC_ENTRY` is removed from the Python side; the launcher keeps its own constant for hand-made bundles.
- `_embedded_literal()` refuses a payload containing the raw-string delimiter's closing form or a triple double quote instead of quietly switching to another delimiter. The second is what the launcher's bootstrap wraps the same text in, so a payload carrying one would end that Python literal early; both are generator invariants, so they raise.
- Resolution order is now embedded first, file chain second. A packaged launcher never looks next to itself, so a leftover sidecar from the old layout cannot shadow the entry the binary was built with. The file chain (`<stem>.int` → `.py` → `.pyw` → `_py_upper_static.int`) remains for a launcher built by hand, which has nothing embedded to prefer; `APPBUILD_SMOKE=1` runs the embedded smoke program and falls back to `<stem>.smoke.int` on that same build.
- The embedded entry runs through `exec(compile(source, ENTRY_FILE, "exec"))` with `ENTRY_FILE` set to the launcher; a file entry still goes through `runpy.run_path()`. One consequence is recorded in the guide: `runpy`'s `_ModifiedArgv0` temporarily rewrites `sys.argv[0]` to the script path, so an embedded entry now keeps `sys.argv[0]` as the launcher path.
- `APPBUILD_SCRIPT` is exported only when the entry really is a file. Naming a path that does not exist is worse than saying nothing, and a packaged launcher has no such file.
- `py_quote()` is a normal single-quoted literal with real escapes now (`\\`, `\'`, `\n`, `\r`, `\t`, and `\xNN` for control bytes), so one function owns escaping again.
- `verify.py` replaces the two file-existence checks with "no `.int` sidecar next to the launcher" and "the launcher's bytes contain `entry_source()`". The second is the check the first cannot do: it proves the binary that was built carries the entry the configuration names. `run_launcher_smoke()` no longer looks for `<stem>.smoke.int` before running — the run itself is what proves the embedded smoke program.
- The generated declarations start at file scope in `PyUpper.cpp`, not inside its anonymous namespace: inside it they named a different, internal symbol and the launcher link failed with `variable '(anonymous namespace)::py_upper_embedded::kEntry' has internal linkage but is not defined`. The real build is what caught it; the unit tests only read the source text.
- The tracked template, the working copy and both mirroring fallbacks ship `Upper` now: `app/pyproject.toml` / `app/pyproject.toml.example` (`[tool.appbuild.app].name`, annotated in place as the single source of truth), `app/src/utils/paths.py` (`_DEFAULT_APP_NAME`) and `tools/appbuild/config.py` (`or "Upper"`). The last two answer the same question — "the name, when neither a launcher nor a `pyproject.toml` is reachable" — from the two sides of the packaging boundary, which is why they move together.
- `app/tests/test_e2e_local.py::_packaged_root()` reads the name out of the fixture's own `app/pyproject.toml` (through `appbuild.compat.tomllib`) instead of hardcoding `dist/MyApp.app`, and the package-verification test in `app/tests/test_build_tool_compat.py` pins `verify.app_name` to the name its fixture directories were built with, the way the bundle tests in the same file already do.
- README「App 名称」is an operating procedure now: which single line to edit, that the tracked template has to move with it, what the name reaches (bundle / executable / `Info.plist` names / Windows version resource / `APPBUILD_APP_NAME` / window title) and what it does not (renaming the executable, `identifier`, the project name), and that a rename leaves the old bundle in `dist/` because only `--clean` removes it. The guide's layout diagram, configuration example, pruned-size measurement and rename example follow, plus a troubleshooting row for "renamed it and the bundle still has the old name".

### Verification
1. Tests: `python3 -m pytest app/tests -q` is 183 passed, 5 skipped (at 0.17.9: 175 passed, 5 skipped; the Qt5 line added 6 — the 4 `exec_loop` cases plus the 2 example cases — and the embedded-entry line dropped one and added three: the generated translation unit, `_embedded_literal` refusing a payload, and the `py_quote` escaping pin). The matrix pair, `pytest app/tests/test_build_tool_compat.py app/tests/test_py_upper_config.py -q`, is 77 passed, 2 skipped. pyflakes over `app/src`, `app/tests` and `tools/appbuild`, `compileall` and `git diff --check` are clean. `APPBUILD_E2E=1 python3 -m pytest app/tests/test_e2e_local.py -q` is 2 passed — the test that used to carry the application name itself.
2. Red before green: the two new example tests reproduce `AttributeError: 'FakeQt5Application' object has no attribute 'exec'` from `mvvm_bootstrap.py:65` on the unmodified source and pass after it.
3. Real Qt runtimes: a real Qt5 runtime ran the interactive path — PyQt5 5.15.11 (arm64 wheel, installed under `/tmp/qt5venv`) reports `binding: PyQt5 qt_major: 5` and `run() exit code: 0`, and the `AA_EnableHighDpiScaling must be set before` warning is gone with the attribute set statically. Real PySide6 (staged `site-packages`, offscreen, `QTimer.singleShot(0, app.quit)`) also exits 0 through `run()`.
4. macOS arm64 full build, `python3 tools/build.py --target macos-arm64`: `[1/6]`…`[6/6]`, 100 PASS / 0 FAIL, `READY: dist/Upper.app` (`--verify` at 100 PASS / 0 FAIL), launcher smoke exit 0. `find dist -name '*.int'` is empty, `Resources/` holds `runtime` and `site-packages` only, `APPBUILD_SMOKE=1 …/Upper.app/Contents/MacOS/Upper` prints `SMOKE PASS launcher` and exits 0, `codesign --verify --deep --strict` passes, and the interactive path is up (the process is still alive after 6 s, the window was built, `Metal API Validation Enabled` on stderr). `Info.plist` reports `CFBundleName` / `CFBundleDisplayName` / `CFBundleExecutable` = `Upper` while `CFBundleIdentifier` stays `com.example.pyupper`, the launcher bytes contain `Upper` and zero occurrences of `MyApp`, and the real window title is `Upper`: an offscreen probe against the packaged bundle prints `windowTitle()` as `Upper`, and as `Whatever` when run with `APPBUILD_APP_NAME=Whatever`. The same build was also run before the rename and reported `READY: dist/MyApp.app`, which is why some figures below still name the old bundle.
5. Windows cross build, `APPBUILD_WINDOWS_TOOLCHAIN=zig python3 tools/build.py --target windows-x86_64`: `READY: dist/Upper` with `--verify` at 106 PASS / 0 FAIL, `launcher subsystem=gui`, no `.int` in the bundle, both programs found in the PE bytes (`b'from main import main'`, `b'SMOKE PASS launcher'`), and a generated `py_upper_resource.rc` naming `Upper` in FileDescription / InternalName / ProductName and `Upper.exe` in OriginalFilename. Both smokes print `SKIP … cross target` as before.
6. Behaviour probes, all on copies under `/tmp` so `dist/` stays untouched:
  - Rename plus poisoned sidecars: `Contents/MacOS/MyApp` renamed to `Renamed`, with `MyApp.int` and `_py_upper_static.int` planted in `Resources/` that print a marker and `raise SystemExit(99)`. The application starts normally (`Hello from appbuild`, `GUI OK offscreen`, exit 0) and neither sidecar runs, which is both halves of the claim in one run.
  - Hand-made launcher: `cmake -S launcher -B …` without `APPBUILD_EMBEDDED_SOURCE` builds an 85 KB launcher. Placed as `Contents/MacOS/Manual` with a `Manual.int` beside it in `Resources/`, it runs that file and reports `sys.argv[0]` as the sidecar path (exit 7); with no sidecar it fails with `Entry script missing in …/Resources` / `Expected Manual.int, Manual.py, Manual.pyw, _py_upper_static.int or an entry compiled into the launcher` and exit 3.
  - Embedded identity: deleting the packaged `main` extension makes the run fail, and the reported traceback's innermost frame is `File "./MyApp.app/Contents/MacOS/MyApp", line 1, in <module>` — `ENTRY_FILE` is the launcher itself, and the crash-report path still reports it.
  - `APPBUILD_SCRIPT`: a `sitecustomize.py` in the packaged `site-packages` prints the environment on startup. With an embedded entry `APPBUILD_SCRIPT` is `None` while `APPBUILD_HOME` and `APPBUILD_APP_NAME` are unchanged.
- Rename leftovers: both stale artifacts from the old name — `dist/MyApp.app` and `dist/MyApp` — survived the rename exactly as the new troubleshooting row says they would, and were deleted by hand.

### Limitations
- The Windows bundle still needs a Windows machine to be started: the cross build proves the entry bytes are inside the PE and the subsystem is the GUI one, not that Explorer can double-click it. The Windows legs of CI remain the end-to-end evidence.
- This host cannot run the binding that failed: PySide2 publishes no macOS arm64 wheel and Rosetta is unavailable, so the Qt5 leg rests on the PySide2-shaped fake-binding tests and on `exec_loop`'s probe against real PyQt5 (which ships both spellings). The end-to-end confirmation is a repackage on the Windows machine that hit this — `python tools/build.py --target windows-x86_64`, then double-click `dist\Upper\Upper.exe`.
- The generator refuses a program text carrying the raw-string delimiter's closing form or a triple double quote. The entry is three lines and the smoke program two, so the fixed delimiter is enough today; an entry that needed to carry such text should move to a searched delimiter or a byte array rather than have this check relaxed.
- `APPBUILD_SCRIPT` is no longer exported by a packaged launcher. Anything deriving the entry script path from it now reads `None` instead of a path that does not exist; the guide and the environment table say so.

## 0.17.9

### Problem
- Windows targets could only be produced on a Windows host with Visual Studio: `resolve_toolchain` raised `Windows targets require a Windows/MSVC build host` on macOS and Linux before the first compiler step, so the only way to exercise a Windows bundle was CI.
- Qt was addressed by one hard-wired binding. Application code had to write `from PySide6.QtWidgets import ...`, and the pruning pass matched that literal prefix; another binding meant either an import error at run time or a prune pass that quietly kept the full 1.2 GB payload.
- The MVVM layer was a second, incomplete copy: `app/src/mvvm/models/app_model.py` imported four modules that do not exist anywhere in the tree, `PropertyFactory` and `ViewModelFactory` were each defined twice, and Cython was still compiling the dead model.
- The MVVM package could not carry an application on its own. The container had no ViewModel or View registry (an `add_view()` list sat beside them), its service locator was class-level, nothing ever called `start()`/`stop()`, and there was no example that closed the loop from a click to a window, so every gap was a guess rather than a failing test.
- The tree still carried folders that are not part of the architecture: `app/src/models/` held the dead `AppState`, `app/src/plugins/` was an empty package, and the service layer lived outside the MVVM package in `app/src/services/`.

### Root cause
- The toolchain resolver treated "can this host build Windows at all" and "which compiler do we use" as one decision (`vswhere` → `vcvarsall.bat`), so there was no code path in which a non-Windows host emits PE objects.
- The Qt binding was implicit at every import site. Nothing in the tool stated which binding the application uses, so switching bindings was a source-wide edit, and `qt_prune` failed open: its regex matched nothing, it printed `app/src does not reference a Qt binding, keeping the full Qt payload`, and the build continued to ship everything.
- The MVVM port copied a directory rather than the module graph, so files that were dead in the source tree arrived as-is and the factories were duplicated instead of moved.
- The port stopped at the layers that happened to compile. With no window ever driving the framework, a container whose registries were missing, whose `run()` duplicated `add_view()`, and whose locator was shared by every application looked fine; the same reason kept the leftovers in place — nobody imported them, so nothing broke.
- Qt names were imported at module level in `views/main_window.py` and `mvvm_bootstrap.py`. That made "import the application entry point" mean "install Qt", so the binding-free import the framework is supposed to guarantee was never actually exercised.

### Changes
- `APPBUILD_WINDOWS_TOOLCHAIN=zig` lets a macOS or Linux host build Windows targets. The host-native Zig release named by `APPBUILD_ZIG_VERSION` (default `0.16.0`) is resolved from `ziglang.org/download/index.json`, verified against the SHA256 in that index, unpacked under `build/host-tools/zig/<version>-<host>` behind a `.verified` marker, and invoked as `zig cc`/`zig c++` with `-target <arch>-windows-gnu`. The MSVC triple is rewritten to the GNU one because Zig 0.16 bundles no MSVC cross CRT, and the packaging triple's `i686` is translated to the architecture name Zig actually knows (`x86`). Archive members are validated (no traversal, no absolute paths, no duplicates) before unpacking, and a checksum mismatch aborts the build.
- `Toolchain.compiler_args` carries the arguments that turn a compiler path into a usable frontend, so a cross compiler is a first-class toolchain rather than a string baked into `CC`. Windows extension compilation gained an executable path that does not need the host setuptools driver: `zig cc -shared -I<include> -L<libs> -lpython3XX` against the SDK import library. The launcher's CMake configure receives generated `zig-cc`/`zig-cxx`/`zig-rc` wrappers plus `CMAKE_SYSTEM_NAME=Windows`, `CMAKE_RC_COMPILER`, `-municode` and `CMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY`.
- Cross targets no longer pretend they ran the target: `run_launcher_smoke` prints `SKIP launcher smoke: cross target` when the target is not the host, matching the runtime smoke that already skipped.
- The macOS architecture no longer appears twice in the toolchain environment: extensions pass `-arch <arch>` themselves and the launcher uses `CMAKE_OSX_ARCHITECTURES`, so `CFLAGS`/`CXXFLAGS`/`LDFLAGS`/`ARCHFLAGS` carry no second copy.
- The launcher disables the embeddable runtime's `python3XX._pth` at startup (renamed to `.disabled`), because that file cuts `site-packages` out of the search path the launcher configures itself.
- `utils/qt_compat.py` is a module proxy instead of a function table: `from utils.qt_compat import QtWidgets` hands back a module object built by PEP 562 attribute resolution, so an IDE completes `QtWidgets.QMainWindow` and a type checker reads the `PySide6` stubs through the `TYPE_CHECKING` import, while no binding is imported at module import time. `Signal`/`Slot` keep their spelling on either binding (`Signal`/`pyqtSignal`, `Slot`/`pyqtSlot`), a misspelled `Qt*` module fails on the import line, a missing attribute reports the binding, and a test asserts that only this file names a binding.
- `qt_prune` reads imports with `ast` instead of one regex: it detects the binding in use (`pyside2`/`pyside6`/`pyqt5`/`pyqt6`), follows imports that come through `utils.qt_compat`, and raises with the offending path when a source file cannot be parsed, instead of failing open.
- The MVVM package lives in `app/src/mvvm/` without the dead model, with one home per factory (`mvvm/core/factory.py`) and unused imports removed; the template gains the Windows-shaped PySide6 plugin/QML exclude prefixes so both wheel layouts prune the same payload.
- `MVVMApplication` owns its registries (`register_viewmodel`/`get_viewmodel`, `register_view`/`get_view`, `register_service`/`resolve_service`) plus `start()` and `stop()`; `ServiceLocator` is per instance, and the redundant `add_view()`/`run()` pair is gone. `MVVMQtApplication.prepare()` fixes the order once (container → viewmodels → views → `start()`), and subclasses only fill in `initialize_viewmodels()`/`initialize_views()`.
- The Qt names move into the functions that actually build a window (`create_application()`, `MainWindow.__init__`), so `import application` loads no binding — pytest, pyflakes and Cython compile the application without a Qt install, and a test asserts it.
- `ViewBase` binds correctly: a binding whose target resolves to a callable calls it (`QLabel.setText`) instead of `setattr`-ing over the method name, and a two-way binding has to name its getter (`getter_name=`) rather than have one guessed from the setter — the guess silently read the wrong value for every Qt pair whose names differ (`setText`/`text`, `setWindowTitle`/`windowTitle`).
- The desktop gains a working example: a `关于 MVVM 架构` button binds to `MainViewModel.show_about_command`, which flips the `about_visible` property; the main window opens the About window on that notification and the About window's close button binds to `hide_about_command`. One ViewModel serves both windows and `about_visible` is the single source of truth.
- The Python 3.8 leg of the compatibility matrix failed while 3.9 through 3.13 stayed green: that job runs `app/tests/test_build_tool_compat.py` and `app/tests/test_py_upper_config.py`, which loads `app/tests/conftest.py`, and the new fake-binding helper annotated its parameter as `dict[str, dict[str, dict[str, object]]]` without `from __future__ import annotations`. A PEP 585 generic in a signature is evaluated when the module is defined, so 3.8 raised `TypeError: 'type' object is not subscriptable` while importing conftest, before a single test ran. The missing future imports are added, and a new guard test walks `app/src`, `app/tests` and `tools` and fails on any module that evaluates a PEP 585 generic or a PEP 604 union at definition time.
- `app/src/models/` and `app/src/plugins/` are deleted (dead state object, empty package), and the service layer moves into the architecture it belongs to: `app/src/services/hello.py` becomes `mvvm/services/greeting.py` with a `GreetingService` the container registers and injects. `app/src/utils/` stays — `utils.paths.app_name()` is the launcher contract.
- The Zig cross path produced a launcher that was not a GUI one. CMake spells `WIN32_EXECUTABLE` as `-mwindows`, and clang's driver — the one Zig goes through — reports it as an unused argument and drops it, so every cross-built launcher linked the console subsystem: an Explorer double-click opened a console window beside the application and the `AttachConsole(ATTACH_PARENT_PROCESS)` path was never reached. `launcher/CMakeLists.txt` now asks its non-MSVC linkers for `-Wl,--subsystem,windows` on the target itself (MSVC keeps using `WIN32_EXECUTABLE`, whose linker does not accept `-Wl,...`), and the console escape hatch is untouched because it is a different branch. `BinaryInfo` gained a `subsystem` field read from `IMAGE_OPTIONAL_HEADER.Subsystem` (PE32 and PE32+ agree on that offset), and `verify.py` fails a Windows package whose launcher is not the expected subsystem — GUI by default, console only under `APPBUILD_LAUNCHER_CONSOLE=1` — so the defect can no longer pass silently.
- Zig does cross-compile `windows-x86`; the guard claiming otherwise was wrong. `zig cc -target x86-windows-gnu` links the real launcher and a `python313.lib`-linked extension as PE32 (`machine 0x14c`, `subsystem 2`), the same command the MSVC path uses, so "Zig 0.16 ships no 32-bit Windows cross toolchain" only blocked a build that works. The guard is gone along with the test that pinned it, `CMAKE_SYSTEM_PROCESSOR` comes from the packaging target (`x86`/`AMD64`/`ARM64`) instead of an arm64/AMD64 ternary that reported every 32-bit configure as AMD64, and `ensure_zig` translates the triple's `i686` into the `x86` Zig names.
- `app/src/core/` is gone, because it collided with the framework's own `app/src/mvvm/core/`. The composition root — the one file that imports all four MVVM layers — is now `app/src/application.py`, and the Qt shim joins the launcher contract in `app/src/utils/qt_compat.py`, where `utils` stays a leaf package that imports no application module. `main.py` is still the entry file and only hands control to the composition root.

### Verification
- `python -m pytest app/tests -q`: 175 passed, 5 skipped (at the previous commit: 141 passed, 5 skipped; 30 new tests); the same suite is green on CPython 3.8.20, and `pytest app/tests/test_build_tool_compat.py app/tests/test_py_upper_config.py -q` — the exact pair the 3.8 matrix job runs — is 71 passed, 2 skipped; `APPBUILD_E2E=1 python -m pytest app/tests/test_e2e_local.py -q`: 2 passed; pyflakes clean over `app/src`, `app/tests` and `tools/appbuild`, `compileall` and `git diff --check` clean.
- macOS arm64 full build, `[1/6]`…`[6/6]`: 100 PASS, `Qt pruning: removed 315 file(s) and 158 director(ies), freed 1101 MB`; staging `site-packages` fell from 1.2 GB to 109 MB (PySide6 1.2 GB → 105 MB) and `dist/MyApp.app` is 100 MB with 58 MB of PySide6 inside it. The same build before the prune fix printed `keeping the full Qt payload`. `--run` exits 0 with `GUI OK offscreen` and `codesign --verify --deep --strict` passes. The staged `site-packages` now holds `application`, `main`, `mvvm`, `utils` and the wheels only — no `models/`, `plugins/` or top-level `services/`.
- The example was exercised against a real PySide6 6.11.0 runtime on the offscreen platform: the window lists `Hello from appbuild` and the `关于 MVVM 架构` button, clicking it opens the About dialog (title `关于 MVVM 架构`, body describing the four layers), and the dialog's close button hides it again.
- `APPBUILD_WINDOWS_TOOLCHAIN=zig python tools/build.py --target windows-x86_64` finishes `[1/6]`…`[6/6]` on macOS arm64 and prints `READY: dist/MyApp` with 433 native binaries checked; both runtime smokes report `SKIP ... cross target`.
- New tests cover the Qt proxy (module and attribute resolution, `Signal`/`Slot` spelling on both bindings, the single-file binding invariant), the prune pass reading the shim (including a parenthesised multi-line import) and refusing an unparseable source, the whole MVVM module graph importing against a fake binding, the container registries/`start`/`stop` and per-application service scoping, the binding rules (setter call vs. attribute assignment, the explicit getter a two-way binding needs), the example's whole chain — button click → command → `about_visible` → window shown/hidden — against fake Qt components, and the Zig archive/host guards. The subsystem work is covered by parsing the optional header of all three cross-built launchers, which report `subsystem=2 (gui)` for windows-x86_64, windows-arm64 and windows-x86 while the `APPBUILD_LAUNCHER_CONSOLE=1` build reports `subsystem=3 (console)`; the dist launcher built before this fix fails the new check with `launcher subsystem: console, expected gui` and the freshly built one passes it. `compile_windows_extensions_with_zig` on windows-x86 emits `probe_module.cp313-win32.pyd` with `machine=0x14c` importing `python313.dll`.

### Limitations
- The Zig path emits MinGW-w64 (`*-windows-gnu`) binaries, which is not the ABI a Visual Studio build produces. Windows hosts keep the MSVC path unchanged, and the Windows CI legs remain the only end-to-end evidence for the PE bundle.
- Dynamic Qt imports (`importlib`, QML `import`) stay invisible to the prune pass; such an application must list its modules explicitly.

## 0.17.8

### Problem
- A Windows build stopped at the first compiler step with `RuntimeError: Target Python import library not found under ...\runtimes\windows-x86_64\3.13.5`. Every Linux and macOS leg built, so the failure belonged to the shape of the Windows runtime rather than to the target: the import library the linker needs was being read out of the release runtime, which since 0.17.7 is the python.org embeddable ZIP and carries no `libs/` directory at all.

### Root cause
- The tree the compiler reads and the tree that ships were addressed by one field. `TargetPython.root` held the *runtime* root while the include directory beside it already came from the SDK through the runtime manifest; the import-library lookup was the one consumer that kept walking the packaged tree, and it only worked by accident — before 0.17.7 the release runtime *was* the PBS install tree, which happens to carry `libs/python3XX.lib`.
- The SDK info dict exposed the compiler-facing tree under `root`, and the two providers filled that key with different trees: PBS with the SDK, `local` with the runtime. Reading it decided which of the two a build got.

### Changes
- `TargetPython.root` is `sdk_root` now, and `resolve_target_python()` reads `info["sdk_root"]`. Both providers name the SDK tree the same way; where the packaged tree is reported it is called `runtime_root`, so no key means two different directories.
- `_windows_import_library()` searches `libs/` and `install/libs/` under the SDK. A missing versioned import library now reports the SDK path and states that the library is a compiler input and is never taken from the runtime.
- The development guide states which tree each Windows build input comes from and lists the failure in the troubleshooting table.
- The local end-to-end fixture follows the same split: the import libraries it links against sit in the SDK half, not in the runtime half it copies.

### Verification
- `python -m pytest app/tests -q`: 141 passed, 5 skipped.
- The import-library test now plants a `libs/python313.lib` in the *runtime* tree and leaves only the shim in the SDK: the build must fail there, and the successful case asserts the linker's search path is the SDK path and never the runtime path. On the old lookup this test passes silently instead.
- `APPBUILD_E2E=1 python -m pytest app/tests/test_e2e_local.py -q`: 2 passed.
- Full macOS arm64 PySide6 build on the same pin: `[1/6]`…`[6/6]` green, 40 PASS, `--run` exit 0, `codesign --verify --deep --strict` valid.

### Limitations
- The Windows legs of CI remain the only end-to-end evidence for the Windows bundle; this machine cannot execute a PE binary.

## 0.17.7

### Problem
- The Windows package shipped the same PBS runtime as every other platform: a regular CPython install tree (`Lib/`, `DLLs/`, `include/`, `libs/`, `tcl/`, `Scripts/`, 3 271 files and 65 MB for 3.13.5 x86_64) even though the launcher embeds the interpreter and nothing ever runs `python.exe`. The embedding layout python.org publishes for Windows was not used at all.
- The target Python pin was only ever checked against PBS. Python 3.11.13 is a valid PBS version with no official Windows embeddable ZIP, so a pin that cannot produce a Windows package looked correct until a Windows build ran.

### Root cause
- `runtime.py` had one acquisition path per provider, and the PBS path is the POSIX shape: unpack `install_only_stripped` into the runtime root. Windows needs the same interpreter in a different shape, published by a different project than the one publishing the build SDK.
- The Windows compiler-side needs are not the release runtime's needs: resolving target wheels and probing the Qt import closure must run an interpreter with pip, while the embeddable interpreter has no pip and ignores `PYTHONPATH` through its `._pth`.

### Changes
- Windows with `provider = "pbs"` takes its release runtime from the official python.org embeddable ZIP (`python-<version>-embed-{win32,amd64,arm64}.zip`). It is cached under `.cache/python.org/<python>/<target>/`, validated before installation (flat single-level members, no traversal, no duplicates, required members present), unpacked unmodified into `runtimes/<target>/<python>`, and recorded in the lock file as `runtime.source = "python.org"` with its SHA256.
- PBS keeps supplying the full SDK for the same target Python: extension compilation, `pip download`/target resolution and the Qt import-closure probe all use the SDK interpreter. The SDK stays a build input and never enters `dist/`.
- `runtime_executable()` returns `<runtime>/python.exe` for Windows PBS, since the embeddable layout has no `bin/`.
- `_checks_for_package()` asserts the packaged Windows runtime is the embeddable shape: `python3.dll`, `python3XX.dll`, `python3XX.zip`, `python3XX._pth` present, `Lib/` and `DLLs/` absent.
- Launcher: an embeddable runtime keeps its standard extensions beside `python3XX.dll` instead of in `DLLs/`, so the Windows search path falls back to the runtime root when `DLLs/` is missing.
- `verify_lock()` rejects a locked Windows PBS target whose runtime was not recorded as coming from python.org, so an existing lock cannot silently rebuild the old shape.
- A pinned version python.org publishes no embeddable ZIP for now fails with the version, the target and the URL instead of a bare HTTP 404.
- `app/pyproject.toml.example` moves to `3.13.5`, the version available both as three Windows embeddable ZIPs and across all seven PBS SDKs; README, the development guide and the CI cache key follow.

### Verification
- `python -m pytest app/tests -q`: 140 passed, 5 skipped.
- All seven target triples resolve PBS inputs at 3.13.5 (tag 20250723).
- The three real python.org ZIPs were downloaded and unpacked: 34/36/35 entries, flat layout, required members present, and every image passes the target architecture guard (29/30/30 images, 0 failures; 17.2/20.2/20.8 MB).
- windows-x86_64 end to end: PBS SDK 3.13.5 downloaded (270 MB, `install/python.exe`), runtime manifest format 4 written and validated, lock written (format 5, `source: python.org`) and `verify_lock()` passes.
- Full macOS arm64 PySide6 build on the new pin: `[1/6]`…`[6/6]` green, 40 PASS including `native binaries checked=48`, launcher smoke, `--run` exit 0, `codesign --verify --deep --strict` valid.

### Impact
- The Windows runtime payload drops from 65 MB / 3 271 files to 20 MB / 36 files (x86_64, 3.13.5) and no longer contains `Lib/`, `DLLs/`, `include/`, `libs/`, `tcl/`, `Scripts/` or a pip to prune. The interpreter version does not change; only the runtime shape and its publisher do.

### Limitations
- The Windows bundle can only be executed on Windows, so the three Windows CI legs (packaged launcher import smoke) remain the only end-to-end evidence for it.

## 0.17.6

### Problem
- Every build regenerated the Cython translation unit of every application module and recompiled every extension, and ran those invocations one at a time. A rebuild cost the same as a first build, and the cost scaled with the size of the application instead of the size of the edit.

### Root cause
- `build/cython` and `build/native/<target>` were deleted at the start of every build and regenerated with `cython --force`, so no output ever survived a build. Each module was compiled by its own blocking `subprocess.run`, so the wall clock was the sum of every file.

### Changes
- Cython output and compiled extensions are cached under `build/cache/`, keyed by content: a translation unit by the source text and the Cython version, an extension by the exact compiler command line (compiler, architecture, ABI suffix, SDK include directory, flags) and the content of the C it compiles. A module whose inputs did not change is taken from the cache instead of rebuilt. The two layers chain, so editing a `.py` invalidates its `.c` and its own extension and nothing else.
- Only current sources are staged, so artifacts of removed or renamed modules can never be packaged, and the "wipe the intermediate tree first" step is gone.
- Cython and compiler invocations run on a thread pool, one job per CPU by default, because each invocation is an independent CPU-bound process.
- `[tool.appbuild.build]` adds `jobs` (0 = one per CPU) and `incremental` (default `true`; `false` forces a full recompile).
- `--clean` still removes `build/`, and therefore the cache.

### Verification
- 115 unit/compatibility tests pass (5 skipped), including 8 new tests that pin cache reuse, per-module invalidation, Cython-version invalidation, the `incremental = false` escape hatch, the Windows setuptools path and the new configuration.
- Two consecutive full macOS arm64 PySide6 builds: 33.2 s then 31.4 s, the second reporting `Cython: 5 module(s) up to date` and `Compile: 5 extension(s) up to date`, with `--verify` green (56 native binaries checked) and the launcher smoke passing.
- On a synthetic 60-module application (14 CPUs) the Cython + extension stage went from 48.0 s sequential to 4.5 s parallel cold, 0.14 s with nothing changed, and 0.74 s after editing a single module.

### Impact
- Rebuild time now scales with the size of the edit rather than the size of the application. `build/cache/` grows with the application and is disposable: `--clean` removes it.

## 0.17.5

### Problem
- The launcher inherited four gaps from PyStand that only show up in a finished application: no entry fallback when the executable is renamed, no way for the application to learn its own bundle root, a fatal error that vanished silently when there was no console, and a Windows build that either opened a console window on every launch or lost its output entirely.
- A packaged Windows executable had no version resource, so it looked like an anonymous binary in the file properties.

### Root cause
- Everything was derived from `argv[0]`; diagnostics went to a stream that may not exist; the Windows build used the default (dynamic) CRT and the default subsystem; and the application guessed its resource directory by counting parent directories.

### Changes
- Entry resolution now tries `<stem>.int`, `<stem>.py`, `<stem>.pyw` and finally the rename-safe `_py_upper_static.int`; the packager writes both `<App>.int` and `_py_upper_static.int` with identical content, and `--verify` checks for the static entry.
- The launcher exports `APPBUILD_HOME`, `APPBUILD_RUNTIME`, `APPBUILD_SITE_PACKAGES`, `APPBUILD_SCRIPT` and `APPBUILD_EXECUTABLE`. `utils.paths.resource_root()` prefers `APPBUILD_HOME/resources` and only falls back to counting parent directories when the variable is absent.
- Fatal errors are reported through a native dialog (Windows `MessageBoxW`, macOS `CFUserNotification` with a 120 s timeout, Linux `zenity`/`xmessage`) unless stderr is already visible or `APPBUILD_NO_DIALOG` is set.
- Unhandled application exceptions are captured by the bootstrap into `TMPDIR/py_upper-<pid>.log` and reported after `Py_FinalizeEx`, so a double-clicked bundle shows a traceback instead of exiting silently; the report file is deleted on the way out.
- Windows: wide-character entry point (`wWinMain`, `wmain` in the console build), UTF-8 paths through `std::filesystem::u8path`, `LoadLibraryExW(LOAD_WITH_ALTERED_SEARCH_PATH)`, `AttachConsole(ATTACH_PARENT_PROCESS)` that never steals an existing redirection, static CRT (`/MT`), GUI subsystem by default with `APPBUILD_LAUNCHER_CONSOLE=1` as the debug build, and a generated `VERSIONINFO` resource.
- The launcher smoke test and the CI integration run now set `APPBUILD_NO_DIALOG=1`, so a failure can never block a job on a dialog.
- Removed the leftover `app/resources/config/app.toml` and the packaging-time writer that regenerated it: nothing ever read the file, and the application name already has one source of truth in `app/pyproject.toml`. `app/resources` is now an optional payload directory — a project without it packages normally, and the tree is copied only when it exists.
- The application name is usable from the application itself: the packager passes it to CMake (`-DAPPBUILD_APP_NAME`), the launcher exports `APPBUILD_APP_NAME` (falling back to its own filename stem only when built by hand), and `utils.paths.app_name()` reads it. Running from a source tree there is no launcher, so the helper reads the same `[tool.appbuild.app].name` instead of a second copy. The demo window title now comes from that helper rather than a hardcoded `"py_upper"`.
- The application configuration is a Git-ignored working copy now: `app/pyproject.toml.example` is the tracked template and `app/pyproject.toml` — application name, dependencies, runtime version — stays on the machine. A missing working copy is a hard error naming the exact `cp` command, not a silent fallback to the template, and CI creates the file before building.
- The tracked template pins no dependencies: `app/pyproject.toml.example` declares `dependencies = []` and describes a real entry in a comment, so a fork cannot inherit the pins of whoever cloned first. The working copy still carries the real set, and the CI integration job materializes its copy with the repository's own dependencies because the repository's application needs PySide6 to run. The E2E fixture rewrites the same key and now anchors its pattern to the start of the line, so a commented-out example can never win over the declaration that is in effect.

### Verification
- macOS arm64 with PySide6 6.11.0: full build + `--run` exits 0 and prints `GUI OK offscreen`; `--verify` reports 40 PASS / 0 FAIL; `codesign --verify --deep --strict` passes.
- Rename probe: the packaged launcher copied to `Renamed.app/Contents/MacOS/Renamed`, with no `Renamed.int` present, starts through `_py_upper_static.int` (exit 0).
- Failure probes: an entry that raises prints the traceback, exits 1 and leaves no report file behind; a missing entry exits 3 and lists the candidate names.
- App-name probe: a bundle whose entry prints `APPBUILD_APP_NAME` reports `MyApp`; the same bundle with the executable renamed to `Renamed` and no `Renamed.int` still reports `MyApp` through `_py_upper_static.int`, and `utils.paths.app_name()` inside the packaged bundle resolves to the same value.
- Missing-configuration probe: with `app/pyproject.toml` deleted, `--doctor` and the test suite both stop with `app/pyproject.toml is missing` plus the copy command; recreating it from the template restores a clean run. `git check-ignore -v app/pyproject.toml` reports the `.gitignore` rule.
- Template probe: the CI step's script was run against the tracked template and produced an `app/pyproject.toml` that parses with the repository's dependency set; `test_tracked_pyproject_template_is_complete` fails if the template ever pins a dependency again.
- `python -m pytest app/tests -q`: 70 passed, 2 skipped (the E2E pair, skipped without `APPBUILD_E2E=1`); with `APPBUILD_E2E=1` both pass as well.

### Limitations
- The Windows launcher is exercised by CI only; the version resource deliberately carries no icon because the repository has no `.ico`/`.icns` asset yet.

## 0.17.4

### Problem
- The build tool had grown to 27 modules, several of which were thin layers around the same concept: `runtime.py`/`runtime_provider.py`/`runtime_optimize.py`, `pbs_assets.py`/`pbs_sdk.py`, `verify.py`/`smoke.py`, `package.py`/`launcher_build.py`/`release_artifacts.py`, plus a `wheel.py` facade nothing imported and a four-times-duplicated `sha256` implementation.

### Root cause
- Each fix landed as its own module instead of extending the module that already owned the concept.

### Changes
- Merge the PBS asset resolver and the SDK acquisition into `pbs.py`.
- Merge runtime provider dispatch, PBS runtime acquisition and release-safe optimization into `runtime.py`.
- Merge the static verification with the target-runtime and launcher smoke tests into `verify.py`.
- Merge the launcher build, bundle assembly and release manifest into `package.py`.
- Move the Unix target extension compiler into `application_build.py`, which already owned the Windows path.
- Delete the unused `wheel.py` compatibility facade and the four duplicate `sha256` implementations; hashing now lives in `fs.sha256`.
- Rename the test modules that followed the removed names (`test_smoke.py` to `test_verify.py`, `test_release_artifacts.py` to `test_package.py`).
- Clear every unused import and variable reported by pyflakes across `tools/`, `app/src` and `app/tests`.

### Verification
- Module count 27 to 19, total lines 3597 to ~3550 with no behaviour change.
- pyflakes reports no undefined names, unused imports or redefinitions.
- Full suite on macOS arm64 with `APPBUILD_E2E=1`: 62 passed.
- Full PySide6 6.11.0 build on macOS arm64 after the merge: `--run` exit 0, Qt pruning frees 1101 MB, `--verify` 39 PASS / 0 FAIL, `codesign --verify --deep --strict` passes, and the real cocoa window opens.

### Limitations
- The merge is mechanical: public entry points are unchanged, but any external script importing the removed modules must switch to `pbs`/`runtime`/`verify`/`package`.

## 0.17.3

### Problem
- Import-driven Qt pruning removed the macOS cocoa platform plugin, so a packaged application failed to start with `qt.qpa.plugin: Could not find the Qt platform plugin "cocoa"` and only `offscreen`/`minimal` remained.
- The build's Qt smoke test only exercised the offscreen platform, so the regression passed every gate.

### Root cause
- The plugin filter compared a plugin's dependencies against the Qt modules reachable from the kept wrappers, but the dependency-to-module mapping also classified system frameworks (`CoreVideo`, `IOSurface`, `ColorSync`, ...) as Qt modules. `libqcocoa.dylib` links those system frameworks, so it looked like it needed Qt modules the application never imports and was dropped.

### Changes
- Only treat Qt-prefixed frameworks and Qt-prefixed libraries as Qt modules; system frameworks no longer participate in the decision.
- Keep the whole `platforms` plugin category unconditionally: platform plugins decide whether the application starts at all.
- Add regression tests for the system-framework mapping and for a platform plugin that references an extra Qt module.

### Verification
- macOS arm64 with `PySide6==6.11.0`: the packaged launcher reports `PLATFORM cocoa`, the application opens a real window, `--verify` passes (39 PASS / 0 FAIL), `codesign --verify --deep --strict` accepts the bundle, and the pruned payload still measures 154 MB (pruning frees 1101 MB).
- Full suite: 60 passed, 2 skipped.

### Limitations
- The offscreen smoke cannot prove the cocoa/windows/xcb platform plugin loads; the unconditional platform-plugin rule is what guarantees it.

## 0.17.2

### Problem
- A packaged PySide6 application shipped the entire Qt payload: 1.2 GB, of which `QtWebEngineCore` alone is about 450 MB of Chromium. Applications packaged by other tools are far smaller because they only bundle the Qt modules the application imports.
- The application had no window, so a broken Qt payload could only be detected by importing modules, not by using Qt.

### Root cause
- `[project].dependencies` installed whole wheels and the optimizer had no notion of which parts of a dependency an application actually uses.

### Changes
- Add a Qt main window to the application entry point. `APPBUILD_HEADLESS=1` builds the same window on the offscreen platform, so CI and the build smoke can prove Qt works without a window server.
- Add import-driven Qt pruning, enabled with `[tool.appbuild.optimize].qt = "imports"`: read the `PySide6.Qt*` modules referenced by `app/src`, resolve the transitive closure with the target runtime, then drop unused wrapper modules, Qt libraries, plugin categories, the QML tree, shiboken's QML helper, Qt tooling binaries and tooling translations.
- Drop plugins whose Qt dependencies are not part of the kept module set. This removes the virtual-keyboard input context (which pulls QtQml/QtQuick) and the PDF image format (which pulls QtPdf), with an explicit exception so SVG icon support survives.
- Accept an explicit module list instead of `"imports"`; the list is expanded through the same runtime closure so it cannot drop a wrapper that the imported modules need.
- Keep `"all"` as the default, so projects that rely on Qt's dynamic loading keep the full payload.

### Verification
- macOS arm64 with `PySide6==6.11.0`: the packaged application shrank from 1.2 GB to 153 MB (PySide6 1.1 GB to 104 MB) with the window still opening, `--verify` passing and `codesign --verify --deep --strict` accepting the bundle. `strip_native = true` reaches 141 MB.
- Full suite on macOS arm64: 59 passed, 2 skipped, plus the hermetic local end-to-end build with `APPBUILD_E2E=1`.

### Limitations
- Qt pruning cannot see modules loaded dynamically (for example through `importlib` or a QML file). Use an explicit module list for those applications.
- Pruning runs only when the target runtime can be executed on the build host; a cross target keeps the full Qt payload.

## 0.17.1

### Problem
- macOS builds failed at several stages that only a real host and a real dependency set expose: Cython extensions did not link, the package scan rejected the bundled runtime, the runtime copy lost its execute bits, ad-hoc signing left a stale bundle seal, and `--verify` was not idempotent after a build.
- The unit suite wrote its PBS metadata fixture into the project's real `.cache/pbs/uv-download-metadata.json`, so any later `macos-arm64` build failed with "No PBS runtime metadata" until the cache was deleted.
- With a real `PySide6`/`pyserial`/`bleak`/`qasync` dependency set the third-party path broke: environment markers were evaluated against the host interpreter, multi-hundred-megabyte wheels aborted on a single socket timeout, the Qt dependency closure degenerated to O(files x dependencies), optional Qt plugins with unsatisfiable dependencies failed the whole build, pyobjc `*.dSYM` debug bundles were treated as loadable images, and import roots were derived by scanning all of site-packages.
- Packaged Windows applications could not import dynamic stdlib extensions such as `_ssl`, `_socket` and `_ctypes`, because `DLLs` was missing from the module search path.
- Nested macOS code such as `QtWebEngineCore.framework/Helpers/QtWebEngineProcess.app` could not be ad-hoc signed inside-out, and a relative launcher invocation resolved the bundle root incorrectly.

### Root cause
- Platform- and interpreter-specific assumptions were applied where the target contract required the target's own values.
- Verification and smoke steps mutated the artifacts they were verifying, and test fixtures wrote into shared project state.
- Native resolution treated every lookup as a fresh tree walk and every Mach-O file as a loadable image.

### Changes
- Link macOS Cython extensions as bundles with `-undefined dynamic_lookup`, matching CPython's own `LDSHARED` and the launcher's `RTLD_GLOBAL` symbol resolution.
- Scope the whole-tree architecture check to the container format the target OS can load, so inert foreign-format payloads such as the runtime's Windows setuptools stubs no longer fail a correct package.
- Preserve execute bits when copying files while still never replaying restrictive source modes.
- Keep `--verify` idempotent by disabling bytecode writes for the target-Python smoke, and disable bytecode caching in the launcher through `PyConfig.write_bytecode` so a packaged app never mutates its own signed bundle.
- Sign macOS native payloads inside-out, deepest path first, with the launcher last.
- Isolate the PBS metadata fixture in tests so the real cache can no longer be poisoned.
- Resolve target wheels with the target runtime's own interpreter when it is natively executable, so environment markers, tags and `Requires-Python` all match the target instead of the host.
- Raise the pip socket timeout and retry budget, and download through a py_upper-owned pip cache so repeated builds and CI runs reuse wheels instead of refetching them.
- Index the bundle search roots once and cache `LC_RPATH` lookups, turning the Qt-sized closure from a tree walk per dependency into a single pass.
- Add `[tool.appbuild.native].exclude` for optional native payloads whose dependencies cannot exist in the bundle, and make the unresolved-dependency error point at it.
- Drop `*.dSYM` debug bundles during third-party optimization and skip them in the native scanner.
- Derive a distribution's import roots from its own `RECORD` instead of scanning the surrounding site-packages.
- Add the platform extension directory (`DLLs` on Windows, `lib-dynload` on Unix) to the launcher's module search path.
- Normalise the launcher's executable path so relative invocation resolves the bundle root correctly.
- Accept a list of manylinux baselines, because PySide6 publishes `manylinux_2_34_x86_64` and `manylinux_2_39_aarch64` wheels.
- Make the local end-to-end test host-portable and run it on every CI platform instead of Linux only.

### Verification
- macOS arm64 host: `python tools/build.py --run` with `PySide6==6.11.0`, `pyserial==3.5`, `bleak==3.0.2`, `qasync==0.28.0` - build, package, static verification (415 native binaries), target-runtime import smoke, launcher smoke and application run all pass; `codesign --verify --deep --strict` accepts the packaged bundle.
- Full suite with `APPBUILD_E2E=1` on macOS arm64: 54 passed in 74s, including the hermetic local end-to-end build, third-party wheel install, application-owned native library closure and the lock/`--locked` round trip.
- The end-to-end gate caught three defects that unit tests could not: the missing platform extension directory, the site-packages-wide import scan and the lock round trip.

### Limitations
- Windows and Linux execution still relies on the CI matrix; this release was validated on macOS arm64 only.
- Cross-target dependency resolution keeps the host interpreter, so environment markers follow the host for targets that cannot be executed locally.
- `PySide6` payloads are large; the safe optimization profile does not prune Qt plugins that are present and resolvable.

## 0.17.0

### Problem
- The 0.16.x build chain accumulated fixes across PBS resolution, Cython, target extension naming, native dependency scanning, packaging permissions, verification, launcher symbol visibility, and third-party dependency handling without one end-to-end contract.
- Real builds could therefore pass unit tests and fail later during application launch.

### Root cause
- Target Python/ABI/platform information was duplicated across runtime, wheel, compiler, native, and verification code.
- Third-party wheel collection, staging, native dependency closure, and runtime smoke were only partially connected.
- Lock files were coupled to generated manifests instead of being an independent source of reproducible wheel inputs.

### Changes
- Introduce a unified target contract for runtime ABI, wheel platforms, extension suffixes, and target triples.
- Add a single PBS asset resolver used by both runtime and full SDK selection; automatic mode uses exact-version metadata and a single tagged release lookup.
- Add resilient HTTP retries and atomic `.part` downloads.
- Make third-party dependencies first-class inputs from `[project].dependencies`, resolving target-compatible wheels into staging.
- Add safe third-party/runtime optimization without modifying the source runtime cache; optional aggressive cleanup and native stripping are configurable.
- Separate Cython generation from Unix target extension compilation and ensure target headers are used without host Python include leakage.
- Treat application native libraries under `app/src` as package inputs and resolve their recursive native dependency closure.
- Make macOS package copying content-only and handle Mach-O identity vs dependency semantics correctly.
- Replace hardcoded verification of a `core` directory with project-layout-independent checks.
- Add target-runtime import smoke and launcher smoke before `--run`; smoke imports the entry module plus direct declared third-party imports so optional/lazy application modules are not treated as unconditional dependencies.
- Detect native binary format before choosing the parser, so Mach-O Python extensions ending in `.so` are handled as Mach-O rather than ELF.
- Make Linux RPATH rewriting opt-in instead of replacing third-party wheel RPATHs unconditionally.
- Make third-party import discovery work when `top_level.txt` is absent, and make Windows Python DLL system-dependency handling follow the configured target Python version.
- Make lock files preserve multiple target entries and make `--locked` independent of a pre-existing wheel manifest.
- Ignore `runtimes/` as a local runtime cache while keeping application native binaries trackable.

### Verification
- Local compatibility/unit suite: 43 passed, 1 skipped.
- Full local Linux end-to-end build/run: passed with a local target runtime, a transitive third-party wheel dependency, application-owned native libraries, launcher smoke, and application execution.
- Lock/locked round-trip: passed separately on the same end-to-end fixture.
- `compileall`, `py_upper doctor`, and `git diff --check` passed.
- Git history and release artifact integrity verified.

### Limitations
- The current development environment cannot perform real GitHub/PyPI network downloads reliably, so PBS network downloads and macOS/Windows CI execution are not claimed as locally executed. CI remains the authoritative cross-platform integration environment.

## 0.16.19

- Fix PBS automatic release resolution through a lightweight exact-version metadata index.
- Avoid the very large paginated GitHub Releases response when an exact PBS build mapping is available.
- Add HTTP retries for transient 408/425/429/5xx errors, including HTTP 504 gateway timeouts.
- Cache release API responses within a build so SDK/runtime resolution does not request the same release twice.

## 0.16.18

- Unify PBS asset matching across runtime selection, SDK selection, release detection, and diagnostics.
- Accept both `+` and `-` separators after the exact CPython patch version in PBS asset names.
- Normalize requested Python versions before asset matching.
- Add regression coverage preventing diagnostics from listing an available version that the selector cannot actually choose.

## 0.16.17

- Allow projects to configure only the exact target Python version when using PBS.
- Automatically select the newest PBS release containing both the matching `install_only_stripped` runtime and full SDK for the target triple.
- Fix the macOS runtime asset matcher so exact PBS filenames using `cpython-X.Y.Z+release-...` are recognized.
- Keep explicit `[tool.appbuild.pbs].release` support for pinned/reproducible builds.
- Record the resolved PBS release in the lock file and avoid requiring a network release lookup for `--locked` verification.

# py_upper Changelog

## 0.16.16 — Improve PBS Python-version diagnostics and ignore runtime caches

### Problem
- Selecting a target Python version that is not present in the configured PBS release produced a terse `No PBS ... asset` error with no indication of what versions were actually available.
- The downloaded `runtimes/` tree was a local build artifact but was not explicitly ignored by Git.

### Root cause
- PBS asset selectors only reported the requested version and target triple, without enumerating matching assets in the selected release.
- `.gitignore` did not contain the `runtimes/` directory, even though PBS runtime artifacts are machine-local and should not be committed.
- Global `*.dylib`, `*.so`, and `*.pyd` ignores also conflicted with the supported workflow where prebuilt native libraries under `app/src/` are application inputs.

### Changes
- Report the requested Python version, PBS release, target triple, and available exact Python versions when a PBS runtime or full SDK asset is missing.
- Best-effort search recent PBS releases and show a suggested exact-match release tag when one is discoverable; network lookup failure never hides the primary asset error.
- Keep the build exact: py_upper never silently substitutes another Python version.
- Add a dedicated `runtimes/` Git ignore entry.
- Stop globally ignoring native binary extensions so legitimate `app/src/` `.dylib`, `.so`, and `.pyd` inputs can be version-controlled; generated copies remain covered by `build/` and `dist/`.
- Add regression coverage for PBS runtime/SDK diagnostics and repository ignore rules.
- Bump the project version to 0.16.16.

### Verification
- Full local regression suite passes.
- `git diff --check` passes.

## 0.16.15 — Fix embedded CPython native-extension symbol resolution

### Problem
- A packaged macOS application could load the bundled CPython runtime but fail to import a Cython extension with `symbol not found in flat namespace '_PyArg_ValidateKeywordArguments'`.

### Root cause
- The launcher loaded bundled `libpython` with `RTLD_LOCAL`. Unix CPython extensions normally do not link directly to `libpython`, so an embedded interpreter loaded with local visibility cannot satisfy their Python C-API symbol references.

### Changes
- Load bundled `libpython` with `RTLD_GLOBAL` on Unix.
- Add a regression test preventing the launcher from reverting to `RTLD_LOCAL`.
- Bump the project version to 0.16.15.

### Verification
- Full local regression suite passes.
- Linux launcher compiles successfully.
- `git diff --check` passes.

## 0.16.14 — Use CPython-recognized extension suffixes

### Problem
- A packaged application could fail at startup with `ModuleNotFoundError: No module named 'main'` even though `main` had been Cythonized and copied into `site-packages`.

### Root cause
- Unix extensions were renamed to `.cp313-darwin.so` or `.cp313-x86_64-linux-gnu.so`. Those names do not match the target CPython importer's standard extension suffixes; the standard importer exposes `EXTENSION_SUFFIXES` as the authoritative list of recognized extension-module suffixes.

### Changes
- Derive target Unix extension filenames using CPython's `cpython-<major><minor>-...` ABI naming convention.
- Keep Windows `.cp<version>-<platform>.pyd` naming because that is the Windows CPython convention.
- Reuse the same target extension suffix rule in verification.
- Add regression coverage for target-specific extension suffixes.
- Bump the project version to 0.16.14.

### Verification
- Full local regression suite passed.
- `git diff --check` passed.

## 0.16.13 — Make verification project-layout agnostic

### Problem
- `tools/build.py --run` could finish packaging successfully but return `SystemExit: 1` because verification required an application package named `core`.
- Projects using `src/config`, `src/plugins`, or another valid source layout were therefore reported as `FAIL core`.

### Root cause
- `tools/appbuild/verify.py` hard-coded `stage/site-packages/core` as a mandatory package directory.
- The build system already derives actual application modules from `selected_sources()`, so the verification rule was inconsistent with the configurable source layout.

### Changes
- Replace the hard-coded `core` directory check with a generic `site-packages` staging check.
- Continue validating every actual Cython source through `selected_sources()`.
- Add a regression test for an application containing `src/config` without any `core` package.
- Bump the project version to 0.16.13.

### Verification
- Full local regression suite passed.
- `git diff --check` passed.

# v0.16.12

### Problem
- Applications with prebuilt native libraries under `app/src/` needed an explicit native-library packaging path, and macOS dylib identity paths were not normalized.
- A dylib's own `LC_ID_DYLIB` could also be mistaken for a dependency when parsing `otool -L` output.

### Root cause
- Source-tree copying was not explicitly native-aware and used a generic Python tree copier without regression coverage for `.dylib` payloads and symlinked native libraries.
- The Mach-O dependency parser treated the dylib's own install name as if it were another load dependency.
- macOS packaging rewrote dependency load commands but did not normalize bundled dylib `LC_ID_DYLIB` values.

### Changes
- Preserve native libraries and symlinks from `app/src/` into staged `site-packages` using the metadata-safe content copier.
- Keep native files in the same recursive native dependency graph as Cython extensions and bundled runtime libraries.
- Exclude Mach-O `LC_ID_DYLIB` from dependency edges returned by `otool -L`.
- Normalize bundled macOS dylib IDs to `@loader_path/<filename>`.
- Continue rewriting actual resolved dylib dependencies to `@loader_path`-relative paths.
- Document the supported `src` native-library workflow and add regression coverage.
- Bump the project version to 0.16.12.

### Verification
- Full local regression suite passed.
- `py_upper doctor --target linux-x86_64` passed.
- `git diff --check` passed.

# v0.16.11

### Problem
- macOS native dependency bundling could report valid PBS Tcl/Thread/Itcl libraries as unresolved.

### Root cause
- Native dependency resolution only checked the top level of each search root and did not emulate macOS `@rpath` entries. PBS places Tcl/Thread/Itcl dylibs below `runtime/lib`, so names such as `libtcl9thread3.0.6.dylib` were not found. The previous rewrite step also ignored dependencies that already used `@rpath`.

### Changes
- Recursively resolve native libraries by basename while preserving search-root priority.
- Parse Mach-O `LC_RPATH` entries and use them for `@rpath` resolution.
- Rewrite resolved macOS native dependencies to `@loader_path`-relative paths, including existing `@rpath` references.
- Copy externally resolved native dependencies by content only.
- Add regressions for nested Tcl-style dylibs and `@rpath` resolution.
- Bump the project version to 0.16.11.

### Verification
- Full local regression suite passed.
- `py_upper doctor --target linux-x86_64` passed.
- `git diff --check` passed.

# v0.16.10

### Problem
- macOS packaging could still fail while copying an ordinary read-only PBS runtime file, with `PermissionError: [Errno 1] Operation not permitted` from `os.chmod()`.

### Root cause
- The v0.16.9 custom copier stopped `copytree()`/`copy2()` metadata replay but still applied the full source POSIX mode to every copied file. A source mode such as `0444` caused the build to attempt a restrictive `chmod()` on the new file, which can be rejected by macOS in the app-bundle destination.

### Changes
- Make package-tree copies content-only; do not replay source POSIX modes or other filesystem metadata.
- Preserve executable status only for the launcher through an explicit platform packaging step.
- Keep runtime/native library copying independent of source executable/read-only modes.
- Add regressions for read-only runtime files, symlinks, and launcher executable mode.
- Bump the project version to 0.16.10.

### Verification
- Full local regression suite passed.
- `git diff --check` passed.

# v0.16.9

### Problem
- macOS packaging could fail while copying the PBS runtime into `Contents/Resources/runtime` with `shutil.Error` / `Errno 1: Operation not permitted`.
- The failure affected ordinary Python runtime files and vendored packages, including `pip/_vendor/urllib3`, even though the source files were readable.

### Root cause
- `shutil.copytree()` uses metadata-preserving file copies by default and also applies directory metadata. On macOS, reproducing source filesystem flags/metadata can be rejected with `EPERM` inside the destination app bundle.

### Changes
- Replace package-time `shutil.copytree()` calls with a controlled recursive copier.
- Copy file contents and POSIX mode only; do not clone ACLs, extended attributes, timestamps, or filesystem flags.
- Preserve symlink targets so runtime and package links continue to work.
- Use the safe copier for the bundled runtime, compiled site-packages, app resources, and launcher.
- Add a regression test that simulates `copystat()` returning `EPERM`.
- Bump the project version to 0.16.9.

### Verification
- 21 local tests passed.
- `git diff --check` passed.

# v0.16.8

### Problem
- Every build from a development Python without Cython could trigger a `ModuleNotFoundError: No module named 'Cython'` under VS Code/debugpy before the bootstrap logic recovered.
- The v0.16.7 bootstrap path also used an unconditional `pip --upgrade`, which could reinstall Cython on every build instead of reusing the project cache.

### Root cause
- The Cython availability probe executed `import Cython` in a child Python process. A debugger can pause on that expected exception even though the parent process captures the non-zero exit status.
- Cache probing did not distinguish an already-populated supported Cython cache from a missing dependency before invoking pip.

### Changes
- Probe the installed Cython distribution through `importlib.metadata` without importing the `Cython` package.
- Reuse a py_upper-owned Cython cache when a supported 3.1.x distribution is already present.
- Remove the unconditional pip `--upgrade` flag from the bootstrap path.
- Keep the developer Python environment untouched.
- Add regression coverage for cache reuse and non-reinstall behavior.

### Verification
- 20 local tests passed.
- `py_upper doctor` passed for linux-x86_64.
- `git diff --check` passed.

# v0.16.7

### Problem
- The packaged macOS application still copied application `.py` sources into `Contents/Resources/site-packages` for modules outside the narrow Cython include list, while `main.py` remained a Python entry module. Generated `.c` files could also pollute `app/src`.

### Root cause
- The source selector explicitly skipped `main.py` and only selected `core.*`, `services.*`, and `models.*`; `utils` was therefore copied as source. The staging step copied the entire source tree before removing only selected modules.

### Changes
- Compile every application `.py` module by default, including `main.py` and `utils.paths`; only package `__init__.py` markers remain as Python files.
- Remove the default Cython exclusion list.
- Generate C files under `build/cython` instead of writing them into `app/src`.
- Exclude `__pycache__`, `.pyc`, `.pyo`, and generated C/C++ files from staging.
- Add regression tests for module selection, clean C generation, and source removal.

### Verification
- Local regression suite passes.
- `git diff --check` passes.

# v0.16.6

- Fixed Mach-O byte-order detection for macOS native dependency inspection. The previous parser reversed the arm64 CPU type and reported `0x0c000001`, rejecting valid Apple Silicon dylibs such as `libtcl9.0.dylib`. Universal Mach-O binaries are now checked for the requested architecture instead of being accepted unconditionally.

## 0.16.5

### Fixed

- Fix fresh development environments failing at the Cython step with `No module named cython`.
- Automatically bootstrap the supported Cython 3.1.x build dependency into a py_upper-owned cache instead of requiring a manual install into the developer Python.
- Keep the Cython cache isolated from the user's selected development environment and reuse it on subsequent builds.

### Verification

- 15 local tests passed.
- Cython bootstrap regression test covers the missing-dependency path.
- The v0.16.4 macOS relative-path/`--force` Cython fix remains covered by regression tests.

## 0.16.4

### Fixed

- Fix Cython source translation failing on macOS when an absolute source/output path did not materialize the requested `.c` file.
- Run Cython from the source directory with relative paths and `--force`, then validate the generated artifact with actionable diagnostics.

### Verification

- Local regression tests pass.
- `git diff --check` passes.

## v0.16.3

### Problem
- The v0.16.2 PBS runtime resolver called `user_agent()` without importing it, so a normal PBS-backed build failed with `NameError` before downloading the runtime.

### Changes
- Import `user_agent` explicitly in `tools/appbuild/runtime.py`.
- Add a regression test covering the runtime module's User-Agent dependency.
- Keep the v0.16.2 Python 3.8+ compatibility changes unchanged.

### Verification
- 12 tests passed locally.
- `python tools/build.py --doctor --target linux-x86_64` passed.

# py_upper Changelog

## 0.16.2 — Build Tool Python 3.8+ compatibility

### Problem
- Python 3.10 could not start `tools/build.py` because the build tool imported `tomllib`, which was added to the Python standard library in 3.11.
- Build-tool type annotations needed to remain importable on Python 3.8.
- The boundary between the Build Tool Python and the bundled Target Python needed to be explicit for legacy-runtime work.

### Changes
- Add `tools/appbuild/compat.py` with a vendored Tomli fallback for Python 3.8–3.10.
- Keep Python 3.11+ on standard-library `tomllib`.
- Normalize build-tool modules around postponed annotations.
- Declare Python 3.8 as the minimum Build Tool Python and provide a clear diagnostic below it.
- Add compatibility tests and documentation.
- Keep Target Runtime selection independent from Build Tool Python.

### Verification
- Python 3.13: 12 tests passed.
- TOML fallback path exercised by simulating an unavailable `tomllib`.
- `tools/build.py --doctor --target linux-x86_64` passed locally.
- Python 3.10 is included in the CI compatibility matrix for direct validation.

## 0.16.1 — Project identity and source layout refactor
- Rename project identity to `py_upper`.
- Flatten `app/src/myapp/` to `app/src/`.
- Make `app/src/main.py` the direct development entrypoint.
- Rename internal tooling namespace to `tools/appbuild` and native launcher implementation to PyUpper.
- Add `[tool.appbuild.app]` for independently configurable packaged App name and bundle identifier.
- Make packaging, verification, native dependency scanning and release manifests consume the configured App name.

## 0.16.0
- Add release manifest with target, version, file size and SHA-256.
- Centralize project version usage.
- Add Windows ARM64 CI coverage and artifact aggregation.

## 0.15.0
- Add native multi-platform integration CI and validate the complete build/package/run chain.

## 0.14.0
- Consolidate runtime, SDK, wheel and native dependency packaging.

## 0.13.0
- Stabilize the seven-target matrix and improve target ABI/native dependency handling.

## 0.12.0
- Introduce runtime manifests and locked-build validation.

## 0.11.0
- Introduce PBS/local runtime providers and separate development Python from target Python.

## 0.10.0
- Strengthen reproducible locks, target wheels and ABI-aware native extensions.

## 0.9.6
- Stabilize the Cython/SDK/launcher/runtime/package chain and signing foundations.

## 0.9.5
- Add reproducible runtime/wheel inputs and release workflow foundations.

## 0.9.4
- Separate runtime, SDK, application build and packaging responsibilities.

## 0.9.3
- Establish the first cross-platform launcher/runtime packaging pipeline.

## 0.9.2
- Introduce the unified build entrypoint and early target configuration.

## 0.9.1
- Establish the initial application, launcher, runtime and tooling architecture.
