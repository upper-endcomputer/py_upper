# py_upper

面向 Windows、macOS、Linux 的独立 Python 应用构建与交付工具。成品自带 CPython，用户无需安装 Python。版本以应用配置为准。

构建链路：应用源码与配置 → 目标 runtime/SDK/wheels → Cython 与 native 编译 → 候选包组装与裁剪 → 静态检查、目标 import、launcher smoke → 发布到 `dist/`。

## 快速开始

源码开发和构建宿主支持 Python 3.10+，打包目标要求 Python 3.11+。主 CI 验证宿主 3.10 至 3.13，目标 runtime 为 3.13.5。构建需要目标平台的 C/C++ 编译工具。首次使用时安装开发依赖，已有本机配置时跳过复制步骤。

```bash
python -m pip install -r tools/requirements.txt
python -c "import shutil; shutil.copyfile('app/pyproject.toml.example', 'app/pyproject.toml')"
python tools/build.py --doctor
```

模板的 `[project].dependencies` 为空。运行空白窗口模板时，先在本地配置中声明适合目标 Python 和平台的 `PySide6`。模板只包含通用 MVVM、Qt 适配与生命周期能力；业务模型、服务和界面由应用自行添加。异步入口按需声明 `qasync`。

```bash
python tools/build.py
python tools/build.py --run
# 接入自己的应用：目录含 pyproject.toml、src/ 与可选资源
python tools/build.py --app /path/to/app
```

构建器安装目标 wheel；源码开发环境的依赖需另行安装。改应用名或需要清理重建时，依次执行 `python tools/build.py --clean` 和 `python tools/build.py`；clean 本身不构建，也不删除 `dist/`。

中间产物按应用绝对路径摘要、Python 版本和目标隔离在构建根内；构建根统一使用 `BUILDER_BUILD_ROOT`，默认 `${TMPDIR:-/tmp}/py_upper-build`；相对路径以仓库根解析，绝对路径原样使用。例如 `BUILDER_BUILD_ROOT=/persistent/py_upper-cache python tools/build.py --run`。`--clean` 只删除构建器初始化并标记的目录。已有无标记缓存可继续构建，需要重置时先移开旧缓存。构建器拒绝系统根、仓库根/祖先、用户主目录及 dist 发布树。`dist/Upper/` 和 `dist/releases/<target>/` 仍在仓库内。多工作区默认共享缓存根，会互斥运行，需要并行时指定不同根。

`/tmp` 是易失缓存：宿主重启或容器重建可能清空；普通容器 restart 是否保留取决于存储配置，不能依赖它持久化。需要跨重启复用时把 `BUILDER_BUILD_ROOT` 指向持久目录或挂载卷。跨文件系统发布使用复制后删除，不能保证断电原子性。

在 VS Code 里：命令面板 → `Tasks: Run Task` → `builder: build`（先用 `builder: doctor` 查环境）。任务与 F5 配置都使用当前选中的解释器；`builder: packaged app` 会挂调试器并带 `--run`，发布后先释放工作区锁，再启动 GUI。

## 输出与平台

成品位于 `dist/`：Windows/Linux 是应用目录，macOS 是 `.app`。分发整个成品，不单独复制 launcher。应用配置决定产品名、版本、依赖和入口；构建器提交与配置摘要另记在 `build-info.json`。

| 平台 | 构建目标 | CI 配置的 GUI 检查（不代表本次已运行） |
| --- | --- | --- |
| Windows | x86、x64、ARM64 | x64/ARM64 headless；x86 无 GUI run |
| macOS | Intel、ARM64 | headless readiness |
| Linux | x86_64、ARM64 | x86_64 headless；ARM64 integration 不带 --run，但发行 job 解包 TGZ/DEB 后执行 offscreen GUI |

CI 的构建与 headless 检查不代替正式签名、公证、真实桌面或安装升级验收。应用源码默认 Cython 化；第三方 wheel 保持原形。egg 增加直接读取成本，不承担密钥保管或授权安全职责。

## 开发与验证

```bash
python -m pytest tests -q
python tools/check_comments.py
python tools/build.py --verify
# 需要本机编译器，显式启用真实构建 E2E
# Linux/macOS:
BUILDER_E2E=1 python -m pytest tests/tools/test_e2e_local.py -q
```

测试布局、独立应用门禁和 CI 职责见[测试与 CI](docs/TEST_LAYOUT.md)。应用只维护 `app/`，不得导入构建器；配置使用 `[tool.builder]`，环境变量使用 `BUILDER_*`。

## 加解密、签名与发布边界

默认 `[tool.builder.egg].enabled = true`：`egg.pack_egg()` 将应用代码打成 `bundle/builder.dat`，使用 SHAKE-256 密钥流 XOR 和认证标签；launcher 的 C++ reader 先验标签再解密，把已认证 payload 交给 Python loader。默认使用 extract 私有明文缓存；Windows memory 后端需显式选择，编译或加载失败直接报错。缓存复用默认校验成员 SHA-256。归档只接受 MAGIC2；`--no-egg` 可关闭归档封装。

密钥可由 `[tool.builder.egg].key_hex` 或 `--egg-key` 指定，至少 16 字节且须为完整的十六进制字节对。密钥以可还原掩码嵌入 launcher，构建 staging 的 `egg.json` 也记录实际密钥。它不能保管业务秘密；应用层没有 keyring、DPAPI、Keychain 或 safeStorage 凭据存储服务。详见[加密 egg 契约](docs/CONFIGURATION_REFERENCE.md#加密-egg默认开启)。

`--release` 调用独立发布链：Windows 需要 `signtool` 和 `BUILDER_SIGN_CERT`；macOS 需要签名 identity，可选公证 profile；Linux 生成安装归档及 SHA256 清单，没有内置发行版包签名。签名测试使用 mock，不能代替真实证书验收。

```bash
# Linux 原生宿主；省略 --target 时使用宿主目标
python tools/build.py --release --linux-format TGZ --linux-format DEB
```

TGZ/DEB 位于 `dist/releases/<target>/`。TGZ 解压后从 `opt/<应用名>/` 运行；DEB/RPM 的安装、卸载与升级须在对应发行版验证。本仓库不生成 Windows MSI 或 macOS DMG/PKG。工具要求及安装树见[发布契约](docs/RELEASE_AND_ASYNC.md)。

## 文档入口

- [开发与排错](docs/DEVELOPMENT_GUIDE.md)
- [Git 使用规范 V1.0](docs/GIT_GUIDELINES.md)（分支、提交、评审与发布）
- [配置参考](docs/CONFIGURATION_REFERENCE.md)
- [架构与应用边界](docs/ARCHITECTURE.md)
- [发布与异步生命周期](docs/RELEASE_AND_ASYNC.md)
- [测试与 CI](docs/TEST_LAYOUT.md)
- [中文注释规范](docs/COMMENTING_GUIDE.md)与[维护索引](docs/FILE_MAINTENANCE_INDEX.md)
- [第三方许可](THIRD_PARTY_NOTICES.md)
