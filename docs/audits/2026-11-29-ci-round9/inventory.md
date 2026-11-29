# 全仓候选与分类进度

未审核项不是外部事实；候选不能当成已确认限制总数。

|文件:行|原值|作用候选|分类|依据/状态|
|---|---|---|---|---|
|.github/workflows/validate.yml:2|# 支持决定：固定 Cython 依赖使宿主实测起点仍为3.8；3.7不在支持范围。|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:10|    branches: [develop]|CI/选择策略|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:11|    tags: ['v*']|CI/选择策略|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:13|    branches: [develop]|CI/选择策略|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:18|# 同一分支/PR 串行保留旧运行；最多100个pending，超过后仍受平台队列上限约束。|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:19|concurrency:|CI/选择策略|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:22|  queue: max|数值边界/超时|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:30|  PYTHON_STABLE: &python-stable '3.15.2'|版本/依赖|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:36|    timeout-minutes: 360|CI/选择策略|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|.github/workflows/validate.yml:43|          fetch-depth: 0|CI/选择策略|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:56|          full = os.environ['EVENT'] in ('schedule', 'workflow_dispatch') or os.environ['REF'].startswith('refs/tags/')|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:73|    timeout-minutes: 360|CI/选择策略|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|.github/workflows/validate.yml:74|    name: Build Tool Python ${{ matrix.python-version }}|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:76|      fail-fast: false|CI/选择策略|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:77|      matrix:|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:78|        python-version: ['3.8', '3.9', '3.10', '3.11', '3.12', '3.13', '3.14', *python-stable]|版本/依赖|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:86|          python-version: ${{ matrix.python-version }}|版本/依赖,CI/选择策略|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:92|        if: matrix.python-version == env.PYTHON_STABLE|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:105|          # >= 3.12 no longer ships setuptools with the interpreter, so it has|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:107|          python -m pip install -U 'pip<25.1' 'setuptools' 'pytest<8' wheel 'Cython>=3.1,<3.3'|版本/依赖,数值边界/超时|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:113|        if: always()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:116|          name: python-tests-${{ matrix.python-version }}|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:122|          retention-days: 90|CI/选择策略|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:125|    needs: scope|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:126|    if: needs.scope.outputs.full == 'true'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:127|    timeout-minutes: 360|CI/选择策略|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|.github/workflows/validate.yml:129|      fail-fast: false|CI/选择策略|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:130|      matrix:|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:131|        include:|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:144|            dependencies: '["pyserial==3.5"]'|版本/依赖|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:156|            # PySide6 6.12 has no cp38 wheel, and this job needs a real GUI|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:158|            dependencies: '["PySide2==5.15.2.1"]'|版本/依赖|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:171|    runs-on: ${{ matrix.os }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:179|          python-version: ${{ env.PYTHON_STABLE }}|版本/依赖|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:185|      # dependency set that application needs; the other jobs only need the file|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:193|          # The application's own dependency set, unless the matrix entry|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:195|          BUILDER_CI_DEPENDENCIES: ${{ matrix.dependencies \|\| '["PySide6==6.12.0", "pyserial==3.5", "bleak==3.0.2", "qasync==0.28.0"]' }}|版本/依赖,CI/选择策略|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:198|          BUILDER_CI_RUNTIME_PYTHON: ${{ matrix.runtime-python \|\| env.PYTHON_STABLE }}|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:235|          key: py-upper-v0.17.9-${{ runner.os }}-${{ runner.arch }}-${{ matrix.target }}-${{ hashFiles('app/pyproject.toml', 'app/pyproject.toml.example') }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:238|        run: python -m pip install -U pip setuptools wheel 'Cython>=3.1,<3.3' pytest|版本/依赖,数值边界/超时|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:241|        if: runner.os == 'Linux'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:245|          # stdlib libraries and relocates their search paths with patchelf.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:252|        if: runner.os == 'macOS'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:260|        if: matrix.os != 'windows-2025' \|\| (matrix.target == 'windows-x86_64' && !matrix.runtime-python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:264|        if: matrix.os != 'windows-2025' \|\| (matrix.target == 'windows-x86_64' && !matrix.runtime-python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:268|        if: matrix.os == 'windows-2025' && (matrix.target == 'windows-x86' \|\| matrix.runtime-python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:272|        if: failure()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:290|        if: matrix.os != 'windows-2025' \|\| (matrix.target == 'windows-x86_64' && !matrix.runtime-python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:296|        if: matrix.os != 'windows-2025' \|\| (matrix.target == 'windows-x86_64' && !matrix.runtime-python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:297|        run: python tools/build.py --doctor --target ${{ matrix.target }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:301|        if: matrix.target != 'linux-arm64'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:306|          BUILDER_CI_TARGET: ${{ matrix.target }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:307|          BUILDER_CI_APP_RUN: ${{ matrix.run }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:334|        if: matrix.target == 'linux-arm64'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:343|          command = [sys.executable, "tools/build.py", "--release", "--target", "${{ matrix.target }}", "--linux-format", "TGZ", "--linux-format", "DEB"]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:356|        if: matrix.target == 'linux-arm64'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:362|        run: python tools/ci_release.py ${{ matrix.target }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:365|        if: matrix.target == 'linux-arm64'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:370|          name: release-tgz-${{ matrix.target }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:373|          retention-days: 90|CI/选择策略|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:376|        if: matrix.target == 'linux-arm64'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:381|          name: release-deb-${{ matrix.target }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:384|          retention-days: 90|CI/选择策略|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:389|          name: ${{ matrix.artifact \|\| format('py-upper-{0}', matrix.target) }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:396|          retention-days: 90|CI/选择策略|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:400|        if: matrix.target != 'windows-x86' && !matrix.runtime-python|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:401|        run: python tools/ci_gui_dependencies.py ${{ matrix.target }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:404|        if: always()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:407|          name: native-tests-${{ matrix.artifact \|\| matrix.target }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:413|          retention-days: 90|CI/选择策略|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:416|    timeout-minutes: 360|CI/选择策略|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|.github/workflows/validate.yml:417|    needs: native-integration|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:426|          python-version: ${{ env.PYTHON_STABLE }}|版本/依赖|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:466|          assert len(list(release.glob('*.tar.gz'))) == 1, 'missing TGZ release'|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:467|          assert len(list(release.glob('*.deb'))) == 1, 'missing DEB release'|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:469|          actual_names = {p.name for p in release.glob('*.tar.gz')} \| {p.name for p in release.glob('*.deb')}|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:483|              for path in sorted(p for p in dist.rglob('*') if p.is_file()):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:510|          retention-days: 90|CI/选择策略|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:514|    if: always()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:515|    needs: [scope, build-tool-compat, native-integration, aggregate-artifacts]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.github/workflows/validate.yml:517|    timeout-minutes: 360|CI/选择策略|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|.github/workflows/validate.yml:522|          RESULTS: ${{ toJSON(needs) }}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.vscode/settings.json:20|    "files.exclude": {|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|.vscode/settings.json:26|    "search.exclude": {|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:43|- 修复 Python 3.8 wheel 标签、PBS SDK include 目录识别、Windows 内存模块卸载链表及导出序号边界；无名称导出表仍支持按序号解析。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:225|- Real network resolution for 3.8.10 selects tag 20210506 with `metadata-full` on windows-x86_64, macos-x86_64 and linux-x86_64; the Windows SDK downloads, matches the metadata SHA256 and yields `install/python.exe` and `install/include/Python.h`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:234|- The Windows packaging matrix only built with Python 3.13.5. Python 3.8-3.12 embeddable runtimes carry `_msi.pyd` and therefore exercise a native-closure path that 3.13 never sees; the 0.17.29 `msi.dll`/`Cabinet.dll` regression escaped CI for exactly that reason.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:237|- `.github/workflows/validate.yml` adds a second `windows-x86_64` matrix entry pinned to runtime Python 3.8.10 and installs `PySide2==5.15.2.1` (PySide6 has no cp38 wheel) so the job builds and runs a real GUI package.|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:238|- The generated configuration now honours `APPBUILD_CI_RUNTIME_PYTHON`; matrix entries without an override keep the template's 3.13.5.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:240|- `app/tests/test_build_tool_compat.py` pins the new matrix entry and configuration hook.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:244|- Workflow YAML parses; the matrix expands to eight native entries (seven release targets plus the 3.8 compatibility build); the generation script produces `python = "3.8.10"` and `dependencies = ["PySide2==5.15.2.1"]`.|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:245|- The same runtime/dependency combination completed `[1/6]` through `[6/6]` locally in 0.17.29 and passed the packaged headless launch. The new GitHub Actions job itself needs a push/PR run to confirm runner-level execution.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:248|- CI gains one Windows job and therefore takes longer, by design. A regression that only exists on Python 3.8-3.12 Windows packaging can no longer pass a 3.13-only matrix.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:281|- `.github/workflows/validate.yml` selects the supported `macos-15` ARM64 runner. All seven targets, test stages and headless launch checks remain in the matrix.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:298|- Closure discovery indexed only package files and explicit paths, omitting the host loader cache. Copied libraries and their callers also needed relative loader search paths.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:301|- Linux Qt closure follow-up: native builds collect missing non-system libraries from `ldconfig`, reject foreign architectures and CPU-specific hwcaps variants, and recursively bundle their dependencies. Only newly copied libraries and their callers receive required relative search paths; existing RPATH/RUNPATH entries and inheritance are preserved. Cross builds and package verification never resolve dependencies from the host cache.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:316|- Isolated PyConfig preinitialization retained ASCII filesystem encoding before paths were decoded. The Linux fixture used the host platform separator in RPATHs.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:319|- Relocation CI follow-up: isolated CPython is preinitialized in UTF-8 mode before setting paths, so Linux can import its stdlib from Unicode install directories under the C locale. Relocation tests explicitly set `LC_ALL=C` and `PYTHONUTF8=0`; the Linux fixture uses POSIX RPATH separators when its unit tests run on Windows.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:326|- Unicode installation paths no longer depend on the user locale. Isolation and read-only installation behavior remain unchanged.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:346|- `launcher/src/PyUpper.cpp` derives all paths from the OS-reported executable, reads Windows environment paths through Unicode APIs, and leaves installed runtime files untouched.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:349|- `tools/appbuild/egg.py` keeps versioned and suffixless application native inputs visible to closure. `verify.py` inspects native entries inside the egg; unsupported custom links fail with a `--no-egg` remedy because cached extensions cannot rely on paths relative to site-packages.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:351|- `test_launcher_deployment.py`, `test_native_deployment.py`, `test_trim.py`, `test_verify.py` and `test_e2e_local.py` cover the failures and relocation with a new user cache, Unicode paths, an unrelated cwd, a hidden source checkout, a renamed executable and an unchanged installed bundle. POSIX also exercises read-only installation directories.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:372|- Every Windows CI job (`windows-2025` x86_64, `windows-2025` x86 and `windows-11-arm` arm64) failed in `Local end-to-end build with third-party wheel`. macOS, Linux and the Python-matrix build jobs passed.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:394|- The failure was in application code, not in the merged-bundle import path: `ModuleNotFoundError` was gone, but `utils.paths.app_name()` raised `IndexError: 2`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:397|- A merged Cython bundle is registered as a built-in module, so CPython reports its spec origin, `built-in`, as `__file__`. `utils/paths.py` counted `Path(__file__).resolve().parents[2]`, which is not a source path and has no third parent. macOS never reached it because the launcher export was visible and the early return won.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:404|- `app/src/utils/paths.py` adds `_module_file()` and `_project_root()`: parent directories are counted only when `__file__` names a real file. `app_name()` and `_declared_app_name()` fall back to the compiled default when there is no source tree, and `resource_root()` falls back to the executable directory.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:449|- `launcher/src/PyUpper.cpp` publishes the extracted bundles into a content-addressed cache (`~/Library/Caches/py_upper/eggs/merged-<32hex>/` on macOS, `%LOCALAPPDATA%/py_upper/cache/eggs/` on Windows, `$XDG_CACHE_HOME/py_upper/eggs/` or `~/.cache/py_upper/eggs/` elsewhere), using a staging directory, a `.complete` marker and an atomic rename. `load_module_bundles()` runs before `Py_InitializeFromConfig`, `dlopen`s each bundle and calls `py_upper_register_modules()`; `RuntimeGuard` unloads the bundles in reverse order before libpython.|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:477|- `tools/appbuild/application_build.py` now compiles `__init__.py` files. `module_name()` strips the marker for include/exclude matching, `extension_name()` keeps `pkg.__init__` for setuptools, and `windows_setup_script()` uses the latter. `app/tests/test_build_tool_compat.py` asserts both names and the presence of the marker.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:480|- `tools/appbuild/vendor/memimporter/_memimporter.c` keeps the package context on Python < 3.13 and registers single-phase modules directly in `sys.modules` on 3.13+. `do_import()` returns the module object instead of re-importing it by name, and multi-phase initialization always checks `PyModule_ExecDef`.|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:485|1. `python -m pytest app/tests -q`: 276 passed, 5 skipped. The new cases include the egg cache behavior and the package-marker assertions.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:494|- Both shipped bundles still carried readable Python source for third-party packages. On Windows, `PySide6` kept `scripts/`, `support/`, `doc/`, `docs/` and `lib/`; `shiboken6` kept the same trees plus `include/`. These are deployment tooling shipped inside the importable package, not runtime code.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:495|- The global trim rules only named Qt `examples/` and `include/`, so every preset kept the tooling directories.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:501|- Global rules now remove `PySide*/scripts\|support\|doc\|docs\|lib` and `shiboken*/scripts\|support\|doc\|docs\|lib\|include`. `PySide6/Qt/lib` is deliberately not matched.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:516|- 0.17.17 still produced a ~90 MB `dist/Upper`: 71.9 MB of it was `site-packages` and 67.5 MB of that was PySide2. The Qt payload carried files a desktop build can never use -- `opengl32sw.dll` (~20 MB), every Qt translation, platform plugins for the other two operating systems, unused image formats, `docs`/`scripts`/`support`, import `.lib` files and the extra MSVC runtimes shiboken2 needs only for its tooling.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:517|- `[tool.appbuild.optimize]` exposed only `qt = "imports"`. There was no way to say which locales, image formats or platform plugins the application needs, and the translation filter matched a single coarse prefix.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:532|- `tools/appbuild/trim.py` now applies global rules before presets and project configuration: `**/*.dist-info`, `**/*.egg-info`, `**/*.pyi`, Qt `examples`/`include`, and runtime `idlelib`/`test`/`tests`/`include`/`pkgconfig`. The tracked template only lists project-specific cuts; Tk/Tcl stays opt-in because an application may use it. `release` is kept as a compatibility alias, and `site_packages_keep` / `runtime_keep` still win over every global rule.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:537|1. `python -m pytest app/tests -q`: 272 passed, 5 skipped (0.17.17: 256 passed, 7 skipped). New cases cover docs/`.lib`/MSVC removal, platform allowlists, image-format allowlists together with the SVG engine, locale matching (`zh_CN`, `zh`, `de`), disabling software OpenGL, rejected values, the global trim rules (metadata/stubs/examples/include, keep override, release alias), and the egg default/`--no-egg` override.|CI/选择策略,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:539|3. `dist/Upper` drops from 90.0 MB to 58.85 MB (-34.6%). `site-packages` 71.91 -> 40.73 MB, PySide2 67.5 -> 39.21 MB, shiboken2 4.22 -> 1.34 MB; `runtime` (15.3 MB) is unchanged. The bundle keeps only `Qt5Core/Gui/Widgets/Network/Qml`, `qwindows`/`qoffscreen`, `qico`/`qgif`/`qjpeg`, `qwindowsvistastyle`, `qtuiotouchplugin` and `qt_zh_CN.qm`.|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:541|5. macOS arm64 rebuild with the current defaults: `codesign --verify --deep --strict dist/Upper.app` exits 0; the headless launcher prints `GUI OK offscreen` and exits 0. `dist/Upper.app` is 74 MB (`site-packages` 44 MB, `runtime` 29 MB); `dist-info`/`egg-info`/`.pyi`/Qt `examples`/`include` counts are all 0.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:543|7. Limits: `qt_software_opengl = false` removes the software OpenGL fallback, so a machine without a usable GL driver may fail to start; the locale and image-format allowlists drop every translation/format not listed. `runtime` is still 15.3 MB and is not trimmed here.|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:591|4. Limits: `_memimporter` is Windows-only and needs Zig; `auto` falls back to `extract` there when Zig is missing. On macOS the `extract` backend writes unsigned `.so` files to a temporary directory, which a hardened-runtime app may refuse to load without `com.apple.security.cs.disable-library-validation`. POSIX hosts were not full-built on this Windows machine; the archive, key handling, member lookup and all backends are covered by unit tests.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:597|- `qt_prune._qt_layout()` recognised only a `Qt` payload directory. A PyQt POSIX tree was therefore treated as the flat Windows layout: `plugins`, `qml`, `translations` and `metatypes` were looked up in the package root, where they do not exist, and `prune()` left the payload in place. The same hard-coded `pyside / "Qt"` in `prune()` decided where `examples`, `include` and `resources` were removed from.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:604|- `PRESETS["minimal"]` now uses layout-independent patterns: `PySide*/**/examples`, `PySide*/**/include`, `PyQt*/**/examples`, `PyQt*/**/include`, `PySide*/**/opengl32sw.dll`, `PyQt*/**/opengl32sw.dll`, and `PySide*/**/` or `PyQt*/**/` prefixes for `plugins/platforms/*qdirect2d*`, `plugins/platforms/*qminimal*`, `translations/*.qm`, `plugins/imageformats/*qwebp*` and `plugins/imageformats/*qtiff*`. `**/` matches zero or more directories, so one rule covers the Windows flat layout, `PySide6/Qt`, `PyQt5/Qt5` and `PyQt6/Qt6`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:605|- The tracked `[tool.appbuild.trim]` defaults in both project files now use the same layout-independent form: `PySide*/**/examples`, `PySide*/**/include`, `PyQt*/**/examples` and `PyQt*/**/include`, so the `safe` preset also prunes PySide6 POSIX and PyQt trees instead of relying on `qt_prune` to catch them.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:612|2. The new tests cover Windows flat PySide2, macOS/Linux `PySide6/Qt`, `PyQt5/Qt5` and `PyQt6/Qt6`; the prune test confirms the PyQt6 payload root is used for `examples`, `include`, translations and the reachability sweep.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:614|4. Limit: macOS/Linux full builds were not run on this Windows host; the layouts are covered by unit tests, and each POSIX host still needs one `[1/6]`...`[6/6]` build.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:623|- `TrimPolicy.from_config(config, preset=None)` expands a named `PRESETS` bundle. `safe` is empty (only explicit config patterns run); `minimal` adds `**/*.pyi`, PySide2/PySide6 `examples`/`include`, `*/opengl32sw.dll`, `*/plugins/platforms/*qdirect2d*`, `*/plugins/platforms/*qminimal*`, `*/translations/*.qm`, `*/plugins/imageformats/*qwebp*`, `*/plugins/imageformats/*qtiff*`, plus runtime `**/idlelib`, `**/tkinter`, `**/tcl`, `**/tests`, `**/test`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:640|- Qt pruning also left `PySide*/examples`, `PySide*/include`, the WebEngine `resources` directory when `QtWebEngineCore` was unused, and the `qwebgl` platform plugin, which drags QtQuick/QtQml and their libraries into the bundle.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:653|- `qt_prune.prune()` drops `examples` and `include` beside the binding/Qt root, drops `resources` when `QtWebEngineCore` is not kept, and drops `qwebgl` while retaining `qoffscreen` and the rest of the platform category.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:654|- Both `app/pyproject.toml` and the tracked template declare the safe defaults (`**/*.pyi`, PySide2/PySide6 examples and include, `**/idlelib`, `**/tkinter`, `**/tcl`, `**/tests`, `**/test`), document `*_keep`, and move the project version to 0.17.13.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:661|3. In the packaged payload `PySide2/examples`, `PySide2/include`, `PySide2/resources` and `plugins/platforms/qwebgl.dll` are absent, while `plugins/platforms/qoffscreen.dll` remains; the launcher smoke and target runtime smoke both pass.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:681|- PySide ships each tool it does not import twice, once bare and once under a binding-prefixed name: `lupdate.exe` beside `pyside2-lupdate.exe`. The prefixed copy is a full build of the same tool, and it links the Qt modules that tool needs (`lupdate` reads `Qt5Xml`) rather than the ones the application imports, so the reachability sweep removed those libraries while leaving the only executable that referenced them.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:686|- `qt_prune._runtime_closure()` inherits `os.environ` and overrides only the two variables the probe actually needs, the way every other subprocess in the build tool does; the comment states why a hand-built block is not a smaller host environment.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:690|- `app/pyproject.toml.example`'s `[tool.appbuild.native].exclude` drops `PySide6/ucrtbase.dll` and `shiboken6/ucrtbase.dll` beside the `vccorlib140.dll` entries, with the reason written above them and a test pinning both lines. The patterns match nothing on Linux or macOS: these are wheel defects, not platform requirements.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:691|- `native/inspect.py` appends `_ARCH_MISMATCH_REMEDY` to both architecture-mismatch messages. The guard is still the right answer for a foreign payload, but the reader has to be told that `[tool.appbuild.native].exclude` is the door out of it, or the tempting move is to weaken the guard.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:694|- `fs.retire_tree()` runs its three steps through `_housekeeping()`, which retries only `winerror` 5/32/33 (access denied, sharing violation, lock violation) up to 30 times at 0.25 s, re-raises anything else immediately, and fails with a message naming the processes that plausibly hold the tree. A POSIX `PermissionError` carries no `winerror`, so nothing is retried there and that behavior is unchanged.|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:700|2. The launch configuration that was failing now completes end to end: `python tools/build.py --run` on a Windows host with the PBS build SDK (CPython 3.8.10) and `PySide2==5.15.2.1` runs `[1/6]`…`[6/6]`, launches the packaged application, reports `Application exit code: 0`, and leaves `dist/Upper` behind.|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:710|- `py_quote()` in `launcher/src/PyUpper.cpp` wrapped every value it handed to Python in a raw literal (`r'...'`) and then escaped the backslash as `\\`. A raw literal keeps both characters, so a Windows path reached Python with every separator written twice. Nothing depended on it being right — the launcher only passes UTF-8 paths and Python accepts the doubled form — so it sat there looking like correct escaping while doing the opposite.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:737|- The tracked template, the working copy and both mirroring fallbacks ship `Upper` now: `app/pyproject.toml` / `app/pyproject.toml.example` (`[tool.appbuild.app].name`, annotated in place as the single source of truth), `app/src/utils/paths.py` (`_DEFAULT_APP_NAME`) and `tools/appbuild/config.py` (`or "Upper"`). The last two answer the same question — "the name, when neither a launcher nor a `pyproject.toml` is reachable" — from the two sides of the packaging boundary, which is why they move together.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:742|1. Tests: `python3 -m pytest app/tests -q` is 183 passed, 5 skipped (at 0.17.9: 175 passed, 5 skipped; the Qt5 line added 6 — the 4 `exec_loop` cases plus the 2 example cases — and the embedded-entry line dropped one and added three: the generated translation unit, `_embedded_literal` refusing a payload, and the `py_quote` escaping pin). The matrix pair, `pytest app/tests/test_build_tool_compat.py app/tests/test_py_upper_config.py -q`, is 77 passed, 2 skipped. pyflakes over `app/src`, `app/tests` and `tools/appbuild`, `compileall` and `git diff --check` are clean. `APPBUILD_E2E=1 python3 -m pytest app/tests/test_e2e_local.py -q` is 2 passed — the test that used to carry the application name itself.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:755|- The Windows bundle still needs a Windows machine to be started: the cross build proves the entry bytes are inside the PE and the subsystem is the GUI one, not that Explorer can double-click it. The Windows legs of CI remain the end-to-end evidence.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:777|- `APPBUILD_WINDOWS_TOOLCHAIN=zig` lets a macOS or Linux host build Windows targets. The host-native Zig release named by `APPBUILD_ZIG_VERSION` (default `0.16.0`) is resolved from `ziglang.org/download/index.json`, verified against the SHA256 in that index, unpacked under `build/host-tools/zig/<version>-<host>` behind a `.verified` marker, and invoked as `zig cc`/`zig c++` with `-target <arch>-windows-gnu`. The MSVC triple is rewritten to the GNU one because Zig 0.16 bundles no MSVC cross CRT, and the packaging triple's `i686` is translated to the architecture name Zig actually knows (`x86`). Archive members are validated (no traversal, no absolute paths, no duplicates) before unpacking, and a checksum mismatch aborts the build.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:778|- `Toolchain.compiler_args` carries the arguments that turn a compiler path into a usable frontend, so a cross compiler is a first-class toolchain rather than a string baked into `CC`. Windows extension compilation gained an executable path that does not need the host setuptools driver: `zig cc -shared -I<include> -L<libs> -lpython3XX` against the SDK import library. The launcher's CMake configure receives generated `zig-cc`/`zig-cxx`/`zig-rc` wrappers plus `CMAKE_SYSTEM_NAME=Windows`, `CMAKE_RC_COMPILER`, `-municode` and `CMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:784|- The MVVM package lives in `app/src/mvvm/` without the dead model, with one home per factory (`mvvm/core/factory.py`) and unused imports removed; the template gains the Windows-shaped PySide6 plugin/QML exclude prefixes so both wheel layouts prune the same payload.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:789|- The Python 3.8 leg of the compatibility matrix failed while 3.9 through 3.13 stayed green: that job runs `app/tests/test_build_tool_compat.py` and `app/tests/test_py_upper_config.py`, which loads `app/tests/conftest.py`, and the new fake-binding helper annotated its parameter as `dict[str, dict[str, dict[str, object]]]` without `from __future__ import annotations`. A PEP 585 generic in a signature is evaluated when the module is defined, so 3.8 raised `TypeError: 'type' object is not subscriptable` while importing conftest, before a single test ran. The missing future imports are added, and a new guard test walks `app/src`, `app/tests` and `tools` and fails on any module that evaluates a PEP 585 generic or a PEP 604 union at definition time.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:790|- `app/src/models/` and `app/src/plugins/` are deleted (dead state object, empty package), and the service layer moves into the architecture it belongs to: `app/src/services/hello.py` becomes `mvvm/services/greeting.py` with a `GreetingService` the container registers and injects. `app/src/utils/` stays — `utils.paths.app_name()` is the launcher contract.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:796|- `python -m pytest app/tests -q`: 175 passed, 5 skipped (at the previous commit: 141 passed, 5 skipped; 30 new tests); the same suite is green on CPython 3.8.20, and `pytest app/tests/test_build_tool_compat.py app/tests/test_py_upper_config.py -q` — the exact pair the 3.8 matrix job runs — is 71 passed, 2 skipped; `APPBUILD_E2E=1 python -m pytest app/tests/test_e2e_local.py -q`: 2 passed; pyflakes clean over `app/src`, `app/tests` and `tools/appbuild`, `compileall` and `git diff --check` clean.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:800|- New tests cover the Qt proxy (module and attribute resolution, `Signal`/`Slot` spelling on both bindings, the single-file binding invariant), the prune pass reading the shim (including a parenthesised multi-line import) and refusing an unparseable source, the whole MVVM module graph importing against a fake binding, the container registries/`start`/`stop` and per-application service scoping, the binding rules (setter call vs. attribute assignment, the explicit getter a two-way binding needs), the example's whole chain — button click → command → `about_visible` → window shown/hidden — against fake Qt components, and the Zig archive/host guards. The subsystem work is covered by parsing the optional header of all three cross-built launchers, which report `subsystem=2 (gui)` for windows-x86_64, windows-arm64 and windows-x86 while the `APPBUILD_LAUNCHER_CONSOLE=1` build reports `subsystem=3 (console)`; the dist launcher built before this fix fails the new check with `launcher subsystem: console, expected gui` and the freshly built one passes it. `compile_windows_extensions_with_zig` on windows-x86 emits `probe_module.cp313-win32.pyd` with `machine=0x14c` importing `python313.dll`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:809|- A Windows build stopped at the first compiler step with `RuntimeError: Target Python import library not found under ...\runtimes\windows-x86_64\3.13.5`. Every Linux and macOS leg built, so the failure belonged to the shape of the Windows runtime rather than to the target: the import library the linker needs was being read out of the release runtime, which since 0.17.7 is the python.org embeddable ZIP and carries no `libs/` directory at all.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:812|- The tree the compiler reads and the tree that ships were addressed by one field. `TargetPython.root` held the *runtime* root while the include directory beside it already came from the SDK through the runtime manifest; the import-library lookup was the one consumer that kept walking the packaged tree, and it only worked by accident — before 0.17.7 the release runtime *was* the PBS install tree, which happens to carry `libs/python3XX.lib`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:833|- The Windows package shipped the same PBS runtime as every other platform: a regular CPython install tree (`Lib/`, `DLLs/`, `include/`, `libs/`, `tcl/`, `Scripts/`, 3 271 files and 65 MB for 3.13.5 x86_64) even though the launcher embeds the interpreter and nothing ever runs `python.exe`. The embedding layout python.org publishes for Windows was not used at all.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:837|- `runtime.py` had one acquisition path per provider, and the PBS path is the POSIX shape: unpack `install_only_stripped` into the runtime root. Windows needs the same interpreter in a different shape, published by a different project than the one publishing the build SDK.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:838|- The Windows compiler-side needs are not the release runtime's needs: resolving target wheels and probing the Qt import closure must run an interpreter with pip, while the embeddable interpreter has no pip and ignores `PYTHONPATH` through its `._pth`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:858|- The Windows runtime payload drops from 65 MB / 3 271 files to 20 MB / 36 files (x86_64, 3.13.5) and no longer contains `Lib/`, `DLLs/`, `include/`, `libs/`, `tcl/`, `Scripts/` or a pip to prune. The interpreter version does not change; only the runtime shape and its publisher do.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:872|- Cython output and compiled extensions are cached under `build/cache/`, keyed by content: a translation unit by the source text and the Cython version, an extension by the exact compiler command line (compiler, architecture, ABI suffix, SDK include directory, flags) and the content of the C it compiles. A module whose inputs did not change is taken from the cache instead of rebuilt. The two layers chain, so editing a `.py` invalidates its `.c` and its own extension and nothing else.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:897|- The launcher exports `APPBUILD_HOME`, `APPBUILD_RUNTIME`, `APPBUILD_SITE_PACKAGES`, `APPBUILD_SCRIPT` and `APPBUILD_EXECUTABLE`. `utils.paths.resource_root()` prefers `APPBUILD_HOME/resources` and only falls back to counting parent directories when the variable is absent.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:900|- Windows: wide-character entry point (`wWinMain`, `wmain` in the console build), UTF-8 paths through `std::filesystem::u8path`, `LoadLibraryExW(LOAD_WITH_ALTERED_SEARCH_PATH)`, `AttachConsole(ATTACH_PARENT_PROCESS)` that never steals an existing redirection, static CRT (`/MT`), GUI subsystem by default with `APPBUILD_LAUNCHER_CONSOLE=1` as the debug build, and a generated `VERSIONINFO` resource.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:903|- The application name is usable from the application itself: the packager passes it to CMake (`-DAPPBUILD_APP_NAME`), the launcher exports `APPBUILD_APP_NAME` (falling back to its own filename stem only when built by hand), and `utils.paths.app_name()` reads it. Running from a source tree there is no launcher, so the helper reads the same `[tool.appbuild.app].name` instead of a second copy. The demo window title now comes from that helper rather than a hardcoded `"py_upper"`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:905|- The tracked template pins no dependencies: `app/pyproject.toml.example` declares `dependencies = []` and describes a real entry in a comment, so a fork cannot inherit the pins of whoever cloned first. The working copy still carries the real set, and the CI integration job materializes its copy with the repository's own dependencies because the repository's application needs PySide6 to run. The E2E fixture rewrites the same key and now anchors its pattern to the start of the line, so a commented-out example can never win over the declaration that is in effect.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:911|- App-name probe: a bundle whose entry prints `APPBUILD_APP_NAME` reports `MyApp`; the same bundle with the executable renamed to `Renamed` and no `Renamed.int` still reports `MyApp` through `_py_upper_static.int`, and `utils.paths.app_name()` inside the packaged bundle resolves to the same value.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:961|- macOS arm64 with `PySide6==6.11.0`: the packaged launcher reports `PLATFORM cocoa`, the application opens a real window, `--verify` passes (39 PASS / 0 FAIL), `codesign --verify --deep --strict` accepts the bundle, and the pruned payload still measures 154 MB (pruning frees 1101 MB).|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:984|- macOS arm64 with `PySide6==6.11.0`: the packaged application shrank from 1.2 GB to 153 MB (PySide6 1.1 GB to 104 MB) with the window still opening, `--verify` passing and `codesign --verify --deep --strict` accepting the bundle. `strip_native = true` reaches 141 MB.|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1012|- Resolve target wheels with the target runtime's own interpreter when it is natively executable, so environment markers, tags and `Requires-Python` all match the target instead of the host.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1013|- Raise the pip socket timeout and retry budget, and download through a py_upper-owned pip cache so repeated builds and CI runs reuse wheels instead of refetching them.|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1015|- Add `[tool.appbuild.native].exclude` for optional native payloads whose dependencies cannot exist in the bundle, and make the unresolved-dependency error point at it.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1016|- Drop `*.dSYM` debug bundles during third-party optimization and skip them in the native scanner.|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1024|- macOS arm64 host: `python tools/build.py --run` with `PySide6==6.11.0`, `pyserial==3.5`, `bleak==3.0.2`, `qasync==0.28.0` - build, package, static verification (415 native binaries), target-runtime import smoke, launcher smoke and application run all pass; `codesign --verify --deep --strict` accepts the packaged bundle.|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1029|- Windows and Linux execution still relies on the CI matrix; this release was validated on macOS arm64 only.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1047|- Add resilient HTTP retries and atomic `.part` downloads.|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1050|- Separate Cython generation from Unix target extension compilation and ensure target headers are used without host Python include leakage.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1075|- Add HTTP retries for transient 408/425/429/5xx errors, including HTTP 504 gateway timeouts.|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1179|- Applications with prebuilt native libraries under `app/src/` needed an explicit native-library packaging path, and macOS dylib identity paths were not normalized.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1192|- Continue rewriting actual resolved dylib dependencies to `@loader_path`-relative paths.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1212|- Rewrite resolved macOS native dependencies to `@loader_path`-relative paths, including existing `@rpath` references.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1287|- The packaged macOS application still copied application `.py` sources into `Contents/Resources/site-packages` for modules outside the narrow Cython include list, while `main.py` remained a Python entry module. Generated `.c` files could also pollute `app/src`.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1293|- Compile every application `.py` module by default, including `main.py` and `utils.paths`; only package `__init__.py` markers remain as Python files.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1326|- Run Cython from the source directory with relative paths and `--force`, then validate the generated artifact with actionable diagnostics.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1368|- Python 3.10 is included in the CI compatibility matrix for direct validation.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|CHANGELOG.md:1390|- Stabilize the seven-target matrix and improve target ABI/native dependency handling.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:137|`cl.exe` 时改为 skip，不再产生 3 个 error。版本同步到 0.17.33。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:176|`install/python.exe` 与 `install/include/Python.h`。`python -m pytest app/tests -q`：|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:186|依赖改用仍提供 cp38 wheel 的 `PySide2==5.15.2.1`，并执行完整构建与 headless 启动。|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:189|逻辑保持不变。模板同时补充 PySide2/shiboken2 的 native exclude（ARM32 `vccorlib140.dll`、|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:194|配置生成结果为 `python = "3.8.10"` / `dependencies = ["PySide2==5.15.2.1"]`；|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:270|当前缓存布局不支持的自定义链接明确提示关闭 egg，避免输出看似成功的坏包。|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:299|0.17.22 的 launcher 冒烟能过，但真正的 Windows 应用仍然一启动就退出，返回码 1，窗口根本没有出现。报错已经不是 `ModuleNotFoundError`，而是 `utils.paths.app_name()` 里的 `IndexError: 2`：合并 bundle 的导入问题修好了，应用自己的路径推断又挡住了启动。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:301|第一个根因是 `__file__`。合并后的 Cython 模块通过 inittab 注册成 built-in 模块，CPython 给它的 spec origin 是 `built-in`，Cython 又把这个字符串复制成 `__file__`。`utils/paths.py` 直接算 `Path(__file__).resolve().parents[2]`，但 `built-in` 不是源码路径，也没有第三层父目录。macOS 上因为 launcher 导出的 `APPBUILD_HOME` 可见，`app_name()` 和 `resource_root()` 提前返回，恰好没有走到这里。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:307|`utils/paths.py` 也改成了防御式实现：新增 `_module_file()` 和 `_project_root()`，只有 `__file__` 确实是存在的文件时才计算父目录；没有源码树时 `app_name()` 返回编译进 launcher 的默认名，`resource_root()` 回退到可执行文件所在目录。测试覆盖 `__file__ == "built-in"` 的情况，并断言 bootstrap 会重新发布 launcher 环境、缓存入口源码。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:327|`PyImport_ExtendInittab` 只允许在解释器初始化前调用，因此 bundle 不能等 Python 层的 egg loader 处理。现在 `appbuild_bundles/` 下的文件以 `ZIP_STORED` 写进 `bundle/appbuild.dat`，其他成员仍按配置压缩；launcher 新增自实现的 Keccak/SHAKE-256（`sha3.h`）和不依赖 zlib/lzma 的 ZIP 读取（`egg_bundles.h`），在 `Py_InitializeFromConfig` 之前解密、解析、取缓存 key（`shake256(payload)[:16]`），把 bundle 发布到 `merged-<32hex>` 内容寻址目录，再 `dlopen` 并注册。缓存写入沿用 staging + `.complete` + rename，路径与 0.17.20 的 egg 缓存同根：macOS 是 `~/Library/Caches/py_upper/eggs`，Windows 是 `%LOCALAPPDATA%/py_upper/cache/eggs`，Linux 是 `$XDG_CACHE_HOME/py_upper/eggs` 或 `~/.cache/py_upper/eggs`。`RuntimeGuard` 会先卸载 bundle 再卸载 libpython，避免析构顺序出错。Python 层的 egg loader 现在跳过 `appbuild_bundles/`，不会重复解压。|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:335|上一版收尾时还剩四个问题。第一，`__init__.py` 是唯一没有进 Cython 的应用源码：源文件选择直接跳过了所有包标记，所以 `mvvm/__init__.py` 这类文件仍以可读源码躺在 egg 里。现在包标记也参与编译；`module_name()` 返回 `mvvm` 用于 include/exclude 匹配，`extension_name()` 保留 `mvvm.__init__` 供 setuptools 生成文件名和 `PyInit___init__` 入口，两者不再共用一个函数。测试同时断言包标记被选中以及两个名字各自的取值。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:347|0.17.18 之后，Windows 和 macOS 的产物里仍能看到第三方包的源码。真正能删的是 binding 自带的部署工具：PySide6 的 scripts/support/doc/docs/lib，shiboken6 的同名目录加 include。这些目录里大量是 `.py`，但运行时不会 import，import 闭包也看不见，所以按引用删模块/库/插件的逻辑对它们无效。serial 这类纯 Python 包保持 wheel 原样，不属于裁剪范围。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:349|根因是 `tools/appbuild/trim.py` 的全局规则只点名了 Qt 的 examples/include。规则也不能写成 `**/lib`：`PySide6/lib` 是 CMake 元数据，而 `PySide6/Qt/lib` 是运行时库目录，递归匹配会把 Qt 本体删掉。这一版把规则锚定在 binding 根目录，新增 `PySide*/scripts\|support\|doc\|docs\|lib` 与 `shiboken*/scripts\|support\|doc\|docs\|lib\|include`；`PySide6/Qt/lib` 和 `shiboken6/libshiboken6.abi3.so` 都保留。`app/tests/test_trim.py` 在现有用例里补了这些断言，模板的全局规则说明同步更新，版本号改为 0.17.19。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:363|验证：python -m pytest app/tests -q 为 264 passed, 7 skipped（上一版 256 passed, 7 skipped），新增用例覆盖 docs/.lib/MSVC 删除、平台 allowlist、图片格式 allowlist 连带 SVG 引擎、locale 匹配（zh_CN / zh / de）、关闭软件 OpenGL 和非法取值；Windows x86_64 全量构建 [1/6]…[6/6] 通过，launcher 与目标 runtime 冒烟均过，日志为 Qt pruning: removed 432 file(s) and 32 director(ies), freed 299 MB，trim 再释放 66 个文件 / 2 个目录（4.9 MB）。dist/Upper 从 90.0 MB 降到 58.85 MB（-34.6%），site-packages 71.91 → 40.73 MB，PySide2 67.5 → 39.21 MB，shiboken2 4.22 → 1.34 MB，runtime 15.3 MB 未动；最终只留 Qt5Core/Gui/Widgets/Network/Qml、qwindows/qoffscreen、qico/qgif/qjpeg、qwindowsvistastyle、qtuiotouchplugin 和 qt_zh_CN.qm。另以 APPBUILD_HEADLESS=1、QT_QPA_PLATFORM=offscreen 手动启动，退出码 0。限制：关掉软件 OpenGL 后，没有可用 GL 驱动的机器可能起不来；locale 和图片格式 allowlist 会删掉未列出的翻译/格式；runtime 仍有 15.3 MB，本轮未裁剪。|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:365|同一版本的后续提交把“通用裁剪”和“默认加密”变成默认行为：dist-info / egg-info、*.pyi、Qt 的 examples/include，以及 runtime 的 idlelib/test/include/pkgconfig 由 trim.py 的全局规则删除，不再要求每个项目在配置里重复；PySide6/shiboken6 的 doc/include/lib 和版本化的 tcl/tk 目录也会在 POSIX 上被裁剪。egg 在没有 [tool.appbuild.egg] 段时也默认开启，模板写 enabled = true，--no-egg 只对本次构建关闭，enabled = false 才会长期关闭。macOS arm64 实测产物 74 MB（site-packages 44 MB、runtime 29 MB），dist-info/egg-info/.pyi/examples/include 均为 0，codesign 与 headless 启动通过。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:389|0.17.14 的 `minimal` 预设只按 Windows 的 PySide 平铺布局写：`*/plugins/...` 里的单个 `*` 不跨目录，于是它命中 `PySide2/plugins/...`，却漏掉 macOS/Linux 的 `PySide6/Qt/plugins/...`，也漏掉所有平台上的 `PyQt5/Qt5/...` 与 `PyQt6/Qt6/...`——预设在最需要它的平台上静默变成 no-op。同一类错误还在 Qt 自动裁剪里：`_qt_layout()` 只认 `Qt` 目录，PyQt 的 `Qt5`/`Qt6` 被当成 Windows 平铺布局，`plugins`、`qml`、`translations`、`metatypes` 全指向不存在的包根路径，`prune()` 于是什么也没删；`prune()` 自己又硬编码了一次 `pyside / "Qt"` 来决定 `examples`、`include`、`resources` 的位置。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:391|修法是不再让规则依赖布局：minimal 改成 `PySide*/**/...` 与 `PyQt*/**/...`，`**/` 允许零层或多层目录，Windows 平铺、`PySide6/Qt`、`PyQt5/Qt5`、`PyQt6/Qt6` 四种布局共用同一组规则；`examples`、`include`、`opengl32sw.dll`、平台插件、翻译和 WebP/TIFF 插件都按这个前缀覆盖到四种 binding。模板里的 safe 默认规则也改成 `PySide*/**/examples` / `PySide*/**/include` / `PyQt*/**/...`，不再只匹配平铺布局。`_QtLayout` 新增 `root` 字段，`_qt_payload_root()` 依次探测 `Qt`、`Qt5`、`Qt6`，`prune()` 改用 `layout.root`，不再重新推导。测试新增四种布局的 trim 用例、四个 `_qt_layout` 参数化用例、平铺回退用例和一条 PyQt6 树的 `prune()` 用例。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:403|打出来的 Qt 包仍然大，不是因为 Qt 剪得不够，而是因为剪裁只敢删 import 能证明的东西：C++ 头文件、示例树、`.pyi` 存根、runtime 里的 `tkinter`/`idlelib`/CPython tests 都没有 import 边，旧实现又没有配置面，只能整包带着；Qt 那边还漏了 `examples`、`include`、未使用 WebEngine 时的 `resources`，以及会牵连 QtQuick/QtQml 的 `qwebgl` 平台插件。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:407|模板默认带上一组安全规则：`**/*.pyi` 与 PySide2/PySide6 的 `examples`、`include`，runtime 的 `idlelib`、`tkinter`、`tcl`、`tests`、`test`；`opengl32sw.dll` 和 `qoffscreen` 仍由 Qt 裁剪的保留逻辑兜底。Qt 自动裁剪同时补上 `examples`/`include`、未使用 `QtWebEngineCore` 时的 `resources`，以及 `qwebgl` 插件（保留 `qoffscreen` 给 headless 冒烟）。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:409|验证：`python -m pytest app/tests -q` → 212 passed, 7 skipped（0.17.12 是 192 passed, 7 skipped，本次新增 20 条）；`compileall` 与 `git diff --check` 干净。Windows x86_64 全量构建（PySide2 5.15.2.1、CPython 3.8.10）走完 `[1/6]`…`[6/6]` 并 `READY: dist/Upper`：产物从 120.2 MB / 791 文件降到 92.4 MB / 279 文件，`site-packages` 从 104.0 MB 降到 77.4 MB，runtime 15.3 MB，launcher 0.96 MB；Qt 裁剪删 364 个文件、29 个目录（压缩前 266 MB），trim 再删 45 个 `.pyi`（4.2 MB）。打包产物里 `PySide2/examples`、`PySide2/include`、`PySide2/resources` 与 `plugins/platforms/qwebgl.dll` 都不在，`qoffscreen.dll` 保留，launcher smoke 与 target runtime smoke 均通过。限制：Windows embeddable runtime 把 stdlib 压在 `python38.zip` 里，所以这次 runtime 那组规则没有命中、日志没有输出；POSIX 的 runtime 树是展开的目录，同一代码路径会在那里生效。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:415|打包闭包那两条是「轮子自己的毛病被当成 payload 的毛病」。win_amd64 的 PySide2/shiboken2 轮子里那个 32 位 `ucrtbase.dll` 没有任何镜像加载它、UCRT 也从 System32 取（它本来就在 `native/deps.py` 的宿主库白名单上），留在 payload 里只会让架构守卫否掉整包，所以按既有的轮子缺陷清单在 `[tool.appbuild.native].exclude` 里丢掉，同时让两条架构不匹配的报错带上「用 exclude 把这个外来文件丢掉」这条出路——不然读错误的人第一反应是放宽守卫。PySide 每个不 import 的工具都发两份（`lupdate.exe` 与 `pyside2-lupdate.exe`），带前缀那份链接的是工具自己要的 Qt 模块（`lupdate` 读 `Qt5Xml`）而不是应用 import 的那些，于是可达性剪裁把库删了、把引用它们的可执行文件留下了，闭包随之红——剪裁现在两种拼法一起丢。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:437|命名也收拾了一遍：应用名从占位的 `MyApp` 改成 `Upper`。真来源还是那三处——`app/pyproject.toml`（工作副本）与 `app/pyproject.toml.example`（入库模板）的 `[tool.appbuild.app].name`，加上两处互为镜像的兜底默认值（`app/src/utils/paths.py` 的 `_DEFAULT_APP_NAME`、`tools/appbuild/config.py` 的 `or "Upper"`），后两处回答的是同一个问题「既没有 launcher、也读不到 pyproject.toml 时叫什么」，只是分别站在打包边界的两侧，所以必须一起动；`pyproject.toml` 里那一行上方留了标注，写明它是唯一来源、改完要重新构建。顺带清掉「名字的第二份拷贝」：`app/tests/test_e2e_local.py` 的 `_packaged_root()` 原来手写 `dist/MyApp.app`，一改名就把这条本地端到端测试指到不存在的目录，现在改成读 fixture 自己的 `app/pyproject.toml`（走 `appbuild.compat.tomllib`）；`test_build_tool_compat.py` 那条包校验用例把 `verify.app_name` 钉在 fixture 目录实际用的名字上，跟同文件里 bundle 那几条一个做法。README「App 名称」重写成真能照着做的流程：改哪一行、入库模板要一起改、`name` 管到什么（bundle 名 / 可执行文件名 / `Info.plist` 名字字段 / Windows 版本资源 / 编译进 launcher 的 `APPBUILD_APP_NAME` / 示例应用的窗口标题）、不管什么（可执行文件允许改名、`identifier`、项目名 `py_upper`），以及最容易踩的一条——改名后 `dist/` 里旧名字的 bundle 不会被自动删掉，只有 `--clean`（连同 `build/`）会清。开发指南的产物布局图、配置示例、裁剪体积实测、改名示例跟着换成 `Upper`，排错表加一行「改了 name 产物还是旧名」。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:445|Qt 侧，`utils/qt_compat.py` 从"函数表"改成模块代理：`from utils.qt_compat import QtWidgets` 拿到的是真的模块对象（PEP 562 属性解析），IDE 能补全 `QtWidgets.QMainWindow`、类型检查走 `TYPE_CHECKING` 里的 PySide6 stub，运行期导入这个模块不加载任何 binding；`Signal`/`Slot` 在两种 binding 下都能拼（`Signal`/`pyqtSignal`、`Slot`/`pyqtSlot`），拼错的 `Qt*` 子模块在 import 行就报错，测试锁住"只有这个文件能出现 binding 名"。`qt_prune` 改用 `ast` 读 import 而不是匹配一条正则，会识别实际使用的 binding（`pyside2`/`pyside6`/`pyqt5`/`pyqt6`）并跟进 `utils.qt_compat` 前缀，遇到解析不了的源文件直接抛错——旧实现匹配不到就打印「keeping the full Qt payload」继续把 1.2 GB 打包进去。MVVM 包落到 `app/src/mvvm/`，删掉引用了四个不存在模块的死 model，工厂各自只剩一个家（`mvvm/core/factory.py`），模板补上 Windows 形状的 PySide6 插件/QML exclude 前缀。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:457|目录按架构收干净：`app/src/models/`（`AppState` 死代码）和 `app/src/plugins/`（空包，全仓库无人引用）删掉；service 层不删也不该删，它是 MVVM 的一部分，`app/src/services/hello.py` 迁进 `mvvm/services/greeting.py`，由容器注册后注入 ViewModel；`app/src/utils/` 保留——`utils.paths.app_name()` 是 launcher 契约。重名的那层也拆了：`app/src/core/` 跟框架自己的 `app/src/mvvm/core/` 撞名，组合根改成 `app/src/application.py`（唯一 import 四层的那个文件），Qt shim 搬进 launcher 契约所在的 `app/src/utils/qt_compat.py`，`utils/` 保持叶子——不 import 任何应用模块；`main.py` 仍是入口文件，只把控制权交给组合根。真 PySide6 6.11.0 + offscreen 点了一遍：主窗口 → 点按钮 → About 对话框出现 → 点关闭消失。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:481|Hardened the launcher, which until now was a thin PyStand port. Entry resolution gained a rename-safe `_py_upper_static.int` fallback, the bundle root is exported to the application instead of guessed, fatal errors surface through a native dialog and unhandled exceptions through a crash report the launcher reports after finalizing the interpreter, and the Windows build switched to a wide-character entry point, UTF-8 paths, a static CRT, the GUI subsystem with `AttachConsole`, and a generated version resource. The last PyStand leftover, the packaging-time `app/resources/config/app.toml` writer nothing read, is gone: the application name lives in `app/pyproject.toml` only, and `app/resources` is now an optional payload directory that is copied when present. That single name now reaches the application as well — the launcher compiles it in and exports `APPBUILD_APP_NAME`, `utils.paths.app_name()` reads it and falls back to the same `pyproject.toml` in a source tree, so a renamed executable keeps its configured name instead of reporting `argv[0]`. The configuration itself moved to the usual template split: `app/pyproject.toml.example` is tracked, the working copy `app/pyproject.toml` is Git-ignored, and a missing working copy fails with the copy command instead of silently building the template.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:483|The template itself pins nothing: `app/pyproject.toml.example` now declares `dependencies = []`, so cloning the repository no longer hands you someone else's version pins. The working copy keeps the real set, and the CI integration job materializes its own copy with the dependency set the repository's application needs, since that application has to import PySide6 to run.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:509|Verification: full suite with `APPBUILD_E2E=1` on macOS arm64 (54 passed in 74s), plus a complete `PySide6==6.11.0` / `pyserial==3.5` / `bleak==3.0.2` / `qasync==0.28.0` build, package, smoke, launcher smoke, application run and `codesign --verify --deep --strict` check.|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:528|- Add bounded retries/backoff for transient network failures and 504 gateway timeouts.|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:558|**Impact:** A project can now normally configure only one runtime version, for example `python = "3.11.10"`; py_upper handles the corresponding PBS release selection automatically while preserving reproducibility through lock files.|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:611|- Applications with prebuilt native libraries under `app/src/` needed an explicit native-library packaging path, and macOS dylib identity paths were not normalized.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:624|- Continue rewriting actual resolved dylib dependencies to `@loader_path`-relative paths.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:644|- Rewrite resolved macOS native dependencies to `@loader_path`-relative paths, including existing `@rpath` references.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:724|Fixes a macOS build failure where Cython exited successfully but the expected generated `app.c` file was not found. Cython is now invoked from each source directory using relative paths and `--force`, with clearer diagnostics when generation still does not produce the requested file.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|HISTORY.md:744|Every release has a dedicated commit and tag. The commit body records the problem, root cause, implementation changes, verification, and impact for that release. Earlier tags are immutable historical snapshots; v0.16.16 was the PBS-version diagnostics and runtime-cache release at that point in history.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|README.md:50|根 `pytest.ini` 是唯一配置，`testpaths = tests`。`tests/app/` 保存应用测试和 fake Qt helper，`tests/tools/` 保存基座测试，launcher 专属模块在 `tests/tools/builder/`。根 `tests/conftest.py` 提供固定路径，不导入 builder。分别运行 `python -m pytest tests/app`、`python -m pytest tests/tools`；完整运行 `python -m pytest`。独立应用门禁只复制 app 与 tests/app，不使用缺基座 skip。详见 [测试布局](docs/TEST_LAYOUT.md)。构建实现包为中性名称 `tools/builder`；配置统一使用 `[tool.builder]`，环境变量使用 `BUILDER_*`，不提供旧版本兼容层。同一工作区构建使用互斥锁；多应用并行需要独立工作区。候选包通过检查后才替换旧包，发布不保证断电事务恢复。|CI/选择策略,skip/xfail|待逐条语义审核|尚未逐条语义审核|
|README.md:99|八个版本各自上传全量测试的 JUnit、pytest 日志和应用副本日志。平台、可选 GUI 和显式 E2E 条件用例的未执行项会单列；完整原生构建继续承担真实 E2E 和目标 runtime 验证。构建工具不声明任意 Python 均支持；具体版本是否已验证，以矩阵和真实运行证据为准。应用模板不写 `requires-python`，不以元数据限定版本；依赖与实际验证结果仍约束可用范围。|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|README.md:102|Python 新版本接入：从 [actions/python-versions 稳定版清单](https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json) 排除 alpha/beta/rc，仅采用 stable=true 的正式版本。本轮查得最新稳定版 **3.15.2**，显式矩阵为 **3.8、3.9、3.10、3.11、3.12、3.13、3.14、3.15.2**。[Qt6.12 与 Python3.15.2 完整验收](https://github.com/upper-endcomputer/py_upper/actions/runs/46230001006) 的终态与逐版 JUnit 为验收依据。|版本/依赖,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|README.md:104|新增 Python 次版本时只加一条 `matrix.python-version` 项，复用完整测试树、独立应用副本和证据上传；先检查 runner 预编译包，再修复真实兼容问题并验收完整 CI。不要把浮动 `3.x` 放入 develop 必需门禁；若第三方依赖阻塞，先说明包版本和替代方案，再批准升级，不能删腿或允许失败。原生宿主、汇总和注释门禁统一引用 PYTHON_STABLE（本次核实为 3.15.2）；打包目标 runtime 与宿主独立，目标依赖的真实版本限制必须单独审计。历史审计的版本与run链接保留用于复现，不作为当前覆盖说明。|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|README.md:106|本轮限制重审：workflow 的 `PYTHON_STABLE` 是经官方稳定清单核实的唯一精确版本来源，矩阵末项使用 YAML alias，native/aggregate 与注释门禁引用同一值；升级时更新此值并追加新 minor，避免多处漂移。job 超时放宽至托管 runner 的 360 分钟上限。GUI 依赖升级为 PySide6 6.12.0（Essentials 强制匹配 shiboken6 6.12.0），默认 CI 目标跟随 `PYTHON_STABLE`；Windows 3.8 回归仍用 PySide2，x86 仍验证 pyserial/32位工具链，不能声称支持 Qt6 GUI。PySide6 6.12 wheel 要求 Python `>=3.10,<3.16`、macOS ≥14；已接受 Qt6 GUI 产物最低 macOS ≥14；macOS13托管runner已退役，未做实机验证，不声明支持。仅 Qt pin 获准升级，其它依赖约束保持原样。|版本/依赖,数值边界/超时,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|README.md:111|构建宿主当前验证矩阵覆盖 **Python 3.8–3.15.2**，各版本执行完整测试树与独立应用副本。项目声明已取消 3.8 下限，但固定的 `Cython>=3.1,<3.3` 要求 Python ≥3.8，因此 **Python 3.7 不在支持范围，本轮不追溯支持**。未来若要支持 3.7，需更换 Cython 方案并重新验收，属于尚未批准的独立变更。|版本/依赖,数值边界/超时,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|README.md:121|\| 依赖 Requires-Python \| 固定 Cython 要求 ≥3.8；PySide6/shiboken6 6.12.0 要求 `>=3.10,<3.16`，属于目标 GUI 依赖约束 \||版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|README.md:122|\| Artifact 保留期 \| 公开仓库上限 90 天，仍受平台/仓库设置约束，不是无限保留 \||门禁/范围|待逐条语义审核|尚未逐条语义审核|
|README.md:123|\| Pending 队列 \| 同一 concurrency group 的 `queue: max` 最多 100 个 pending；满后平台会取消新增排队运行 \||CI/选择策略,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:14|    "setuptools>=71,<72; python_version < '3.9'",|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:15|    "setuptools>=77; python_version >= '3.9'",|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:17|    "Cython>=3.1,<3.3",|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:23|version = "0.17.37"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:25|# No project-level Python version bound; see the tested CI matrix.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:27|# "PySide6==6.11.0", "pyserial==3.5", "bleak==3.0.2", "qasync==0.28.0".|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:31|dependencies = ["PySide6==6.12.0"]|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:56|python = "3.13.5"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:68|#     build-machine absolute paths and references a QtQuickShapesDesignHelpers|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:81|exclude = [|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:137|# memory: force the Windows in-memory path (needs the Zig toolchain).|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:144|include = ["*"]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:145|exclude = []|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:192|#                  PySide*/PyQt* 的 examples/include，|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml:195|#   runtime:       **/idlelib、**/test、**/tests、**/include、**/pkgconfig。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:15|    "setuptools>=71,<72; python_version < '3.9'",|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:16|    "setuptools>=77; python_version >= '3.9'",|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:18|    "Cython>=3.1,<3.3",|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:24|version = "0.17.37"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:29|# "PySide6==6.12.0", "pyserial==3.5", "bleak==3.0.2", "qasync==0.28.0".|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:58|python = "3.15.2"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:70|#     build-machine absolute paths and references a QtQuickShapesDesignHelpers|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:83|exclude = [|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:139|# memory: force the Windows in-memory path (needs the Zig toolchain).|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:146|include = ["*"]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:147|exclude = []|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:194|#                  PySide*/PyQt* 的 examples/include，|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/pyproject.toml.example:197|#   runtime:       **/idlelib、**/test、**/tests、**/include、**/pkgconfig。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/src/application.py:18|from utils.paths import app_name|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/src/mvvm/models/base_model.py:106|        self.progress: float = 0.0|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|app/src/mvvm/models/base_model.py:147|        self.app_version: str = "1.0.0"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|app/src/mvvm/mvvm_bootstrap.py:23|    entry point (tests, lint, Cython) needs Qt installed.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|app/src/mvvm/mvvm_bootstrap.py:33|    if qt_major() < 6:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|app/src/utils/paths.py:115|    """提取简单单行引号字符串；不解码转义序列，多行值不在支持范围内。"""|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|app/src/utils/paths.py:120|    if end <= 0:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_AUDIT.md:5|计数口径：git ls-files 跟踪文件；import 边按 (来源文件, 被导入模块) 去重，动态字符串不算静态 import。|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_AUDIT.md:102|1. app/src/utils/paths.py → app/pyproject.toml 的 tool.builder.app.name；只读取本应用数据，没有导入打包器。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_AUDIT.md:103|2. app/src/utils/paths.py → launcher 导出的 BUILDER_HOME / BUILDER_APP_NAME（资源根、展示名）。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:2|app/tests/test_merged_build.py:15:from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:15|app/tests/test_merged_build.py:236:    include = Path(__file__).parents[2] / "launcher" / "src"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:21|app/tests/test_config.py:8:from builder.config import TARGETS, runtime_spec|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:27|app/tests/test_config.py:50:    from builder.config import TARGETS, target_extension_suffix|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:51|app/tests/test_build_tool_compat.py:233:    exclude = data["tool"]["builder"]["native"]["exclude"]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:54|app/tests/test_build_tool_compat.py:259:    exclude = data["tool"]["builder"]["native"]["exclude"]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:87|app/tests/test_build_tool_compat.py:538:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:90|app/tests/test_build_tool_compat.py:581:    from builder.config import TARGETS, target_extension_suffix|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:97|app/tests/test_build_tool_compat.py:691:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:99|app/tests/test_build_tool_compat.py:709:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:100|app/tests/test_build_tool_compat.py:723:    from builder.application_build import _supported_cython|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:120|app/tests/test_build_tool_compat.py:1043:    from builder.config import TARGETS, app_name|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:123|app/tests/test_build_tool_compat.py:1083:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:126|app/tests/test_build_tool_compat.py:1131:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:129|app/tests/test_build_tool_compat.py:1192:    from builder.config import TARGETS, entry_module, entry_source|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:135|app/tests/test_build_tool_compat.py:1262:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:142|app/tests/test_build_tool_compat.py:1378:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:148|app/tests/test_build_tool_compat.py:1477:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:153|app/tests/test_build_tool_compat.py:1577:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:155|app/tests/test_build_tool_compat.py:1600:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:157|app/tests/test_build_tool_compat.py:1619:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:159|app/tests/test_build_tool_compat.py:1628:    assert "[tool.builder.native].exclude" in message|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:162|app/tests/test_build_tool_compat.py:1701:    from builder.config import RuntimeSpec, TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:170|app/tests/test_build_tool_compat.py:1750:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:172|app/tests/test_build_tool_compat.py:1784:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:175|app/tests/test_build_tool_compat.py:1866:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:182|app/tests/test_build_tool_compat.py:2112:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:185|app/tests/test_build_tool_compat.py:2151:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:190|app/tests/test_build_tool_compat.py:2204:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:198|app/tests/test_build_tool_compat.py:2263:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:200|app/tests/test_build_tool_compat.py:2283:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:208|app/tests/test_build_tool_compat.py:2475:    from builder.config import TARGETS, publish_dir|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:214|app/tests/test_build_tool_compat.py:2589:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:216|app/tests/test_build_tool_compat.py:2628:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:224|app/tests/test_package.py:5:from builder.config import TARGETS, project_version|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:226|app/tests/test_app.py:26:    assert paths.resource_root() == Path(paths.__file__).resolve().parents[2] / "resources"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:264|app/tests/test_wheels.py:139:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:266|app/tests/test_wheels.py:150:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:277|app/tests/test_startup_bytecode.py:10:from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:294|app/tests/test_egg.py:668:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:303|app/tests/test_egg.py:902:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:304|app/tests/test_egg.py:904:        site, ["pkg/mod.py", "builder_bundles/bundle.so"], TARGETS["macos-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:310|app/tests/test_egg.py:926:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:311|app/tests/test_egg.py:927:    application_build.strip_packed_extensions(site, ["builder_bundles/bundle.so"], TARGETS["macos-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:313|app/tests/test_native_deployment.py:14:from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:322|app/tests/test_manifest.py:5:from builder.config import RuntimeSpec, TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:325|app/tests/test_optimization_fixes.py:10:from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:330|app/tests/test_pbs.py:24:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:332|app/tests/test_pbs.py:36:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:352|app/tests/test_pbs.py:389:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:362|app/tests/test_pbs.py:550:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:364|app/tests/test_pbs.py:561:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:366|app/tests/test_pbs.py:595:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:368|app/tests/test_pbs.py:618:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:370|app/tests/test_pbs.py:644:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:377|app/tests/test_doctor.py:27:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:378|app/tests/test_doctor.py:39:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:379|app/tests/test_doctor.py:53:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:380|app/tests/test_qt_prune.py:12:from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:428|app/tests/test_verify.py:14:    from builder.config import TARGETS, runtime_spec, target_extension_suffix|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:431|app/tests/test_verify.py:86:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:433|app/tests/test_verify.py:93:    from builder.config import TARGETS, runtime_spec|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:435|app/tests/test_verify.py:117:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:438|app/tests/test_verify.py:138:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:443|app/tests/test_verify.py:162:    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:448|app/tests/test_incremental_build.py:19:from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_DEPENDENCY_REFS.txt:460|app/tests/test_release.py:9:from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_PREFLIGHT.md:38|3. 配置：`application.py` 调用 `utils.paths.app_name()`，后者读取 `tool.builder.app`；实际 `app/pyproject.toml` 被忽略，模板 `app/pyproject.toml.example` 被跟踪。没有改动任何配置或依赖。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_PREFLIGHT.md:40|5. 测试耦合：`tests/app/conftest.py` 从 builder.config 导入 APP，再将 APP/src 加到 sys.path；`test_app.py` 直接导入 application.run_application，并访问 utils.paths；`test_mvvm_example.py` 通过 fake Qt 验证示例对象图与控件。它们不是可证明保留聊天、多语言、主题或 Git 页的移植测试。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_PREFLIGHT_EVIDENCE.txt:38|$ git ls-files *.qml *.qrc|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_PREFLIGHT_INVENTORY.md:46|\| `app/src/utils/paths.py` \| 原样 \| 不同 \| 待正确移植仓库基线 \||CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_RESULT.md:33|独立验证：`python -m pytest tests -q -rs` 为 449 passed, 4 skipped；`python -m pytest app/tests -q` 为 62 passed。4 个 skip 与基线一致：2 个 Windows 专属编译/句柄用例，2 个需要 BUILDER_E2E=1 的完整打包 E2E。本任务没有把这些标成执行通过；源码真实 Qt offscreen 启动单独执行。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_RESULT.md:103|未执行事项属于验证边界：没有真实 upstream 合并，没有重新构建发布包或跑 Windows 专属用例，完整打包 E2E 保持仓库默认 skip；没有声称这些已验证。没有待用户决定或以“建议后续”替代的目标内未完成项。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/APP_LAYER_VERIFICATION.txt:85|        project.write_text('[project]\nname = "copied-product"\nversion = "1.0"\n[tool.builder]\nentry = "product/start.py"\n[tool.builder.app]\nname = "Copied Product"\nidentifier = "org.example.copied"\n', encoding="utf-8")|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/ARCHITECTURE.md:29|配置只从当前应用的 `pyproject.toml` 读取。仓库模板不隐式替代本地配置；`--app` 选择应用目录，`build/` 和 `dist/` 仍属于构建工程。应用名称和安装根在打包运行时由 launcher 导出，源码开发时由 `utils.paths` 回退解析。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/ARCHITECTURE.md:80|目标应换成实际宿主目标；`--run` 不支持跨架构运行。正常桌面运行去掉 `BUILDER_HEADLESS=1`。|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:19|    ├── wheel compatibility tags|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:45|- Build Tool Python 与最终 Target Python 完全独立；Build Tool 不设独立支持下限；当前固定 Cython 依赖要求 Python ≥3.8，更旧版本未通过完整验证。解压 PBS runtime 时，构建解释器必须包含 `tarfile.data_filter` 安全更新；缺少此能力会明确报错，避免退回不安全的解包方式。|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:48|- 第三方依赖不 Cython 化，而是根据 Target 的 wheel compatibility tags 安装目标 wheel。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:154|- 应用内展示位：应用侧统一调 `utils.paths.app_name()` 读它，示例 MVVM 应用直接把它当主窗口标题（`app/src/application.py` → `MainViewModel`）。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:164|**不要在应用代码里再写一份名字。** 名字的唯一来源就是 `[tool.builder.app].name`。`app/src/utils/paths.py` 的 `_DEFAULT_APP_NAME` 与 `tools/builder/config.py` 的 `or "Upper"` 是「既没有 launcher、也读不到 `pyproject.toml`」时的兜底回退值，两处互为镜像，**改名时同样要一起改成新名**。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:195|  egg 中的扩展在独立缓存目录加载，验证会拒绝其不支持的自定义链接，避免构建机路径泄漏。|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:207|python = "3.15.2"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:224|`api.github.com` 的 `HTTP Error 403` / `API rate limit exceeded`，更新构建工具后重试即可，|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:234|    "PySide6==6.12.0",|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:241|解析 wheel 时使用的是**目标解释器**（`runtimes/<target>/<python>` 里的那个），而不是构建机上的 Python。pip 的 `--platform`/`--python-version` 只影响 wheel 兼容标签，环境标记（`sys_platform`、`python_full_version` 等）永远按运行 pip 的解释器求值；用宿主 Python 解析会漏掉目标版本才需要的依赖（例如 `bleak` 在 Python 3.10 上需要 `async-timeout`）。交叉目标无法执行目标解释器，此时退回宿主解释器并显式传入标签参数。|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:253|timeout = 120|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:254|retries = 10|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:336|  `PySide*/`、`PyQt*/` 下的 `examples` 和 `include`；|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:337|- `runtime`：`**/idlelib`、`**/test`、`**/tests`、`**/include`、|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:368|`PyQt5/Qt5/...` 和 PyQt6 的 `PyQt6/Qt6/...`；`examples`、`include` 也按同一方式|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:463|exclude = [|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:476|python = "3.13.15"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:515|构建宿主当前验证矩阵覆盖 **Python 3.8–3.15.2**，各版本执行完整测试树与独立应用副本。项目声明已取消 3.8 下限，但固定的 `Cython>=3.1,<3.3` 要求 Python ≥3.8，因此 **Python 3.7 不在支持范围，本轮不追溯支持**。未来若要支持 3.7，需更换 Cython 方案并重新验收，属于尚未批准的独立变更。|版本/依赖,数值边界/超时,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:525|\| 依赖 Requires-Python \| 固定 Cython 要求 ≥3.8；PySide6/shiboken6 6.12.0 要求 `>=3.10,<3.16`，属于目标 GUI 依赖约束 \||版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:526|\| Artifact 保留期 \| 公开仓库上限 90 天，仍受平台/仓库设置约束，不是无限保留 \||门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/CONFIGURATION_REFERENCE.md:527|\| Pending 队列 \| 同一 concurrency group 的 `queue: max` 最多 100 个 pending；满后平台会取消新增排队运行 \||CI/选择策略,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:63|不设项目声明下限；当前固定 Cython 依赖要求 Python ≥3.8，实测范围为 3.8–3.15。选择顺序：|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:86|旧版构建若在 `api.github.com` 上报 `HTTP Error 403` / `API rate limit exceeded`，|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:114|├── utils/             # 运行时胶水：paths（launcher 契约）、qt_compat（Qt 名字唯一入口）|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:119|#    [project] dependencies = ["PySide6==6.12.0"]|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:120|#    [tool.builder.runtime] provider = "pbs"  python = "3.15.2"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:183|version = "0.17.37"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:184|# requires-python 未设置；兼容范围由依赖与实测证据确定。|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:185|dependencies = ["PySide6==6.12.0", "pyserial==3.5"]|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:196|python = "3.15.2"                # 目标 Python 精确版本（同时有 Windows 官方 embed ZIP 与 7 个 PBS SDK）|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:210|timeout = 120                     # pip socket 超时（秒）|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:211|retries = 10                      # pip 重试次数|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:214|exclude = [                       # 丢弃无法在包内满足依赖的可选原生组件|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:219|include = ["*"]                   # 相对 app/src 的模块名 glob|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:220|exclude = []|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:307|`settings.json` 里的 `files.watcherExclude` / `search.exclude` 不是可选的整理项，删掉它们本机构建会重新变得不稳定：|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:313|`runtimes/` 同理：它是目标 runtime 缓存，构建会执行其中的解释器。`files.watcherExclude` 是唯一能挡住这条链路的东西（`search.exclude` 只影响搜索与扩展的 `findFiles` 扫描），`tests/tools/test_build_tool_compat.py` 有用例锁住这三项。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:326|- 目标扩展由**完整的编译命令行**（编译器、架构、ABI 后缀、SDK include 目录、优化开关）与**被编译的 `.c` 内容**决定。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:328|所以只有真正变化的模块会重新 Cython 化并编译，其余直接从缓存复制。编译缓存还校验显式编译器、include 和 library 输入内容。两层是链式的：改一个 `.py` 只会让它的 `.c` 和它自己的扩展失效，删掉或改名的模块不会留下会被打包的旧产物（staging 只处理当前源码）。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:362|pip 的 `--platform` / `--python-version` **只影响 wheel 兼容标签**，环境标记（`sys_platform`、`python_full_version` 等）永远按**运行 pip 的那个解释器**求值。|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:367|目标 3.10 + 宿主 3.11 时，bleak 需要 async-timeout（marker: python_full_version < "3.11"）|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:387|打包时会扫描 site-packages 里的原生文件，递归解析依赖并复制缺失库，macOS 上把 install name 改写成 `@loader_path/...` 并重新 ad-hoc 签名。找不到的依赖是**硬错误**（不会静默产出坏包），可用 `[tool.builder.native].exclude` 显式丢弃可选组件。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:513|  `PySide*/`、`PyQt*/` 下的 `examples` 和 `include`；|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:514|- `runtime`：`**/idlelib`、`**/test`、`**/tests`、`**/include`、|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:562|`examples`、`include`、`opengl32sw.dll` 和翻译目录同理。单层的|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:597|`examples`、`include`，未使用 `QtWebEngineCore` 时的 `resources`，以及|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:830|应用侧取资源目录用 `utils.paths.resource_root()`：优先 `BUILDER_HOME/resources`，没有该变量时才回退到"数父目录"。数父目录只对某一天的目录布局成立，launcher 才知道真实答案。`app/resources` 是**可选**的：目录不存在时产物里就没有 `resources/`，调用方要按"可能不存在"处理。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:832|应用名同理只有一个来源：`app/pyproject.toml` 的 `[tool.builder.app].name`（改应用名只改这一行，工作副本与 `app/pyproject.toml.example` 两份都要动，操作步骤与旧产物残留的坑见 README「App 名称」）。打包链由它派生 `.app`/可执行文件/`Info.plist`/Windows 版本资源的名字，并把它编译进 launcher；运行时应用统一调 `utils.paths.app_name()` 读取（先看 `BUILDER_APP_NAME`，开发态没有 launcher 时回读同一个 `pyproject.toml`）。**不要**从 `BUILDER_EXECUTABLE` 或 `argv[0]` 推名字——可执行文件是允许改名的，也不要在应用代码里硬编码第二份。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:869|- 普通源码与纯文档变更不运行完整产物链；路径判断在 scope job 内完成，不使用会让整个必需 workflow 不出现的顶层 paths-ignore。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:915|\| `Unresolved native dependencies` \| 原生依赖闭包里有找不到的库 \| 看清单；可选组件用 `[tool.builder.native].exclude`；自带库放 `app/src` 会被自动纳入 \||CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:923|\| pip 下载大 wheel 超时 \| 默认 15s socket 超时 \| 设 `timeout`/`retries` 或 `BUILDER_PIP_TIMEOUT` \||数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:980|同一 workflow 与 Git ref 保留正在运行的旧任务，并以 `queue: max` 保留最多 100 个 pending；不同 PR/ref 独立。队列满后新任务仍会被平台取消，保留旧任务会增加排队和 runner 使用。Python 3.8–3.15 分别执行导入、全量 pytest 和独立应用副本测试，中文维护检查只在 PYTHON_STABLE 对应行执行一次。Linux 系统构建依赖与 libEGL 合并为一次 apt 安装；原生单元测试、真实 E2E、doctor、打包启动及七目标产物汇总保留。|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:998|根 `pytest.ini` 是唯一配置，`testpaths = tests`。`tests/app/` 保存应用测试和 fake Qt helper，`tests/tools/` 保存基座测试，launcher 专属模块在 `tests/tools/builder/`。根 `tests/conftest.py` 提供固定路径，不导入 builder。分别运行 `python -m pytest tests/app`、`python -m pytest tests/tools`；完整运行 `python -m pytest`。独立应用门禁只复制 app 与 tests/app，不使用缺基座 skip。详见 [测试布局](TEST_LAYOUT.md)。|CI/选择策略,skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:1000|Python 版本覆盖以每版 `pytest tests` 的 JUnit 为证；八版均上传 JUnit、pytest 日志和应用副本日志，保留 90 天（仍受平台/仓库设置约束）。既有平台、可选 GUI、显式 E2E 条件用例的跳过须单列，不能声称八版均已完成真实 E2E。完整原生构建的宿主由 workflow 的 PYTHON_STABLE 单一来源指定，用于验证 OS、架构、目标 runtime 和打包链，不能替代八版宿主单测。构建工具不设独立的版本支持边界；当前 CI 验证 3.8–3.15，不设版本上限，具体版本验收以真实运行证据为准。应用模板省略 `requires-python`；这不意味着任意 Python 都能运行依赖。|版本/依赖,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:1003|Python 新版本接入：从 [actions/python-versions 稳定版清单](https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json) 排除 alpha/beta/rc，仅采用 stable=true 的正式版本。本轮查得最新稳定版 **3.15.2**，显式矩阵为 **3.8、3.9、3.10、3.11、3.12、3.13、3.14、3.15.2**。[Qt6.12 与 Python3.15.2 完整验收](https://github.com/upper-endcomputer/py_upper/actions/runs/46230001006) 的终态与逐版 JUnit 为验收依据。|版本/依赖,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:1005|新增 Python 次版本时只加一条 `matrix.python-version` 项，复用完整测试树、独立应用副本和证据上传；先检查 runner 预编译包，再修复真实兼容问题并验收完整 CI。不要把浮动 `3.x` 放入 develop 必需门禁；若第三方依赖阻塞，先说明包版本和替代方案，再批准升级，不能删腿或允许失败。原生宿主、汇总和注释门禁统一引用 PYTHON_STABLE（本次核实为 3.15.2）；打包目标 runtime 与宿主独立，目标依赖的真实版本限制必须单独审计。历史审计的版本与run链接保留用于复现，不作为当前覆盖说明。|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:1007|本轮限制重审：workflow 的 `PYTHON_STABLE` 是经官方稳定清单核实的唯一精确版本来源，矩阵末项使用 YAML alias，native/aggregate 与注释门禁引用同一值；升级时更新此值并追加新 minor，避免多处漂移。job 超时放宽至托管 runner 的 360 分钟上限。GUI 依赖升级为 PySide6 6.12.0（Essentials 强制匹配 shiboken6 6.12.0），默认 CI 目标跟随 `PYTHON_STABLE`；Windows 3.8 回归仍用 PySide2，x86 仍验证 pyserial/32位工具链，不能声称支持 Qt6 GUI。PySide6 6.12 wheel 要求 Python `>=3.10,<3.16`、macOS ≥14；已接受 Qt6 GUI 产物最低 macOS ≥14；macOS13托管runner已退役，未做实机验证，不声明支持。仅 Qt pin 获准升级，其它依赖约束保持原样。|版本/依赖,数值边界/超时,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:1012|构建宿主当前验证矩阵覆盖 **Python 3.8–3.15.2**，各版本执行完整测试树与独立应用副本。项目声明已取消 3.8 下限，但固定的 `Cython>=3.1,<3.3` 要求 Python ≥3.8，因此 **Python 3.7 不在支持范围，本轮不追溯支持**。未来若要支持 3.7，需更换 Cython 方案并重新验收，属于尚未批准的独立变更。|版本/依赖,数值边界/超时,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:1022|\| 依赖 Requires-Python \| 固定 Cython 要求 ≥3.8；PySide6/shiboken6 6.12.0 要求 `>=3.10,<3.16`，属于目标 GUI 依赖约束 \||版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:1023|\| Artifact 保留期 \| 公开仓库上限 90 天，仍受平台/仓库设置约束，不是无限保留 \||门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/DEVELOPMENT_GUIDE.md:1024|\| Pending 队列 \| 同一 concurrency group 的 `queue: max` 最多 100 个 pending；满后平台会取消新增排队运行 \||CI/选择策略,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/FILE_MAINTENANCE_INDEX.md:40|\| [app/src/utils/paths.py](../app/src/utils/paths.py) \| 区分源码开发与打包运行的资源路径；安装目录可能只读，不用于保存用户数据。 \| 文件内中文说明 \||CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/OPTIMIZATION_IMPLEMENTATION.md:10|\| P1-01 Cython 缓存 \| 模块绝对路径、应用内声明和头文件内容进入转换键；原生编译键补充编译器、显式 include/library 输入摘要 \| 实际 Cython 3.2.9：仅改 pxd 会重新转换，增量输出与强制重建一致；头文件变更回归 \||CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/OPTIMIZATION_REVIEW.md:93|`wheels.resolution_python()` 原生目标优先目标解释器；交叉目标退回宿主 pip 加目标 tags。项目文档明确写出 marker 仍按宿主求值的限制。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:17|- [x] 全量、应用、基座、独立应用副本与显式 E2E 全绿；不存在新增 skip。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:25|pytest.ini                   testpaths = tests；唯一配置|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:36|没有软链接、转发模块或双重 testpaths。fake Qt helper 仍归应用 conftest，基座测试不依赖它。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:48|要求 exit=0、至少一个 passed、errors=failures=0，禁止缺基座类 skip。副本没有 tools/launcher。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:49|这既防止测试依靠外层目录偷偷运行，也防止 importorskip/require_base 把耦合掩盖为成功。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:52|原 25 个 require_base 调用全部删除。tests/tools 缺基座会正常 import/文件读取报错；不再转换为 skip。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:54|完整仓库原本有基座，require_base 从未造成基线中的 4 个 skip，所以删除它不改变全量通过/跳过数。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:71|默认全量的 4 个 skip（与迁移前原因一致）：|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:81|其他操作系统可能存在平台专属 skip，不能将本机 4 个 skip 数机械套用到所有 CI runner。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:87|\| CMake 与生成契约 \| builder/test_launcher_contract.py；解析真实 CMake、package.py，并实际生成 embedded C++ \| 无编译器也可运行；无 skip；覆盖 Win32 GUI、静态 CRT、HAVE_SNPRINTF、console 开关、三个编译定义、entry/smoke 内容 \| 本轮新增，已接入 Unit tests；尚未推送，因此未在 CI 运行 \||skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:88|\| 路径定位、argv0、PATH/symlink、Unicode、缓存 \| builder/test_launcher_deployment.py；include 真实 PyUpper.cpp 并编译 \| Linux c++ 实跑；不可用缓存路径以普通文件阻断后真实回退；原只读检查断言保留 \| 历史 Unit tests 步骤成功；POSIX symlink 用例在 Windows skip，编译器不可用也有原有 skip，API 步骤结论不足以证明每例无 skip \||CI/选择策略,skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:92|\| 缓存租约及淘汰 \| builder/test_cache_leases.py \| 真实 C++ CacheLease/prune 探针，编译与运行 exit=0 \| 历史 Unit tests 成功，原编译器可用性 skip 条件保留 \||skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT.md:108|Actions API 的步骤 success 不能推出隐藏在 pytest 内的逐用例 skip 清单；完整日志下载 API 本轮返回 HTTP 403：`Must have admin rights to Repository.`；此部分无法自证。|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:128|PASS source removed utils.paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:129|PASS no per-module extension utils.paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:204|PASS packaged source removed utils.paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:205|PASS packaged no per-module extension utils.paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:216|+ /home/agent/shared_workspace/pc/py_upper/runtimes/linux-arm64/3.13.5/bin/python3.13 -m pip download --disable-pip-version-check --only-binary=:all: --prefer-binary --cache-dir /home/agent/shared_workspace/pc/py_upper/.cache/pip --dest /home/agent/shared_workspace/pc/py_upper/build/wheels/linux-arm64 --timeout 120 --retries 10 PySide6==6.12.0|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:217|Collecting PySide6==6.12.0|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:219|Collecting PySide6_Essentials==6.12.0 (from PySide6==6.12.0)|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:221|Collecting PySide6_Addons==6.12.0 (from PySide6==6.12.0)|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:223|Collecting PySide6_WebEngine==6.12.0.140 (from PySide6==6.12.0)|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:225|Collecting PySide6_Pdf==6.12.0.140 (from PySide6==6.12.0)|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:227|Collecting shiboken6==6.12.0 (from PySide6_Essentials==6.12.0->PySide6==6.12.0)|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:341|PASS source removed utils.paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:342|PASS no per-module extension utils.paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:417|PASS packaged source removed utils.paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/TEST_LAYOUT_VERIFICATION.txt:418|PASS packaged no per-module extension utils.paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|docs/benchmarks/reproduce.py:23| row['installed_bytes']=sum(p.stat().st_size for p in exe.parent.rglob('*') if p.is_file())|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|docs/benchmarks/reproduce.py:30|   start=time.perf_counter();p=subprocess.run([str(exe)],env=env,capture_output=True,text=True,timeout=60);values.append(time.perf_counter()-start)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/CMakeLists.txt:10|  message(FATAL_ERROR "BUILDER_PYTHON_INCLUDE is required (PBS target SDK include directory)")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/CMakeLists.txt:56|    # MinGW; the native MSVC build needs it here.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:6|#include "PyUpper.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:7|#include "egg_bundles.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:17|#include <Python.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:18|#include <algorithm>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:19|#include <chrono>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:20|#include <codecvt>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:21|#include <cstdio>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:22|#include <cstdlib>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:23|#include <filesystem>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:24|#include <fstream>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:25|#include <iostream>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:26|#include <locale>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:27|#include <memory>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:28|#include <stdexcept>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:29|#include <string>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:30|#include <utility>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:31|#include <vector>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:33|#include <io.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:34|#include <windows.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:36|#include <dlfcn.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:37|#include <unistd.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:38|#include <fcntl.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:39|#include <sys/file.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:42|#include <CoreFoundation/CoreFoundation.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:43|#include <mach-o/dyld.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:118|    if (n <= 0) throw std::runtime_error("UTF-8 conversion failed");|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:157|// Environment paths use the same Unicode representation as the filesystem.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:345|// The egg loader and the key it needs. Both are null/empty in a launcher built|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:346|// without an egg, which makes the bootstrap skip installation entirely.|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:358|// The key cannot be absent from the binary: the loader needs it to decrypt the|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:377|        key[i * 2] = digits[byte >> 4];|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:403|    fs::path directory = length > 0 ? fs::path(buffer.substr(0, length)) : fs::path(L".");|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:433|                if (c < 0x20 \|\| c == 0x7f) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:517|# The launcher exports the bundle paths through SetEnvironmentVariableW on|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:657|        if (handle >= 0 && flock(handle, (exclusive ? LOCK_EX : LOCK_SH) \| LOCK_NB) != 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:662|    bool valid() const { return handle >= 0; }|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:755|    if (!lease->valid()) return "Bundle cache is being cleaned; retry startup";|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:943|        // which does not include the loaded DLL's own directory. Point the|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:1165|        // filesystem codec is ASCII on Linux, even though our paths are UTF-8.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.cpp:1266|        return rc ? (rc < 0 ? 1 : rc) : frc;|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.h:7|#include <string>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/PyUpper.h:8|#include <vector>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:27|#include "sha3.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:29|#include <cstddef>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:30|#include <cstdint>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:31|#include <filesystem>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:32|#include <fstream>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:33|#include <iterator>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:34|#include <limits>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:35|#include <set>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:36|#include <string>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:37|#include <vector>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:75|        if (high < 0 \|\| low < 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:79|        key.push_back(static_cast<std::uint8_t>((high << 4) \| low));|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:81|    if (key.size() < 16) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:92|            static_cast<std::uint16_t>(data[offset + 1] << 8);|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:100|            (static_cast<std::uint32_t>(data[offset + 1]) << 8) \||数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:101|            (static_cast<std::uint32_t>(data[offset + 2]) << 16) \||数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:102|            (static_cast<std::uint32_t>(data[offset + 3]) << 24);|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:138|        text.push_back(digits[bytes[i] >> 4]);|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:239|    if (size < 0 \|\| size > (std::numeric_limits<std::streamsize>::max)() \|\||数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:267|    if (payload.size() >= 22) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/egg_bundles.h:269|        const std::size_t first = last > 0xffff ? last - 0xffff : 0;|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/main.cpp:6|#include "PyUpper.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/main.cpp:7|#include <string>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/main.cpp:8|#include <vector>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/main.cpp:11|#include <windows.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/main.cpp:23|    if (size <= 0) return std::string();|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/main.cpp:32|    args.reserve(argc > 0 ? (size_t)argc : 0);|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/main.cpp:58|    args.reserve(argc > 0 ? (size_t)argc : 0);|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:14|// needs both the stream and a plain digest before CPython exists. This is a|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:23|#include <cstddef>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:24|#include <cstdint>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:25|#include <cstring>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:67|    for (int round = 0; round < 24; ++round) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:69|        for (int i = 0; i < 5; ++i) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:72|        for (int i = 0; i < 5; ++i) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:74|            for (int j = 0; j < 25; j += 5) state[j + i] ^= delta;|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:78|        for (int i = 0; i < 24; ++i) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:85|        for (int j = 0; j < 25; j += 5) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:86|            for (int i = 0; i < 5; ++i) columns[i] = state[j + i];|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:87|            for (int i = 0; i < 5; ++i) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:104|        while (length > 0 && (position_ % 8) != 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:113|        while (length >= 8) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:123|        while (length > 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:145|        while (length > 0 && (position_ % 8) != 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:155|        while (length >= 8) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|launcher/src/sha3.h:165|        while (length > 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|pytest.ini:3|testpaths = tests|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:22|    from utils import paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:24|    monkeypatch.delenv(paths.BUNDLE_HOME_ENV, raising=False)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:25|    assert paths.bundle_home() is None|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:26|    assert paths.resource_root() == Path(paths.__file__).resolve().parents[2] / "resources"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:28|    monkeypatch.setenv(paths.BUNDLE_HOME_ENV, str(tmp_path))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:29|    assert paths.bundle_home() == tmp_path.resolve()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:30|    assert paths.resource_root() == tmp_path.resolve() / "resources"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:37|    from utils import paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:39|    monkeypatch.delenv(paths.BUNDLE_HOME_ENV, raising=False)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:40|    monkeypatch.delenv(paths.APP_NAME_ENV, raising=False)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:41|    monkeypatch.setattr(paths, "__file__", "built-in")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:42|    monkeypatch.setattr(paths.sys, "executable", str(tmp_path / "Upper.exe"))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:44|    assert paths._module_file() is None|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:45|    assert paths._project_root() is None|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:46|    assert paths._declared_app_name() is None|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:47|    assert paths.app_name() == paths._DEFAULT_APP_NAME|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:48|    assert paths.resource_root() == tmp_path.resolve() / "resources"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:53|    from utils import paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:61|    module = project.parent / "src" / "utils" / "paths.py"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:64|    monkeypatch.setattr(paths, "__file__", str(module))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:66|    assert paths._declared_app_name() == "Real App"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:78|    pytest.importorskip("PySide6.QtWidgets", reason="PySide6 is only required for the packaged application")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:91|    from utils import paths|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:96|    monkeypatch.setattr(paths, "_project_root", lambda: tmp_path)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:97|    monkeypatch.delenv(paths.APP_NAME_ENV, raising=False)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:98|    assert paths.app_name() == "Copied App"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:102|    assert paths.app_name() == "Local App"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_app.py:114|    shutil.copytree(source / "src", copied / "src", ignore=shutil.ignore_patterns("__pycache__"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_mvvm.py:269|    bundle. mvvm_bootstrap is the one module that needs Qt, hence the fake.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_mvvm.py:276|    for path in sorted((SRC / "mvvm").rglob("*.py")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_mvvm.py:281|    assert len(imported) >= 8|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_mvvm_example.py:447|        capture_output=True, text=True, timeout=10,|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_qt_compat.py:149|    for path in sorted(src.rglob("*.py")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/app/test_qt_compat.py:178|    for path in sorted(src.rglob("*.py")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_cache_leases.py:22|    source.write_text('''#include "PyUpper.cpp"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_cache_leases.py:41|    include = sysconfig.get_path('include')|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_cache_leases.py:48|            pytest.skip(str(exc))|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_cache_leases.py:50|                   '/I' + include, '/I' + str(launcher), str(source),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_cache_leases.py:55|            pytest.skip('C++ compiler unavailable')|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_cache_leases.py:56|        command = [compiler, '-std=c++17', '-I' + include, '-I' + str(launcher), str(source), '-o', str(output)]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_cache_leases.py:61|                                text=True, errors='replace', timeout=timeout)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_contract.py:25|    generated = package.write_embedded_source(tmp_path, config.TARGETS['linux-arm64']).read_text(encoding="utf-8")|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_contract.py:27|    assert package.smoke_source(config.TARGETS['linux-arm64']) in generated|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:43|        capture_output=True, timeout=10,|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:60|    root = tmp_path_factory.mktemp("launcher-paths") / "安装 目录"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:65|        '#include "PyUpper.cpp"\n'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:75|    include = sysconfig.get_path("include")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:83|            pytest.skip(f"MSVC is required to compile the launcher probe: {exc}")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:84|        command = [compiler, "/nologo", "/std:c++17", "/EHsc", "/utf-8", "/I" + include,|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:90|            pytest.skip("C++ compiler required for launcher deployment checks")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:91|        command = [compiler, "-std=c++17", "-I" + include, "-I" + str(launcher),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:95|    subprocess.run(command, env=env, cwd=root, check=True, capture_output=True, timeout=30)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:103|        capture_output=True, text=True, encoding="utf-8", check=True, timeout=10,|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:108|@pytest.mark.skipif(os.name == "nt", reason="POSIX PATH lookup and symlink entry")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:118|        text=True, encoding="utf-8", check=True, timeout=10,|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:141|        text=True, encoding="utf-8", check=True, timeout=10,|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:174|    source.write_text('#include "PyUpper.cpp"\n'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:178|    cmd = ['c++', '-std=c++17', '-I' + sysconfig.get_path('include'), '-I' + str(launcher), str(source), '-ldl', '-o', str(binary)]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_launcher_deployment.py:193|    stub.write_text('#include "PyUpper.h"\nint PyUpper::run(const std::vector<std::string>&) { return 37; }\n')|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:35|    probe.write_text('''#include <cstdlib>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:36|#include <cstring>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:37|#include <cstdio>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:38|#include <cstdint>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:47|#include <strings.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:95|            pytest.skip(str(exc))|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:100|            pytest.skip('C++ compiler unavailable')|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:104|        result = subprocess.run(command, cwd=tmp_path, env=env, capture_output=True, text=True, errors='replace', timeout=30)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:114|    probe.write_text('''#include <cstdlib>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:115|#include <cstring>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:116|#include <cstdint>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_memimporter_lifetime.py:134|#define HIWORD(value) ((uintptr_t(value) >> 16) & 0xffff)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_startup_bytecode.py:13|from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_startup_bytecode.py:18|    target = TARGETS['linux-arm64']|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_startup_bytecode.py:45|    monkeypatch.setattr(package, 'host_target', lambda: TARGETS['linux-x86_64'])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/builder/test_startup_bytecode.py:50|    package._precompile_linux_stdlib(tmp_path, TARGETS['linux-arm64'])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_app_contract.py:20|        return subprocess.check_output([sys.executable, "-c", "from utils.paths import app_name; print(app_name())"], env=env, text=True).strip()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_app_contract.py:38|    project.write_text('[project]\nname = "copied-product"\nversion = "1.0"\n[tool.builder]\nentry = "product/start.py"\n[tool.builder.app]\nname = "Copied Product"\nidentifier = "org.example.copied"\n', encoding="utf-8")|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_audit_regressions.py:32|    assert delay == 2.0|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_audit_regressions.py:98|@pytest.mark.skipif(not hasattr(tarfile, 'data_filter'), reason='Python lacks safe tar extraction')|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:24|    with pytest.raises(RuntimeError, match=r"Cython>=3.1,<3.3 requires Python 3.8"):|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:83|    The 3.8 leg must fail here, not only in the matrix.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:99|        for path in sorted(package.rglob("*.py")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:193|    tail = toolchain._output_tail("\n".join(f"line {index}" for index in range(100)), limit=3)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:238|    exclude = data["tool"]["builder"]["native"]["exclude"]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:239|    assert "PySide6/vccorlib140.dll" in exclude|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:240|    assert "shiboken6/vccorlib140.dll" in exclude|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:241|    assert "PySide2/vccorlib140.dll" in exclude|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:242|    assert "shiboken2/vccorlib140.dll" in exclude|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:264|    exclude = data["tool"]["builder"]["native"]["exclude"]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:265|    assert "PySide6/ucrtbase.dll" in exclude|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:266|    assert "shiboken6/ucrtbase.dll" in exclude|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:267|    assert "PySide2/ucrtbase.dll" in exclude|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:268|    assert "shiboken2/ucrtbase.dll" in exclude|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:290|    shape the trigger policy uses -- ``<trigger>:`` with an optional ``branches``|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:309|        elif indent == 4 and stripped.startswith("branches:") and current is not None:|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:310|            inline = stripped[len("branches:") :].strip()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:316|                raise AssertionError(f"unreadable `branches:` value in: {line!r}")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:317|        elif indent == 4 and stripped.startswith("tags:") and current == "push":|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:318|            assert stripped == "tags: ['v*']"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:331|    Only develop runs the matrix, and it runs it on the way in.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:333|    Development happens on feature_* / fix_* branches cut from develop and|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:347|    assert "    tags: ['v*']" in text|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:352|    """验证 CI 保留历史 Windows 运行时的实际构建及稳定版默认目标。|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:358|    Keep one real Windows package build on Python 3.8.10; a 3.13-only matrix|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:366|    assert "BUILDER_CI_RUNTIME_PYTHON: ${{ matrix.runtime-python \|\| env.PYTHON_STABLE }}" in text|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:367|    assert "dependencies: '[\"PySide2==5.15.2.1\"]'" in text|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:382|    is the only thing keeping those paths out of the editor's view, so dropping|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:394|    search = settings["search.exclude"]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:418|    ``os.path.relpath`` raises ValueError when the two paths are on different|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:444|version = "1.2.3"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:454|python = "3.13.5"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:550|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:552|    assert set(TARGETS) == {|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:556|    assert TARGETS["windows-arm64"].triple == "aarch64-pc-windows-msvc"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:557|    assert TARGETS["macos-arm64"].primary_wheel_platform == "macosx_13_0_arm64"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:561|    assert TARGETS["linux-x86_64"].wheel_platforms == ("manylinux_2_17_x86_64",)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:563|    assert TARGETS["linux-x86_64"].wheel_platforms == ("manylinux_2_39_x86_64", "manylinux_2_34_x86_64")|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:564|    assert TARGETS["linux-arm64"].wheel_platforms == ("manylinux_2_39_aarch64", "manylinux_2_34_aarch64")|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:565|    assert TARGETS["linux-x86_64"].primary_wheel_platform == "manylinux_2_39_x86_64"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:593|    from builder.config import TARGETS, target_extension_suffix|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:595|    assert target_extension_suffix(TARGETS["windows-x86_64"], "3.13", "cp313") == ".cp313-win_amd64.pyd"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:596|    assert target_extension_suffix(TARGETS["macos-arm64"], "3.13", "cp313") == ".cpython-313-darwin.so"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:597|    assert target_extension_suffix(TARGETS["linux-x86_64"], "3.13", "cp313") == ".cpython-313-x86_64-linux-gnu.so"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:607|    derives on its own is the host's: utils/paths.cp313-win_amd64.pyd. The|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:619|    source = APP / "src" / "utils" / "paths.py"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:622|        include=tmp_path / "include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:652|    for relative in ("main.py", "application.py", "utils/paths.py", "mvvm/__init__.py"):|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:657|    monkeypatch.setattr(application_build, "cython_config", lambda: {"include": ["*"], "exclude": []})|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:663|    assert "utils.paths" in modules|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:666|    # while setuptools still needs the __init__ extension path and entry point.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:681|        stdout = "3.13\n"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:697|    assert config.pip_transfer_args() == ["--timeout", "120", "--retries", "10"]|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:699|    monkeypatch.setattr(config, "dependency_config", lambda: {"timeout": 300, "retries": 3})|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:700|    assert config.pip_transfer_args() == ["--timeout", "300", "--retries", "3"]|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:704|    assert config.pip_transfer_args() == ["--timeout", "45", "--retries", "10"]|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:712|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:714|    target = TARGETS["macos-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:730|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:732|    target = TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:735|    monkeypatch.setattr(wheels, "host_target", lambda: TARGETS["macos-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:744|    from builder.application_build import _supported_cython|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:746|    assert _supported_cython("3.1.6")|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:747|    assert _supported_cython("3.2.4")|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:748|    assert not _supported_cython("3.0.12")|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:816|    if installed_version == "3.0.12":|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:850|@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no POSIX execute bits")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1064|    from builder.config import TARGETS, app_name|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1067|    monkeypatch.setattr(package, "resolve_target_python", lambda target: SimpleNamespace(include_dir=tmp_path / "include"))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1079|    package.build_launcher(TARGETS["macos-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1104|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1107|    for target in TARGETS.values():|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1113|    monkeypatch.setattr(package, "resolve_target_python", lambda target: SimpleNamespace(include_dir=tmp_path / "include"))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1128|    package.build_launcher(TARGETS["windows-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1152|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1155|    monkeypatch.setattr(package, "resolve_target_python", lambda target: SimpleNamespace(include_dir=tmp_path / "include"))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1169|    package.build_launcher(TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1213|    from builder.config import TARGETS, entry_module, entry_source|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1219|    target = TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1283|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1287|    target = TARGETS["macos-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1399|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1403|    target = TARGETS["macos-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1498|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1506|    assert verify_arch(universal, TARGETS["macos-arm64"]).arch == "universal"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1598|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1604|    assert verify_arch(arm64ec, TARGETS["windows-arm64"]).arch == "arm64ec"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1610|        verify_arch(x64, TARGETS["windows-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1614|        verify_arch(arm64ec, TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1621|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1627|    assert verify_arch(deep, TARGETS["windows-arm64"]).arch == "arm64ec"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1633|    The guard's message must point at the exclude list, not at the guard.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1640|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1646|        verify_arch(foreign, TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1649|    assert "[tool.builder.native].exclude" in message|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1722|    from builder.config import RuntimeSpec, TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1725|    target = TARGETS["linux-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1729|    (sdk / "include").mkdir()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1731|    (sdk / "include" / "Python.h").write_text("", encoding="utf-8")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1739|        "include_dir": sdk / "include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1771|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1773|    target = TARGETS["macos-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1805|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1808|    target = TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1813|    include = sdk / "install" / "include"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1814|    include.mkdir(parents=True)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1820|        include_dir=include,|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1821|        python_major_minor="3.13",|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1887|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1901|    include = sdk / "install" / "include"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1902|    include.mkdir(parents=True)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1922|        target = TARGETS[key]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1925|            include_dir=include,|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1926|            python_major_minor="3.8",|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1942|    # snprintf is a correction every Windows target needs; the pointer width is|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1960|    target = config.TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1963|    include = sdk / "install" / "include"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1964|    include.mkdir(parents=True)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1965|    (include / "Python.h").write_text("", encoding="utf-8")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1976|        "include_dir": str(include),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:1983|    assert resolved.include_dir == include|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2000|    open the library once a symbol needs it, so an empty translation unit|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2009|    include = "#include <Python.h>"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2011|    assert include in source, "the launcher includes Python.h to declare the C-API"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2012|    assert source.index(guard) < source.index(include), (|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2013|        "pyconfig.h reads the switch, so it must be defined before the include"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2017|        pytest.skip("the auto-link pragma belongs to the Windows pyconfig.h")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2024|        pytest.skip(f"MSVC is required to preprocess the launcher translation unit: {exc}")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2025|    include_dir = sysconfig.get_path("include")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2042|    control_source.write_text("#include <Python.h>\n", encoding="utf-8")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2074|        pytest.skip("handle inheritance for GUI-subsystem children belongs to Windows")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2081|        pytest.skip(f"MSVC is required to compile the probe: {exc}")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2085|        "#include <stdio.h>\n"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2086|        "#include <windows.h>\n"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2133|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2136|    target = TARGETS["macos-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2137|    include = tmp_path / "sdk" / "include" / "python3.10"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2138|    include.mkdir(parents=True)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2139|    target_python = SimpleNamespace(include_dir=include, extension_suffix=".cpython-310-darwin.so")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2172|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2177|    target = TARGETS["macos-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2225|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2239|    lock.write_lock(TARGETS["linux-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2284|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2286|    target = TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2304|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2307|    assert deps._system_dependency("python3.dll", TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2308|    assert deps._system_dependency("PYTHON3.DLL", TARGETS["windows-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2309|    assert not deps._system_dependency("python3.dll", TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2310|    assert not deps._system_dependency("python3.dll", TARGETS["macos-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2364|    # error rather than something to skip silently.|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2377|    unreadable" the same way, WinError 5, so the retry logic separates them by|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2407|        if len(renames) < 3:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2496|    from builder.config import TARGETS, publish_dir|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2507|    target = TARGETS["macos-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2536|    assert list((out / "Contents" / "Resources").glob("*.int")) == []|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2610|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2626|    tc = toolchain.ensure_zig(TARGETS["windows-x86"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2649|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2661|        tc = toolchain.ensure_zig(TARGETS[key])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_build_tool_compat.py:2667|    assert toolchain.windows_gnu_cpython_defines(TARGETS["windows-x86"]) == ("-DHAVE_SNPRINTF",)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:11|from builder.config import TARGETS, runtime_spec|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:15|    assert TARGETS["windows-x86"].triple == "i686-pc-windows-msvc"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:16|    assert runtime_spec(TARGETS["linux-x86_64"]).abi_tag.startswith("cp")|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:26|    assert set(TARGETS) == {|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:53|    from builder.config import TARGETS, target_extension_suffix|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:55|    assert target_extension_suffix(TARGETS["windows-x86_64"], "3.13", "cp313") == ".cp313-win_amd64.pyd"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:56|    assert target_extension_suffix(TARGETS["linux-x86_64"], "3.13", "cp313") == ".cpython-313-x86_64-linux-gnu.so"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:57|    assert target_extension_suffix(TARGETS["linux-arm64"], "3.13", "cp313") == ".cpython-313-aarch64-linux-gnu.so"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:58|    assert target_extension_suffix(TARGETS["macos-arm64"], "3.13", "cp313") == ".cpython-313-darwin.so"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:59|    assert target_extension_suffix(TARGETS["macos-x86_64"], "3.13", "cp313") == ".cpython-313-darwin.so"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:76|    assert TARGETS['windows-x86_64'].python_tag == tag|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_config.py:87|    target = SimpleNamespace(sdk_root=tmp_path, include_dir=tmp_path / 'include', python_major_minor='3.13')|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_cython_dependencies.py:17|    """用实际 Cython 验证外部 include 内容改变使缓存失效且增量结果等于全量生成。"""|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_cython_dependencies.py:18|    cython = pytest.importorskip('Cython')|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_cython_dependencies.py:19|    if not pb._supported_cython(cython.__version__):|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_cython_dependencies.py:20|        pytest.skip('requires a supported Cython version')|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_cython_dependencies.py:25|    src.with_suffix('.pxd').write_text('include "../../external declaration.pxi"\n')|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_doctor.py:30|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_doctor.py:36|    assert build._doctor(TARGETS["linux-x86_64"]) == 1|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_doctor.py:42|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_doctor.py:50|    assert build._doctor(TARGETS["linux-x86_64"]) == 0|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_doctor.py:56|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_doctor.py:69|    assert build._doctor(TARGETS["linux-x86_64"]) == 1|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:58|        candidates.extend(sorted(Path(str(libdir)).glob("libpython3.*")))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:159|    (sdk / "include").mkdir(parents=True)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:162|    ignore = shutil.ignore_patterns("site-packages", "__pycache__")|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:166|        dlls = list(Path(sys.executable).parent.glob(f"python{digits}.dll"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:167|        dlls += list(Path(sys.executable).parent.glob("vcruntime140*.dll"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:219|    shutil.copytree(Path(sysconfig.get_path("include")), sdk / "include" / f"python{major_minor}", symlinks=True, ignore=ignore)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:234|        "include_dir": f"include/python{major_minor}",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:257|            pytest.skip("cl.exe is required to build the app-native DLL fixture")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:267|        for leftover in native.glob("*.obj"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:273|        pytest.skip("a host C compiler is required for the app-native fixture")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:299|    make_wheel(wheel_dir, requires_dist="demo-native==1.0.0")|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:315|        ignore=shutil.ignore_patterns(".git", ".cache", ".tmp", "build", "dist", "runtimes", "__pycache__", ".pytest_cache"),|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:349|        'dependencies = ["demo-pkg==1.0.0", "demo-native==1.0.0"]',|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:364|        '    assert version("demo-pkg") == "1.0.0"\n'|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:451|            for path in copied.rglob("*") if path.is_file() or path.is_symlink()|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:457|        for path in [copied, *copied.rglob("*")]:|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:473|                text=True, encoding="utf-8", timeout=60, **options,|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:484|@pytest.mark.skipif(os.environ.get("BUILDER_E2E") != "1", reason="set BUILDER_E2E=1 to run the full local build E2E")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:505|        assert sorted(wheel_manifest["requirements"]) == ["demo-native==1.0.0", "demo-pkg==1.0.0"]|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_e2e_local.py:523|@pytest.mark.skipif(os.environ.get("BUILDER_E2E") != "1", reason="set BUILDER_E2E=1 to run the full local build E2E")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:386|        input=egg_loader_source(), capture_output=True, text=True, timeout=10,|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:403|    assert not list(root.parent.glob(".egg-*"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:429|    assert not list(cache.glob(".egg-*"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:674|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:679|    disabled = write_embedded_source(tmp_path / "off", TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:686|    enabled = write_embedded_source(tmp_path / "on", TARGETS["windows-x86_64"], config)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:908|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:910|        site, ["pkg/mod.py", "builder_bundles/bundle.so"], TARGETS["macos-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:932|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_egg.py:933|    application_build.strip_packed_extensions(site, ["builder_bundles/bundle.so"], TARGETS["macos-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:22|from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:121|    target = TARGETS["linux-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:122|    include = tmp_path / "sdk" / "include"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:123|    include.mkdir(parents=True)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:124|    target_python = SimpleNamespace(include_dir=include, extension_suffix=".cpython-310-x86_64-linux-gnu.so")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:185|    target = TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:190|    include = sdk / "install" / "include"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:191|    include.mkdir(parents=True)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:194|        include_dir=include,|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:195|        python_major_minor="3.13",|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:237|    assert config.build_jobs() >= 1|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_incremental_build.py:245|    assert config.build_jobs() >= 1|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_manifest.py:8|from builder.config import RuntimeSpec, TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_manifest.py:14|    target = TARGETS["linux-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_manifest.py:16|    runtime.mkdir(); (sdk / "bin").mkdir(parents=True); (sdk / "include").mkdir()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_manifest.py:18|    (sdk / "include" / "Python.h").write_text("", encoding="utf-8")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_manifest.py:20|    data = build_manifest(spec, {"python":"3.13.5","python_tag":"cp313","python_platform_tag":"manylinux_2_17_x86_64","python_executable":sdk/"bin/python3.13","include_dir":sdk/"include"})|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:18|from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:44|    ("directory", {"_root": ["main"], "pkg": ["pkg.a", "pkg.sub.b"], "utils": ["utils.paths"]}),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:45|    ("all", {"_all": ["main", "pkg.a", "pkg.sub.b", "utils.paths"]}),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:58|        _source(app_root, "utils/paths.py"),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:63|    assert {group: [application_build.module_name(path) for path in paths]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:64|            for group, paths in groups.items()} == expected|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:99|    inputs, register = application_build.prepare_merged_group(TARGETS["linux-x86_64"], "_all", [first, second], generated)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:122|        tmp_path / "include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:136|    target = TARGETS["linux-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:137|    include = tmp_path / "sdk" / "include"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:138|    include.mkdir(parents=True)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:139|    target_python = SimpleNamespace(include_dir=include, extension_suffix=".cpython-313-x86_64-linux-gnu.so")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:198|    assert application_build.build_target_extensions(TARGETS["linux-x86_64"], [marker, leaf]) == []|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:203|@pytest.mark.skipif(shutil.which("c++") is None, reason="no C++ compiler")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:220|        '#include "egg_bundles.h"\n'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:221|        '#include <iostream>\n'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:242|    include = Path(__file__).parents[2] / "launcher" / "src"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:245|        [shutil.which("c++"), "-std=c++17", "-I" + str(include), str(source), "-o", str(binary)],|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:280|    monkeypatch.setattr(verify, "runtime_spec", lambda target: SimpleNamespace(major_minor="3.13", abi_tag="cp313"))|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_merged_build.py:285|    target = TARGETS["macos-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:17|from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:130|    target = TARGETS["linux-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:145|    monkeypatch.setattr(deps, "host_target", lambda: TARGETS["linux-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:147|    assert deps.linux_host_libraries(TARGETS["linux-x86_64"]) == {}|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:155|    result = bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:169|    result = bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:197|@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="requires native ELF tools")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:204|        pytest.skip("requires cc, patchelf and readelf")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:221|                        "-Wl,-soname," + output.name, "-o", str(output)], check=True, timeout=10)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:230|    subprocess.run([sys.executable, "-I", "-c", script, str(owner)], check=True, cwd=tmp_path, timeout=10)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:245|    assert bundle._native_files(tmp_path, TARGETS["linux-x86_64"]) == sorted(expected)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:258|    assert bundle._native_files(tmp_path, TARGETS["linux-x86_64"]) == []|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:259|    assert bundle._native_files(tmp_path, TARGETS["macos-arm64"]) == [macho_library]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:277|    assert verify_arch(library, TARGETS["macos-arm64"]).arch == "universal"|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:278|    found = bundle._native_files(tmp_path, TARGETS["macos-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:286|    assert bundle._native_files(tmp_path, TARGETS["macos-arm64"]) == []|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:295|        bundle.bundle_native_dependencies(closure_workspace, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:318|    e2e._complete_linux_runtime(runtime, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:335|        e2e._complete_linux_runtime(tmp_path, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:343|    result = deps.scan_tree(tmp_path, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:350|@pytest.mark.skipif(os.name == "nt", reason="symlink creation needs Windows developer mode")|CI/选择策略,skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:362|@pytest.mark.skipif(os.name == "nt", reason="symlink creation needs Windows developer mode")|CI/选择策略,skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:372|        bundle.bundle_native_dependencies(alias, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:389|        bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:401|    result = bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:410|@pytest.mark.skipif(os.name == "nt", reason="symlink creation needs Windows developer mode")|CI/选择策略,skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:423|    result = bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:446|        bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:455|    assert not deps._system_dependency(name, TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:457|        bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:472|    assert bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"]) == []|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:481|    assert bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"]) == []|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:482|    assert not deps._system_dependency("mscms.dll", TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:485|        bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:494|    result = bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:507|        bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:517|        bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:520|    assert bundle.bundle_native_dependencies(root, TARGETS["windows-x86_64"]) == []|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_native_deployment.py:553|        bundle.bundle_native_dependencies(root, TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_optimization_fixes.py:11|from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_optimization_fixes.py:39|    result = package.write_release_manifest(TARGETS['linux-x86_64'])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_optimization_fixes.py:63|    target = TARGETS['macos-arm64']|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_optimization_fixes.py:98|    include = tmp_path / 'include'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_optimization_fixes.py:99|    include.mkdir()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_optimization_fixes.py:100|    header = include / 'example.h'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_optimization_fixes.py:104|    cmd = ['missing-compiler', '-I' + str(include), str(source), '-o', str(output)]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_optimization_fixes.py:145|    write_build_info(tmp_path, TARGETS['macos-arm64'], {})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_package.py:8|from builder.config import TARGETS, project_version|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_package.py:17|    path = write_release_manifest(TARGETS["linux-x86_64"], out)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:27|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:28|    return TARGETS["macos-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:39|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:41|    target = TARGETS[target_name]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:63|            raise urllib.error.HTTPError(url, 403, "API rate limit exceeded", {}, None)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:390|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:391|    return TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:394|def _fake_sdk(root, python_exe: str, include: str) -> None:|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:404|    include_dir = root / include|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:408|        json.dumps({"python_exe": python_exe, "python_paths": {"include": include}}), encoding="utf-8"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:421|    _fake_sdk(root, "install/python.exe", "install/include")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:429|    assert info["include_dir"] == str(root / "install" / "include")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:434|    """验证 SDK 探测也支持 POSIX 的 bin 与版本化 include 目录。"""|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:439|    _fake_sdk(root, "install/bin/python3.11", "install/include/python3.11")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:447|    assert info["include_dir"] == str(root / "install" / "include" / "python3.11")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:551|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:554|        asset = windows_embed_asset(TARGETS[f"windows-{arch}"], "3.13.5")|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:562|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:564|    target = TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:596|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:609|        runtime.ensure_windows_embed_runtime(TARGETS["windows-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:619|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:621|    target = TARGETS["windows-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:631|    with pytest.raises(RuntimeError, match="3.11.13.*no official embeddable ZIP.*windows-arm64"):|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:645|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:647|    target = TARGETS["macos-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:677|    include = tmp_path / 'install/include/python3.13'|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:678|    include.mkdir(parents=True)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:679|    (include / 'Python.h').touch()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_pbs.py:682|    assert _sdk_include(tmp_path, {'python_paths': {'include': 'install/include/python3.13'}}) == include|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:15|from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:200|        pytest.skip(f"application shim {QT_COMPAT_MODULE} is not present")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:245|    counters = prune(site, TARGETS["macos-arm64"], {"QtWidgets", "QtGui", "QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:247|    assert counters and counters["bytes"] > 0|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:260|    # an image format that needs a Qt module the app never imports goes too|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:293|    counters = prune(site, TARGETS["windows-x86_64"], {"QtWidgets", "QtGui", "QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:295|    assert counters and counters["bytes"] > 0|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:297|    # images that closure needs|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:319|    # an image format that needs a Qt module the app never imports goes too|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:357|    prune(site, TARGETS["windows-x86_64"], {"QtWidgets", "QtGui", "QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:395|    counters = prune(site, TARGETS["windows-x86_64"], {"QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:397|    assert counters and counters["files"] >= 2|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:414|    assert qt_prune.configured_modules(TARGETS["macos-arm64"], site) == {"QtWidgets", "QtGui", "QtCore"}|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:423|        qt_prune.configured_modules(TARGETS["macos-arm64"], tmp_path)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:451|        qt_prune.configured_modules(TARGETS["macos-arm64"], site)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:465|    assert qt_prune.configured_modules(TARGETS["macos-arm64"], site) is None|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:481|    assert prune(tmp_path / "site-packages", TARGETS["macos-arm64"]) is None|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:492|    assert prune(site, TARGETS["macos-arm64"]) is None|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:501|    It needs PYTHONPATH (the staged payload) and PYTHONDONTWRITEBYTECODE, but|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:528|    closure = qt_prune._runtime_closure(site, TARGETS["macos-arm64"], {"QtWidgets"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:558|    _touch(pyside / "include" / "QtWidgets" / "qwidget.h")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:564|    counters = prune(site, TARGETS["windows-x86_64"], {"QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:566|    assert counters and counters["bytes"] > 0|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:568|    assert not (pyside / "include").exists()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:585|    _touch(pyside / "include" / "QtCore" / "qobject.h")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:588|    prune(site, TARGETS["windows-x86_64"], {"QtCore", "QtWebEngineCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:591|    assert not (pyside / "include").exists()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:660|    _touch(package / "Qt6" / "include" / "QtCore" / "qobject.h")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:671|    counters = prune(site, TARGETS["windows-x86_64"], {"QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:673|    assert counters and counters["bytes"] > 0|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:679|    assert not (package / "Qt6" / "include").exists()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:687|    shiboken signature directory. ``docs`` alone is ~1.9 MB, and ``.lib`` files|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:706|    prune(site, TARGETS["windows-x86_64"], {"QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:723|    The POSIX wheel uses ``doc``/``include``/``lib``, not only ``docs``/``.lib``.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:734|    _touch(pyside / "include" / "QtCore" / "qobject.h")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:740|    _touch(shiboken / "include" / "basewrapper.h")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:744|    prune(site, TARGETS["macos-arm64"], {"QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:747|    assert not (pyside / "include").exists()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:750|    assert not (shiboken / "include").exists()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:756|def test_prune_platform_allowlist_spans_every_desktop_layout(tmp_path, monkeypatch):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:762|    macOS and ``libqxcb.so``/``libqwayland-*.so`` on Linux. The allowlist is|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:784|    prune(site, TARGETS["windows-x86_64"], {"QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:797|def test_prune_image_format_allowlist_drops_svg_and_unused_formats(tmp_path, monkeypatch):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:800|    Image plugins are loaded by MIME type, so an allowlist has to name them.|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:818|    prune(site, TARGETS["windows-x86_64"], {"QtCore", "QtGui"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:840|def test_prune_locale_allowlist_keeps_the_requested_translations(|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:853|    prune(site, TARGETS["windows-x86_64"], {"QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:876|    prune(site, TARGETS["windows-x86_64"], {"QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_qt_prune.py:897|            prune(site, TARGETS["windows-x86_64"], {"QtCore"})|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_release.py:12|from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_release.py:19|        release.build_linux_installers(TARGETS['linux-arm64'], ['RPM'])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_release.py:45|    result = release.build_linux_installers(TARGETS['linux-arm64'])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_release.py:66|        release.sign_release(TARGETS[target], 'Test', 'Profile', output=app)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_release.py:70|            release.sign_release(TARGETS[target], 'Test', 'Profile', output=app)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_release.py:111|    assert release.sign_release(TARGETS[target], output=candidate) == 0|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_release.py:124|        release.sign_release(TARGETS['windows-x86_64'], output=tmp_path)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_release.py:138|        release.sign_release(TARGETS['windows-x86_64'], output=tmp_path)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_test_layout.py:12|    paths = subprocess.check_output(['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=ROOT, text=True).splitlines()|CI/选择策略,门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_test_layout.py:13|    disk = {p for p in paths if Path(p).name.startswith('test_') and p.endswith('.py') and (ROOT / p).exists()}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_test_layout.py:17|        assert not list((ROOT / directory).rglob('test_*.py')), directory|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_test_layout.py:41|    (tmp_path / 'app/pyproject.toml').write_text('[project]\nversion = "1.0"\n')|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:24|        "pkg/include/header.h": b"header",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:63|    assert (root / "pkg" / "include" / "header.h").exists()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:93|    assert not (root / "pkg" / "include").exists()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:142|    assert "PySide*/**/include" in policy.site_packages|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:144|    assert "PyQt*/**/include" in policy.site_packages|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:150|    assert "shiboken*/include" in policy.site_packages|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:154|    assert "**/include" in policy.runtime|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:180|        "PySide6/Qt/include/QtCore/qobject.h": b"header",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:187|        "shiboken6/include/shiboken.h": b"header",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:203|    assert not (root / "PySide6" / "Qt" / "include").exists()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:210|    assert not (root / "shiboken6" / "include").exists()|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:326|    assert discovered[0].version == "1.2.3"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:328|    assert metadata.version("trim-metadata-demo") == "1.2.3"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:396|        "PySide2/include/QtCore/qobject.h",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:404|        "PySide6/Qt/include/QtCore/qobject.h",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:411|        "PyQt6/Qt6/include/QtCore/qobject.h",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:447|        "include/python3.13/Python.h",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_trim.py:519|    assert "PyQt*/**/include" in GLOBAL_SITE_PACKAGES|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:17|    from builder.config import TARGETS, runtime_spec, target_extension_suffix|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:21|    target = TARGETS["linux-arm64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:89|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:90|    assert smoke.smoke_modules(TARGETS["linux-x86_64"]) == ["PySide6", "main"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:96|    from builder.config import TARGETS, runtime_spec|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:98|    target = TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:120|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:122|    target = TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:141|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:154|        checks = verify._verify_egg_native_dependencies(archive, TARGETS["windows-x86_64"], tmp_path / "runtime")|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:165|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_verify.py:176|    target = TARGETS["windows-x86_64"]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:18|def make_wheel(root: Path, name="demo_pkg", version="1.0.0", payload="ok", requires_dist: str \| None = None) -> Path:|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:142|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:144|    args = _pip_args(TARGETS["macos-arm64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:146|    assert platforms == list(TARGETS["macos-arm64"].wheel_platforms)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:153|    from builder.config import TARGETS|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:157|    args = _pip_args(TARGETS["linux-x86_64"])|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:193|    The MSVC compiler, its Python import library, and the environment it needs.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:204|    reaches: ``fatal error C1083: Cannot open include file: 'io.h'``.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:244|    Command, and the environment it needs, compiling a CPython extension for the host."""|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:248|    include = sysconfig.get_path("include")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:253|                cl, "/nologo", "/LD", "/O2", f"/I{include}", str(source),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:268|    return link + ["-fPIC", "-O2", "-DNDEBUG", f"-I{include}", str(source), "-o", str(binary)], None|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:271|def make_native_wheel(root: Path, name="demo_native", version="1.0.0", platform_tag: str \| None = None) -> Path:|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:281|        '''#include <Python.h>\n\nstatic PyObject *value(PyObject *self, PyObject *args) {\n    (void)self; (void)args;\n    return PyLong_FromLong(42);\n}\n\nstatic PyMethodDef methods[] = {\n    {"value", value, METH_NOARGS, "return 42"},\n    {NULL, NULL, 0, NULL}\n};\n\nstatic struct PyModuleDef module = {PyModuleDef_HEAD_INIT, "demo_native", NULL, -1, methods};\nPyMODINIT_FUNC PyInit_demo_native(void) { return PyModule_Create(&module); }\n''',|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:291|    # A caller may pin the wheel tag to the target platform tags instead of the|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:315|    for leftover in (*root.glob("*.obj"), *root.glob("*.exp"), *root.glob("*.lib")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:327|        # The fixture is a real compiled extension, so it needs a compiler that|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:329|        pytest.skip("a host C compiler is required to build the native wheel fixture")|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:414|    monkeypatch.setattr(wheels, "dependency_specs", lambda: ["demo-pkg==1.0.0"])|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:419|        for dist in site.glob("*.dist-info"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tests/tools/test_wheels.py:428|    assert not list((staging / "site-packages").glob("*.dist-info"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/build.py:16|# --app has to reach config.py before the module-level APP/APP_CONFIG paths are|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/build.py:21|    APP, ROOT, BUILD, DIST, TARGETS, app_name, host_description, host_target, pbs_release,|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/build.py:140|    parser.add_argument("--target", choices=list(TARGETS))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/build.py:150|                        help="remove paths from site-packages; repeatable (relative glob)")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/build.py:152|                        help="never remove matching site-packages paths; repeatable")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/build.py:154|                        help="remove paths from the bundled runtime; repeatable")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/build.py:156|                        help="never remove matching runtime paths; repeatable")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/_vendor/tomli/__init__.py:8|__version__ = "2.2.1"  # DO NOT EDIT THIS LINE MANUALLY. LET bump2version UTILITY DO IT|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/_vendor/tomli/_parser.py:32|# Before mypyc's fix is in, recursion needs to be limited by this library.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/_vendor/tomli/_parser.py:40|# Neither of these sets include quotation mark or backslash. They are|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/_vendor/tomli/_parser.py:769|    # char, so needs to be located after handling of dates and times.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/_vendor/tomli/_parser.py:787|    return (0 <= codepoint <= 55295) or (57344 <= codepoint <= 1114111)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/_vendor/tomli/_re.py:94|# No need to limit cache size. This is only ever called on input|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:26|CYTHON_REQUIREMENT = "Cython>=3.1,<3.3"|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:64|    workers = min(len(tasks), build_jobs())|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:65|    if workers <= 1:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:70|    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:113|    include = [str(x) for x in cfg.get("include", ["*"])]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:114|    exclude = [str(x) for x in cfg.get("exclude", [])]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:117|    for path in sorted(root.rglob("*.py")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:119|        if any(fnmatch.fnmatch(name, pattern) for pattern in include) and not any(fnmatch.fnmatch(name, pattern) for pattern in exclude):|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:143|    return {group: sorted(paths, key=module_name) for group, paths in sorted(groups.items())}|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:183|def _supported_cython(version: str \| None) -> bool:|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:198|    # A usable host installation needs no cache lookup or extra interpreter|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:200|    if _supported_cython(installed):|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:206|    if not _supported_cython(cached):|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:213|        if not _supported_cython(cached):|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:275|    for dependency in sorted((APP / "src").rglob("*")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:297|    """散列显式编译器、include/library 路径内容；仅命令字符串不能检测同路径文件更新。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:299|Content identity of compiler, include trees and explicit link inputs.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:302|    paths = []|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:305|        paths.append(Path(compiler))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:309|            paths.append(Path(value[2:]))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:311|            paths.append(Path(value))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:312|    for path in paths:|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:313|        candidates = sorted(path.rglob("*")) if path.is_dir() else [path]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:327|    ABI suffix, the SDK include directory and the optimization flags, so it is|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:352|    include: Path,|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:370|    digest.update(_command_inputs(["cl", "-I" + str(include), "-L" + str(libdir)]))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:376|    digest.update(str(include).encode())|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:503|            "#include <Python.h>",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:539|    if len(found) > 1:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:579|    for stale in directory.glob("*.c"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:606|            f"-mmacosx-version-min={tc.deployment_target or '11.0'}",|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:660|    include: Path,|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:679|        f"TARGET_INCLUDE={str(include)!r}\n"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:711|    include, libdir, python_lib = windows_import_library(target_python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:727|            f"-I{include}",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:760|    include, libdir, python_lib = windows_import_library(target_python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:780|        key = _merged_native_key(all_inputs, artifact, [tc.compiler, "-I" + str(include), "-L" + str(libdir), suffix, python_lib], env)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:797|        windows_merged_setup_script(include, libdir, [python_lib], stale, suffix),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:829|    include: Path,|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:842|    for a 3.11 runtime would emit utils/paths.cp313-win_amd64.pyd: a name the|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:853|        f"TARGET_INCLUDE={str(include)!r}\n"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:920|    include, libdir, python_lib = windows_import_library(target_python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:938|            f"-I{include}",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:945|        key = _windows_native_key(c_source, artifact, include, libdir, [python_lib], suffix, tc.env)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:955|    keys = [_windows_native_key(generated[source], artifact, include, libdir, [python_lib], suffix, tc.env) for source, artifact, _ in stale]|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:982|    include, libdir, python_lib = windows_import_library(target_python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:1001|        key = _windows_native_key(generated[source], artifact, include, libdir, [python_lib], suffix, env)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:1019|        windows_setup_script(include, libdir, [python_lib], {source: generated[source] for source in stale_sources}, stale_sources, suffix),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:1038|    for cache in list(site.rglob("__pycache__")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:1041|    for path in list(site.rglob("*.pyc")) + list(site.rglob("*.pyo")) + list(site.rglob("*.c")) + list(site.rglob("*.cpp")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/application_build.py:1169|            f"-mmacosx-version-min={tc.deployment_target or '11.0'}",|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:52|# Cython>=3.1,<3.3 requires Python>=3.8 (PyPI metadata); this is a|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:54|CYTHON_MIN_PYTHON = (3, 8)|版本/依赖|自设|基于此前固定系列写死；最新Cython3.3.2外部Requires-Python已是>=3.9，旧常量不能直接当外部事实。|
|tools/builder/config.py:173|TARGETS = {|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:232|    ``os.path.relpath`` raises ``ValueError`` when the two paths live on|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:353|    """规范化当前系统和 CPU 名称；不支持的宿主抛出 RuntimeError。"""|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:374|    return TARGETS[name]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:381|    target = TARGETS.get(name)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:383|        raise SystemExit(f"Unknown target: {name}; available: {', '.join(TARGETS)}")|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:528|    Qt SQL drivers against build-machine absolute paths and references a|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:532|    value = native_config().get("exclude", [])|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:536|        raise RuntimeError("[tool.builder.native].exclude must be an array of glob patterns")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:558|    if parsed < 0:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:570|    download. ``[tool.builder.dependencies].timeout`` / ``.retries`` and the|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:575|    timeout = _positive_int(cfg.get("timeout"), _env_int("BUILDER_PIP_TIMEOUT", PIP_TIMEOUT_DEFAULT), "[tool.builder.dependencies].timeout")|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:576|    retries = _positive_int(cfg.get("retries"), _env_int("BUILDER_PIP_RETRIES", PIP_RETRIES_DEFAULT), "[tool.builder.dependencies].retries")|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:577|    return ["--timeout", str(timeout), "--retries", str(retries)]|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:634|    if actual < CYTHON_MIN_PYTHON:|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:636|            f"Cython>=3.1,<3.3 requires Python {CYTHON_MIN_PYTHON[0]}.{CYTHON_MIN_PYTHON[1]}+; "|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:671|    if (major, minor) < CYTHON_MIN_PYTHON:|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:672|        raise RuntimeError(f"Development Python {major}.{minor} cannot run Cython>=3.1,<3.3 (requires Python>=3.8): {path}")|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:706|        for candidate in root.rglob(name):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:713|    """查找含 Python.h 的 SDK include 目录；无法定位时抛出 RuntimeError。"""|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:715|        sdk_root / "python" / "include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:716|        sdk_root / "python" / "install" / "include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:717|        sdk_root / "include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:718|        sdk_root / "install" / "include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:722|    matches = sorted(p.parent for p in sdk_root.rglob("Python.h"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:725|    raise RuntimeError(f"Target Python include directory not found under {sdk_root}")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:741|    include = Path(str(info.get("include_dir") or ""))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:742|    if not include.exists():|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:743|        include = _find_target_include(sdk_root)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:750|    return TargetPython(target, sdk_root, executable, include, actual, major_minor, abi, suffix)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:770|        return max(1, os.cpu_count() or 1)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:776|        return max(1, os.cpu_count() or 1)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/config.py:777|    if jobs < 0:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:13|ciphertext costs one extra hash pass at ~1.4 ms/MB next to the XOR pass the|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:14|format already needs at ~6.7 ms/MB, which keeps startup inside measurement|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:23|``sys.path``. Both paths run the same source modules from the same archive, so|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:97|        if len(bytes.fromhex(text)) < 16:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:250|            info.external_attr = 0o644 << 16|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:257|        manifest.external_attr = 0o644 << 16|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:331|    ``compiled`` is the set of extension paths this build produced. Everything|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:340|    for path in sorted(root.rglob("*")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:446|    include, libdir, python_lib = windows_import_library(target_python)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg.py:458|        "-I" + str(include),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg_loader.py:22|#             This is the Windows path and needs the py2exe MemoryModule|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg_loader.py:35|# BUILDER_EGG_CACHE_VERIFY=0 to skip it, at the cost of trusting whatever is|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg_loader.py:71|HASH_CHUNK = 1 << 20|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/egg_loader.py:127|    if len(key) < 16:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/fs.py:22|# freshly written payload -- so a tree that cannot be retired yet is a retry,|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/fs.py:27|_BUSY_DELAY = 0.25|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/input_lock.py:22|        for path in sorted(wheel_dir(target).glob("*.whl"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/input_lock.py:115|    actual = {path.name: path for path in wheel_dir(target).glob("*.whl")}|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/manifest.py:120|    for path in sorted((APP / 'src').rglob('*')):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/bundle.py:31|    for path in sorted(site.rglob("*")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/bundle.py:105|        for path in root.rglob("*"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/bundle.py:145|    Wire newly bundled libraries into the existing ELF search paths."""|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/bundle.py:172|        # the default for new paths; no wheel-provided entries are discarded.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/bundle.py:268|            + "\nOptional native payloads can be dropped with [tool.builder.native].exclude "|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/bundle.py:273|    # only adds paths needed by newly bundled libraries and keeps existing ones.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/deps.py:75|        sections_info.append((va, max(raw_size, 1), raw_ptr))|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/deps.py:98|        if end < 0:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/deps.py:118|    return lines[1] if len(lines) >= 2 else None|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/deps.py:284|            for path in root.rglob("*"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:43|_COMPATIBLE_TARGETS = {"arm64ec": frozenset({"arm64"})}|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:59|# ET_EXEC and ET_DYN; exclude relocatable objects and core dumps.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:105|    if len(data) < 16:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:116|    if len(data) < 8:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:121|    if not nfat_arch or len(data) < 8 + nfat_arch * entry_size:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:144|            if start < 8 or size < 4 or start + size > file_size:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:147|            header = stream.read(min(size, 16))|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:164|    if data[:2] == b"MZ" and len(data) >= 0x40:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:179|    if len(data) >= 4:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:191|    if len(data) >= 20 and data[:4] == b"\x7fELF":|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:237|    for path in root.rglob("*"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:263|    " [tool.builder.native].exclude in the application pyproject.toml."|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/native/inspect.py:271|    return arch == target_arch or target_arch in _COMPATIBLE_TARGETS.get(arch, ())|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:15|DEFAULT_TIMEOUT = 45.0|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:17|MAX_BACKOFF = 20.0|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:26|    return max(minimum, min(maximum, value))|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:29|def _env_float(name: str, default: float, minimum: float = 1.0, maximum: float = 300.0) -> float:|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:35|    return max(minimum, min(maximum, value))|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:39|    """优先采用合法 Retry-After 秒数，否则指数退避；等待不超过上限。"""|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:44|            if math.isfinite(delay) and delay >= 0:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:45|                return min(delay, MAX_BACKOFF)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:48|    return min(2.0**attempt, MAX_BACKOFF)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:53|    retries = _env_int("BUILDER_HTTP_RETRIES", DEFAULT_RETRIES)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:54|    timeout = _env_float("BUILDER_HTTP_TIMEOUT", DEFAULT_TIMEOUT)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:57|    for attempt in range(retries + 1):|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:59|            return urllib.request.urlopen(request, timeout=timeout)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:62|            if exc.code not in RETRYABLE_HTTP_STATUS or attempt >= retries:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:67|                f"retrying in {delay:g}s ({attempt + 1}/{retries})"|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:72|            if attempt >= retries:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:74|            delay = min(2.0**attempt, MAX_BACKOFF)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/net.py:77|                f"retrying in {delay:g}s ({attempt + 1}/{retries})"|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/package.py:91|        # The entry programs ride in the launcher, so a packaged bundle needs no|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/package.py:96|        # CMake needs to invoke a single executable. Zig's compiler frontend is|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/package.py:97|        # reached through a wrapper because the compiler itself needs target|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/package.py:291|    script = f"""#include <winver.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/package.py:341|        print(f"Native exclusions: removed {len(removed)} file(s) matched by [tool.builder.native].exclude")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/package.py:396|    for stdlib in sorted((bundle / "runtime" / "lib").glob("python*")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/package.py:470|    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.name != "release-manifest.json"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/pbs.py:252|    return max(candidates, key=lambda asset: ("pgo+lto-full" in asset.name, asset.name))|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/pbs.py:396|    """优先采用元数据 include 目录；仅无有效记录时扫描 Python.h，多个候选时报歧义。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/pbs.py:398|    The include directory holding Python.h.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/pbs.py:401|    install/include/python3.10 on POSIX, install/include on Windows. Searching|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/pbs.py:405|    recorded = _recorded_path(root, (metadata.get("python_paths") or {}).get("include"))|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/pbs.py:408|    matches = sorted(path.parent for path in root.rglob("Python.h"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/pbs.py:411|    if len(matches) > 1:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/pbs.py:519|    include = _sdk_include(root, metadata)|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/pbs.py:532|        "include_dir": str(include),|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:65|    Dotted paths of every module this source file imports.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:109|# Plugin categories every Qt application needs at runtime.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:153|# usable GL driver needs it to start the GUI; an application that does not want|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:176|BINDING_BUILD_DIRECTORIES = ("include", "lib")|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:196|      ``Qt`` directory at all, so the POSIX paths silently match nothing and|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:239|    Windows one, so the plugin, QML and translation paths all pointed at|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:293|    ``None`` in an allowlist means "keep everything", which keeps every default|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:313|    Parse ``"all"`` or an allowlist of names; ``None`` keeps everything."""|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:363|    allowlist drive every platform.|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:383|    Whether ``name`` matches an allowlist entry, with prefix matching.|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:440|    for path in sorted(root.rglob("*.py")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:479|    # override only the two variables the probe actually needs, the way every|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:652|        return sum(child.stat().st_size for child in path.rglob("*") if child.is_file())|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:669|    # modules that tool needs rather than the ones the application imports|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:689|    for entry in sorted(pyside.glob("*.lib")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:697|            for entry in sorted(shiboken.glob("*.lib")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:709|    for name in ("examples", "include"):|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:738|        for plugin in sorted(path for path in plugins.rglob("*") if path.is_file()):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:744|            # between the full ~1.6 MB set and a few hundred kilobytes.|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:751|            # allowlist drops the non-desktop and streaming platforms:|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:754|            # ``qoffscreen`` stays because the headless smoke test needs it.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:789|            for helper in sorted(pyside.glob(pattern)):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:799|            # Tooling translations are always dead weight; a locale allowlist|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/qt_prune.py:801|            # the ~4.7 MB wheel translation set into one or two files.|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/release.py:17|def sign_macos_files(paths, identity):|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/release.py:22|    for path in sorted(paths, key=lambda p: len(p.parts), reverse=True):|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/release.py:48|        for path in (output or (DIST / app_name())).rglob("*"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/release.py:58|    sign_macos_files(app.rglob("*"), ident)|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/runtime.py:111|    Keep its _pth file: the packaged launcher sets its paths explicitly, while|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/runtime.py:112|    invoking python.exe during a build needs isolation from host site-packages.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/runtime.py:230|    found = [path for path in sorted(root.glob("lib/python*/site-packages")) if path.is_dir()]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/runtime.py:249|        found.extend(sorted(site.glob("pip")))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/runtime.py:250|        found.extend(sorted(site.glob("pip-*.dist-info")))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/runtime.py:251|    found.extend(path for path in sorted(root.glob("lib/python*/ensurepip")) if path.is_dir())|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/runtime.py:268|        for path in sorted(root.rglob("__pycache__"), key=lambda p: len(p.parts), reverse=True):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/runtime.py:272|        for path in sorted(root.rglob("*.pyc")) + sorted(root.rglob("*.pyo")):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/toolchain.py:120|def _output_tail(*streams: str, limit: int = 40) -> str:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/toolchain.py:123|    Last ``limit`` non-empty lines of the captured output, for diagnostics."""|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/toolchain.py:125|    return "\n".join(lines[-limit:]) or "(no output)"|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/toolchain.py:181|    """将宿主系统与架构转换为 Zig 下载索引键；不支持的组合报错。"""|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/toolchain.py:258|    candidates = [path for path in root.rglob(name) if path.is_file()]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/toolchain.py:272|    The defines a GNU driver needs for the Windows target's CPython headers.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/toolchain.py:442|    """查找目标版本的 CPython import library；跳过仅有稳定 ABI 库的目录，返回 include、libdir 和库名。|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/toolchain.py:444|    The target Python include directory, import library directory and name.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/trim.py:8|names those paths, and ``--trim-site`` / ``--trim-runtime`` do the same for one|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/trim.py:11|Patterns are relative globs rather than host paths:|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/trim.py:44|    "PySide*/**/include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/trim.py:46|    "PyQt*/**/include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/trim.py:63|    "shiboken*/include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/trim.py:66|# Runtime payload no frozen desktop application needs: CPython's development|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/trim.py:73|    "**/include",|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/trim.py:165|    Compile a relative glob into a regex over POSIX-style relative paths."""|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MPL2-License.txt:148|This License is not intended to limit any rights You have under|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MPL2-License.txt:182|    license for the Executable Form does not attempt to limit or alter|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MPL2-License.txt:215|indemnity or liability terms You offer. You may include additional|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MPL2-License.txt:363|file, then You may include the notice in a location (such as a LICENSE|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:38|#include <windows.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:39|#include <winnt.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:40|#include <stddef.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:41|#include <tchar.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:43|#include <stdio.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:68|#include "MemoryModule.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:200|            if (section_size > 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:399|/** @brief 根据映射地址差修正 PE 重定位项；不支持的情形返回失败。 */|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:424|            int type = *relInfo >> 12;|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:431|                // skip relocation|skip/xfail|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:676|    while ((((uintptr_t) code) >> 32) < (((uintptr_t) (code + alignedImageSize)) >> 32)) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:967|        if (tmpkey <= 0xffff && lstrlen(endpos) == 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:982|            middle = (start + end) >> 1;|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:1026|            middle = (start + end) >> 1;|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:1037|            if (cmp < 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:1039|            } else if (cmp > 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:1155|    resource = MemoryFindResourceEx(module, MAKEINTRESOURCE((id >> 4) + 1), RT_STRING, language);|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.c:1187|#include <stdio.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MemoryModule.h:35|#include <windows.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MyLoadLibrary.c:6|#include <Python.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MyLoadLibrary.c:7|#include <windows.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MyLoadLibrary.c:9|#include "MemoryModule.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/MyLoadLibrary.c:10|#include "MyLoadLibrary.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:10|#include <Python.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:11|#include <windows.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:16|#include "MyLoadLibrary.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:17|#include "actctx.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:20|#include "Python-dynload.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:37|#if (PY_VERSION_HEX >= 0x03030000)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:97|#if PY_VERSION_HEX < 0x030D0000|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:147|#if PY_VERSION_HEX >= 0x030D0000|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:155|#elif PY_VERSION_HEX >= 0x03070000|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:165|	if (res < 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:268|	if (imp_res < 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/_memimporter.c:276|		if (def == NULL \|\| PyModule_ExecDef(m, def) < 0) {|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/actctx.c:6|#include "actctx.h"|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/actctx.h:6|#include <windows.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/actctx.h:7|#include <stdio.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/actctx.h:8|#include <olectl.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/vendor/memimporter/actctx.h:10|#include <assert.h>|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/verify.py:116|    Their custom linked libraries cannot use site-packages-relative paths.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/verify.py:126|        libraries = {path.name.lower(): path for path in runtime.glob("*.dll")}|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/verify.py:301|    leftovers = [path for path in site.rglob("*") if path.is_file() and path.suffix.lower() in {".c", ".cpp", ".pyc", ".pyo"}]|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/verify.py:371|    sidecars = sorted(path.relative_to(root).as_posix() for path in entry_dir.glob("*.int"))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/verify.py:431|    for path in root.rglob("*"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/verify.py:570|    needs. Console-subsystem children and POSIX inherit the streams either way,|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/verify.py:571|    so this needs no platform branch.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:50|    Wheel compatibility tags, needed only for a foreign interpreter.|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:60|        "--python-version", major_minor,|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:114|    ``--python-version`` only override wheel compatibility tags and the|版本/依赖,CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:154|    return sorted(path for path in root.glob("*.whl") if path.is_file())|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:241|    # Wheel members use POSIX paths regardless of the build host. Reject a|CI/选择策略|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:270|    if len(parts) < 3:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:316|    for dist in site.glob("*.dist-info"):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:418|    for path in sorted(site.rglob("*"), key=lambda value: len(value.parts), reverse=True):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:427|    for path in sorted(site.rglob("*.dSYM"), key=lambda value: len(value.parts), reverse=True):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/builder/wheels.py:439|    for path in sorted(site.rglob("*"), key=lambda value: len(value.parts), reverse=True):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/check_app_tests.py:23|    for path in (root / 'tests/app').rglob('*.py'):|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/check_app_tests.py:44|            shutil.copytree(root / name, copy / name, ignore=shutil.ignore_patterns('__pycache__', '.pytest_cache'))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/check_app_tests.py:58|        return int(errors != 0 or failures != 0 or passed <= 0 or forbidden)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/check_comments.py:14|    files = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root).decode().split('\0')|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/ci_gui_dependencies.py:25|assert PySide6.__version__ == shiboken6.__version__ == "6.12.0"|版本/依赖|待逐条语义审核|尚未逐条语义审核|
|tools/ci_gui_dependencies.py:34|with serial.serial_for_url("loop://", timeout=1) as port:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/ci_gui_dependencies.py:58|                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/ci_release.py:24|        files = list(release.glob(pattern))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/ci_release.py:34|            launchers = list(destination.glob("**/opt/*/" + app_name()))|门禁/范围|待逐条语义审核|尚未逐条语义审核|
|tools/ci_release.py:39|                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=60)|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/desktop_probe.py:38|        elif time.perf_counter() - started > 10:|数值边界/超时|待逐条语义审核|尚未逐条语义审核|
|tools/requirements.txt:5|tomli>=2.0,<3; python_version < "3.11"|版本/依赖,数值边界/超时|待逐条语义审核|尚未逐条语义审核|