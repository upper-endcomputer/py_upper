# Round9：取消项目自设限制与完整验收

本轮按独立政策归并为 **43 项自设限制，已逐项修改**；候选扫描行数不等于限制数。版本矩阵扩为 **3.7.17–3.16.0-alpha.2 的 10 个次版本**，预发布不允许失败；8 个原生腿、七目标汇总与 required 保留并加严。项目依赖声明不再设置版本范围，实际安装仍由上游 Requires-Python、wheel 标签和工具自身能力决定。

**最终 `50fbd4c195a014623011371f4e748e2cb28796c3` 已验收：run [46237981717](https://github.com/upper-endcomputer/py_upper/actions/runs/46237981717)，completed / success，21/21 job success。七目标共12,800条manifest记录已独立下载复算；10组外部边界有证据，未在实机验证项另列。**

## 口径与范围

基线 develop `5ea620fbbf3c7ca7be5a0eb1a000df1559080acb`，开工 HEAD/origin/develop/远端相同，工作树为空；未 reset、force push、打 tag，未改 main、deva 或别人的上游。

本轮“解除”对象是版本、调度、范围和资源政策。43项按独立政策归并，多个原文命中共用同一项；其中第43项为跨文件文档同步，不是新增运行期门槛。数值字面量还包括 PE/ELF/Mach-O 长度、SHA/Keccak 算法常量、协议枚举、输入验证及测试负例；删除这些会破坏用户要求保留的正确性断言，不能伪装成外部配额。测试中的历史策略契约只按用户本轮明确授权替换为更严格的新政策断言，安全/ABI/依赖闭包/七目标断言不放松，未新增 skip、xfail 或允许失败。

## 全仓扫描及逐项清单

扫描脚本与原始输出均在 `round9/`，范围不止 Git 文件：

- `python .tmp/ci-audit/round9/scan.py`：全文件系统路径枚举；第一方内容含 Git 已跟踪、未忽略未跟踪文件及实际本地 app 配置。基线 148 个项目文件，101 文件命中 1,342 行候选。
- `python .tmp/ci-audit/round9/scan_all_content.py`：全仓递归内容扫描，包括 `.tmp/`、`.cache/`、build/dist/runtimes；73,649 个文本文件、158,033 个其他文件、21,699 个不跟随的符号链接；644,643 行命中，147.87 秒。二进制不被冒充为可审阅配置，符号链接不越出工作目录。
- 模式涵盖数值比较、MAX/MIN/LIMIT/VERSION/KEEP/ATTEMPTS/TIMEOUT/RETRIES、依赖区间、requires-python/classifiers、matrix/if/include/exclude、paths/branches/tags、pytest 范围、skip/xfail、超时/并发/保留期/历史深度等。实际正则保存在脚本中。
- 完整文件:行+原文证据：[全盘压缩 JSONL](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/all-content-hits.jsonl.gz)、[基线逐行审阅表](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/inventory-classified.md)、[逐项政策表](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/policies.md)、[统计](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/all-content-summary.json)。缓存中的第三方依赖与历史报告不改写为当前项目政策。
- 当前仓库没有根 pyproject.toml/setup.cfg/tox/nox；存在的 app 模板、本地 app 配置、workflow、requirements、CMake、pytest/conftest、CI/helper/打包与裁剪脚本、README/docs 均已审阅。仅一个 workflow；没有漏下的 reusable/composite action。

## 原值 → 现值

|编号|基线文件:行|自设策略|原值 → 现值|验证/影响|
|---|---|---|---|---|
|S01|.github/workflows/validate.yml:10,13|分支过滤|develop only → push/PR无分支过滤|触发契约解析on结构，严格相等|
|S02|.github/workflows/validate.yml:11|tag过滤|v* only → push无tag过滤|同上；未创建tag|
|S03|.github/workflows/validate.yml:56|路径/事件重活过滤|非CI变更走快速路径 → 所有触发full=true|native/aggregate必跑|
|S04|.github/workflows/validate.yml:78|手工Python矩阵及稳定版截止|3.8至3.15.2固定8项 → 官方可安装清单每minor最新，含alpha/beta/rc|10腿真实测试，不设置stable过滤|
|S05|.github/workflows/validate.yml:30|固定宿主与汇总解释器|3.15.2 → scope输出最新可安装3.16 alpha|native/aggregate setup-python与实际job成功|
|S06|tools/builder/config.py:54|宿主Python最低拒绝|3.8硬下限 → 删除常量及拒绝分支|3.7全量与应用副本成功|
|S07|.github/workflows/validate.yml:107|pip版本上限|pip<25.1 → pip|上游Requires-Python由pip执行|
|S08|.github/workflows/validate.yml:107|pytest版本上限|pytest<8 → pytest|各版安装可用pytest后全量运行|
|S09|tools/builder/application_build.py:26|Cython范围|>=3.1,<3.3 → Cython（无范围）|可识别版本包括未来major；旧目标用独立目标解释器解析编译器|
|S10|app/pyproject.toml.example:15,16|setuptools区间与环境分支|>=71,<72与>=77分支 → setuptools|模板和本地副本已解除|
|S11|app/pyproject.toml.example:18|模板Cython范围|>=3.1,<3.3 → Cython|TOML解析/真实构建|
|S12|tools/requirements.txt:5|tomli范围|>=2,<3 → tomli；仅stdlib不存在时需要|保留Python<3.11条件是stdlib能力分支|
|S13|.github/workflows/validate.yml:195|PySide6 pin|PySide6==6.12.0 → PySide6|resolved Qt与shiboken版本/元数据一致验证|
|S14|.github/workflows/validate.yml:144,195|pyserial pin|pyserial==3.5 → pyserial|x86真实构建及GUI串口回环|
|S15|.github/workflows/validate.yml:195|bleak pin|bleak==3.0.2 → bleak|真实目标BLE导入/API；不冒充无线实测|
|S16|.github/workflows/validate.yml:195|qasync pin|qasync==0.28.0 → qasync|真实Qt事件循环协程|
|S17|.github/workflows/validate.yml:158|PySide2 pin|PySide2==5.15.2.1 → PySide2|Windows3.8真实构建/GUI专项|
|S18|.github/workflows/validate.yml:40,81,84,114,173,177,228,366,377,387,405,420,424,434,441,447,505|Action版本钉住|checkout/cache/upload/download/setup固定major → actions/*@main|最终SHA真实runner验收；上游变化会直接暴露|
|S19|.github/workflows/validate.yml:19|串行并发组|同ref串行+queue:max → 不设置concurrency/max-parallel|旧运行未取消；并行受平台账户配额|
|S20|.github/workflows/validate.yml:92|注释门禁单版本过滤|仅PYTHON_STABLE → 每个版本执行|维护门禁全项目148文件0问题|
|S21|.github/workflows/validate.yml:260,264,290,296|Windows宿主步骤过滤|x86/Py38不跑宿主全量/app/E2E/doctor → 8native均执行；专项另存JUnit|单测+专项两份报告，避免覆盖原报告|
|S22|.github/workflows/validate.yml:126|native条件跳过|full=false可跳过 → 删除if，native必跑|required强制success|
|S23|.github/workflows/validate.yml:529|required接受部分覆盖|false模式接受native/aggregate skipped → full必须true；所有needs必须success|原缺失/失败负例保留并增加拒绝partial|
|S24|tests/tools/test_test_layout.py:15|测试目录白名单|只允许3个目录 → 全仓Git项目文件；严格对比真实收集集合|未忽略未跟踪测试纳入；无重复与无漏测断言保留|
|S25|pytest.ini:3|pytest路径限定|testpaths=tests → 根conftest按项目归属；取消testpaths和目录递归排除|CI pytest无路径参数；全仓本地535P3S|
|S26|tools/check_comments.py:14|维护门禁只查已跟踪|git ls-files → cached + others --exclude-standard|不设目录白名单；生成/第三方安装树不当第一方源文件|
|S27|launcher/CMakeLists.txt:2|CMake版本门槛|3.25 → 使用实际安装CMAKE_VERSION的policy语义|真实8native构建；不声明任意旧CMake均可用|
|S28|tools/builder/toolchain.py:171|Zig默认固定release|0.16.0 → master；操作者显式选择仍允许|下载仍校验上游SHA；本轮native用MSVC，Zig跨编译未重实测|
|S29|tools/ci_gui_dependencies.py:25|Qt探针固定版本|==6.12.0 → 模块版本==shiboken==两者安装元数据版本|版本一致性断言未放松|
|S30|tools/ci_gui_dependencies.py:58|GUI依赖探针截止|60秒 → 移除；受job360分钟限制|真实目标probe成功|
|S31|tools/ci_release.py:39|发行冒烟截止|60秒 → 移除；受job360分钟限制|TGZ/DEB提取与launcher冒烟成功|
|S32|tools/desktop_probe.py:38|桌面探针截止|10秒 → 默认等待；仅操作者显式--timeout截止|本轮未做物理桌面验收，不能冒充已测|
|S33|tools/builder/net.py:15,16|HTTP默认请求/重试截止|45秒/4次 → 默认None，不截断；可显式配置|重试回归/真实公开下载|
|S34|tools/builder/net.py:20,29|HTTP参数数值夹紧|次数<=10；timeout 1..300 → 无上界，非负API语义保留；0=无截止|1000次/36000秒严格回归|
|S35|tools/builder/net.py:17|Retry-After截断|最多20秒 → 尊重服务端合法值，不截断|100秒精确断言；非法NaN/Inf/负数负例保持|
|S36|tools/builder/fs.py:26|Windows文件占用重试上限|30次 → 默认None|显式次数的错误诊断与原文件保护断言保持|
|S37|tools/builder/egg_loader.py:68|Python缓存数量|2 → None，不默认淘汰|显式清理时仍验证活跃租约/非本进程缓存不误删|
|S38|launcher/src/PyUpper.cpp:734|Native缓存数量|当前+前一版本 → 默认limit=0=无限；显式清理保留租约|C++探针新增默认保留证据，原活跃/释放断言保持|
|S39|tools/builder/egg_loader.py:63|缓存发布重试次数|3 → 仅目录竞争继续；真实文件系统错误抛出|缓存安全81项通过，真实E2E通过|
|S40|tools/builder/toolchain.py:120|诊断输出行上限|40行 → None，输出全部诊断|原异常语义不变|
|S41|tools/builder/config.py:546,547|pip项目默认截止|120秒/10次 → 仅传递操作者显式配置；否则由pip自身默认处理|默认参数严格为空，配置优先级断言保留|
|S42|tools/ci_gui_dependencies.py:34|串口回环探针截止|1秒 → 默认阻塞读取；受job截止约束|保留write/read长度及内容严格断言；真实GUI目标执行|
|S43|README.md:102|过时支持口径|3.8..3.15/只稳定/旧pin/旧queue → README/开发/配置/测试布局同步当前规则|全文rg核对；历史报告保留不改写|


## 保留的真实外部边界（10 组）

|编号|边界与证据|为何改项目配置不能使其消失|
|---|---|---|
|E01|GitHub 托管 job 6 小时，矩阵 256 项，workflow 35 天；[官方 limits](https://docs.github.com/en/actions/reference/limits)|timeout-minutes 已为 360，无本地更高数字能扩大托管执行上限；账户并发及 runner 容量仍限制排队。|
|E02|公开仓库 artifact 最多90天；[官方仓库设置](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository#configuring-the-retention-period-for-checks-workflow-runs-commit-statuses-artifacts-and-logs-in-your-repository)|所有 retention-days=90；平台/组织设置仍可能缩短，不能无限保留。|
|E03|[actions/python-versions 官方清单](https://raw.githubusercontent.com/actions/python-versions/main/versions-manifest.json)，本地快照 round9/python-manifest.json|Ubuntu22.04 x64 当前清单起点3.7.17；3.5/3.6的Linux包只列退役Ubuntu16/18/20。清单还含darwin x64条目，本轮未验证其在当前macOS runner能否安装，不能据Linux清单声称所有runner都不可用。3.16alpha真实安装通过，不以stable字段截断。|
|E04|[PySide6 PyPI 元数据](https://pypi.org/pypi/PySide6/json)，round9/pyside.json：6.12.0 Requires-Python >=3.10,<3.16；无win32 wheel|最新版Qt6不能在3.16alpha目标或win32被配置强行变成可用；主宿主可用alpha，GUI runtime按上游范围选3.15.2，x86真实无GUI与Py38/Qt5专项均保留。|
|E05|同一wheel标签：macOS>=14、Linux x64 glibc>=2.34/ARM64>=2.39；[runner镜像](https://github.com/actions/runner-images)|macOS13 runner退役；新系统runner不能证明macOS14最低系统实机运行。本轮未做该实机测试。|
|E06|[Cython 元数据](https://pypi.org/pypi/Cython/json)：最新3.3.2要求Python>=3.9|项目改为裸Cython；旧解释器由pip选择可用版本。Windows3.8目标的Cython翻译器在3.8解释器下解析并真实构建，不将宿主最新版生成的C代码冒充3.8兼容。|
|E07|[CPython PEP587 API](https://docs.python.org/3/c-api/init_config.html)，自3.8提供PyConfig|3.7可做构建工具/测试宿主，不等于3.7SDK能运行当前隔离初始化launcher；旧SDK给出明确能力错误，未宣布3.7目标支持。|
|E08|[tarfile安全提取](https://docs.python.org/3/library/tarfile.html#extraction-filters)|缺data_filter不能安全提取PBS包；原安全报错保留，不为旧版覆盖退回不安全解包。|
|E09|GitHub匿名REST每小时60次，logs/artifact API认证要求；本轮实际403/401及rate_limit响应|不由仓库配置解除。使用公开run页面确认、额度恢复后API回读；公开artifact下载通过nightly.link取得，并比对GitHub digest，不把下载成功等同内容验证。|
|E10|[pip官方选项](https://pip.pypa.io/en/stable/cli/pip/)，工具自身网络默认与解析规则|已删除项目120秒/10次覆盖，未显式设置时由安装的pip自身默认决定；不是“pip无限等待”。操作人仍可显式设置参数。|

项目主动保护（不伪装为外部限制）：read-only workflow permissions、路径/归档安全、摘要、ABI、架构、依赖闭包、活跃缓存租约、required 所有依赖成功、七目标与逐文件校验均保持。fail-fast=false 是避免取消覆盖，fetch-depth=0 是完整历史，均已是放开配置。8个native矩阵条目是实际已有目标实现与独立Py38专项，不是解释器上限；没有用笼统“任意平台”宣称不存在的适配。

## 真实失败与修复记录

|run / 提交|真实原因|修复；覆盖结果|
|---|---|---|
|46234550051 / 599f763|3.7不解析walrus；WindowsPy38由新Cython生成的C不兼容|移除walrus；Cython翻译器交由目标解释器解析上游元数据。|
|46235137167 / cd0eacd|3.7无typing.Final；旧Windows SDK宏污染std::snprintf；3.7路径/stdlib差异|注解只在TYPE_CHECKING导入；undef冲突宏；按能力实现兼容。|
|46235326988 / 24fa199|Windows无3.8.18 installer；3.14+移除AST.Str；3.7缺shlex.join/metadata/PyConfig|旧目标仍3.8.10真实installer；AST及stdlib按能力处理；launcher能力错误明确，未新增skip。|
|[46235850427](https://github.com/upper-endcomputer/py_upper/actions/runs/46235850427) / 8527050|中间验收21/21成功|10版本+8native+scope/aggregate/required；七包本地复算通过，但不替代最终HEAD。|
|46236704162 / bf9c2d1|取消缓存发布重试次数后Windows已存在目录返回WinError5|仅在目标确为目录时按目录竞争处理；其它权限错误继续抛出；原缓存断言不改。|
|[46237077394](https://github.com/upper-endcomputer/py_upper/actions/runs/46237077394) / 0c31ecf|修复Windows缓存竞争|81项缓存相关本地测试通过，真实CI成功。|
|[46237558709](https://github.com/upper-endcomputer/py_upper/actions/runs/46237558709) / 9eca356|最后发现pip项目默认截止仍在|删除两项默认覆盖；原默认策略断言替换为严格空参数，显式配置断言保留；真实CI成功。|
|46236844414 / 1d23cff|报告分开保存的提交仍含未修复的Windows目录冲突|和bf9c2d1同一已定位原因，未取消旧run；后续0c31ecf真实修复。|
|46237981717 / 50fbd4c|最终去掉串口探针1秒截止|保留读写长度和内容断言，实际目标探针重新验证。|

本地 E2E 初次因本虚拟环境缺 ninja/patchelf 失败，随后仅在 `.tmp/ci-audit/venv` 安装工具；未安装root系统包。一次测试进程运行期间文件改动使旧收集期望失败，重新在固定文件状态运行全量后通过。没有把失败重跑到偶然绿而不解释原因。

额外取证：最终 Windows3.8 专项 `translator.json` 显示 Python3.8.10、Cython3.2.9、Requires-Python>=3.8；这是pip按真实目标环境解析出的结果，不是项目新pin。3.7版本腿实际解析Cython3.0.12、pytest7.4.4、pip24.0，仍运行538项收集和62项应用副本。

## 本地验证

最终代码 `PATH="$PWD/.tmp/ci-audit/venv/bin:$PATH" TMPDIR="$PWD/.tmp" BUILDER_E2E=1 .tmp/ci-audit/venv/bin/python -m pytest -q -rs --basetemp=.tmp/ci-audit/round9/head-tests --junitxml=.tmp/ci-audit/round9/head-tests.xml`：**535 passed / 0 failed / 3 skipped，124.81秒**。从根目录收集全项目，两项真实E2E已开启。3项既有skip是本地无Qt绑定、Windows头文件pragma与Windows句柄继承；未新增skip，原生Windows/GUI实际runner承接。

应用副本：**61 passed / 0 failed / 1 skipped，0.42秒**，forbidden_skip=False；隔离副本无PySide6的既有skip不被用于替代GUI真实目标验收。维护门禁检查148个项目文件，0问题；YAML safe_load/TOML/needs/8native断言通过；actionlint **1.7.12** 对原workflow通过（exit0），本机未装shellcheck，未运行shellcheck。无continue-on-error、xfail新增或允许失败矩阵。

日志：[全量](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/head-tests.log)、[JUnit](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/head-tests.xml)、[应用副本](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/app-head.log)。

## 最终 CI 与产物

真实run：[46237981717](https://github.com/upper-endcomputer/py_upper/actions/runs/46237981717)，SHA `50fbd4c195a014623011371f4e748e2cb28796c3`，**21/21 success**，没有取消或失败job。数据来自该run公开页面的逐job graph/check-step字段和该run上传JUnit；REST在本轮结束阶段限流，因此没有冒称本轮最终数据来自REST。原HTML、解析JSON、JUnit、依赖实际版本与ZIP都保存在 `round9/head-run/`。

|job|结论|秒|
|---|---|---:|
|CI / scope|success|10|
|aggregate-artifacts|success|27|
|CI / required|success|4|
|native-integration (macos-15-intel, macos-x86_64, true)|success|390|
|native-integration (macos-15, macos-arm64, true)|success|262|
|native-integration (ubuntu-24.04-arm, linux-arm64, false)|success|251|
|native-integration (ubuntu-24.04, linux-x86_64, true)|success|226|
|native-integration (windows-11-arm, windows-arm64, true)|success|448|
|native-integration (windows-2025, windows-x86, false, ["pyserial"])|success|374|
|native-integration (windows-2025, windows-x86_64, true)|success|414|
|native-integration (windows-2025, windows-x86_64, 3.8.10, true, ["PySide2"], py38-compat-windows-...|success|276|
|Build Tool Python 3.10.22|success|30|
|Build Tool Python 3.11.18|success|17|
|Build Tool Python 3.12.16|success|31|
|Build Tool Python 3.13.18|success|24|
|Build Tool Python 3.14.10|success|40|
|Build Tool Python 3.15.2|success|25|
|Build Tool Python 3.16.0-alpha.2|success|33|
|Build Tool Python 3.7.17|success|26|
|Build Tool Python 3.8.18|success|34|
|Build Tool Python 3.9.25|success|34|

|CPython|完整树 passed / failed / skipped|应用副本 passed / failed / skipped|秒|结论|
|---|---:|---:|---:|---|
|3.7.17|532 / 0 / 6|61 / 0 / 1|26|success|
|3.8.18|533 / 0 / 5|61 / 0 / 1|34|success|
|3.9.25|533 / 0 / 5|61 / 0 / 1|34|success|
|3.10.22|533 / 0 / 5|61 / 0 / 1|30|success|
|3.11.18|533 / 0 / 5|61 / 0 / 1|17|success|
|3.12.16|533 / 0 / 5|61 / 0 / 1|31|success|
|3.13.18|533 / 0 / 5|61 / 0 / 1|24|success|
|3.14.10|533 / 0 / 5|61 / 0 / 1|40|success|
|3.15.2|533 / 0 / 5|61 / 0 / 1|25|success|
|3.16.0-alpha.2|533 / 0 / 5|61 / 0 / 1|33|success|

每版本总收集538项。3.7多一个既有安全tar能力skip；其它五个既有skip是纯测试宿主无PySide6、两项Windows专属及两个受BUILDER_E2E控制的完整构建用例。八native单独的E2E文件含两项完整构建+一项自有native输入回归，**每腿3 passed/0 failed/0 skipped**，不靠上述版本腿skip替代E2E。

|原生腿|全量 passed/failed/skipped|应用副本 passed/failed/skipped|E2E passed/failed/skipped|额外目标专项|GUI依赖探针|
|---|---:|---:|---:|---|---|
|native-tests-linux-arm64|533/0/5|61/0/1|3/0/0|不适用|{"python": "3.15.2", "qt": "6.12.0", "shiboken": "6.12.0", "qasync": "event-loop passed", "pyserial": "loopback passed", "bleak": "import/API passed; no radio tested"}|
|native-tests-linux-x86_64|533/0/5|61/0/1|3/0/0|不适用|{"python": "3.15.2", "qt": "6.12.0", "shiboken": "6.12.0", "qasync": "event-loop passed", "pyserial": "loopback passed", "bleak": "import/API passed; no radio tested"}|
|native-tests-macos-arm64|532/0/6|61/0/1|3/0/0|不适用|{"python": "3.15.2", "qt": "6.12.0", "shiboken": "6.12.0", "qasync": "event-loop passed", "pyserial": "loopback passed", "bleak": "import/API passed; no radio tested"}|
|native-tests-macos-x86_64|532/0/6|61/0/1|3/0/0|不适用|{"python": "3.15.2", "qt": "6.12.0", "shiboken": "6.12.0", "qasync": "event-loop passed", "pyserial": "loopback passed", "bleak": "import/API passed; no radio tested"}|
|native-tests-py38-compat-windows-x86_64|529/0/9|61/0/1|3/0/0|85/0/4|Qt5专项，见run.log|
|native-tests-windows-arm64|529/0/9|61/0/1|3/0/0|不适用|{"python": "3.15.2", "qt": "6.12.0", "shiboken": "6.12.0", "qasync": "event-loop passed", "pyserial": "loopback passed", "bleak": "import/API passed; no radio tested"}|
|native-tests-windows-x86|529/0/9|61/0/1|3/0/0|85/0/4|x86无Qt6 wheel，真实32位构建/launcher|
|native-tests-windows-x86_64|529/0/9|61/0/1|3/0/0|不适用|{"python": "3.15.2", "qt": "6.12.0", "shiboken": "6.12.0", "qasync": "event-loop passed", "pyserial": "loopback passed", "bleak": "import/API passed; no radio tested"}|

聚合真实下载7个native artifact+2个发行artifact，还原 `releases/linux-arm64/` 路径，目标断言仍为7。另有Py38兼容构建artifact独立上传，不冒充第8个正式发布目标。manifest **12,800记录=12,798个native文件+2个发行文件**。本地下载29份artifact，ZIP摘要均等于GitHub公布digest；七目标的文件集合、每文件大小、SHA256均严格比较通过，非只读小清单。证据：[hash-head.log](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/hash-head.log)、[逐目标复算](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/head-run/hash-verification.json)、[manifest](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/head-run/py-upper-release-manifest/release-manifest.json)。

|步骤/目标|结论|秒|
|---|---|---:|
|Set up job|success|2|
|Run actions/checkout@main|success|5|
|Run actions/setup-python@main|success|7|
|Create the local configuration from the template|success|0|
|Download all native artifacts|success|6|
|Download Linux ARM64 TGZ release|success|2|
|Download Linux ARM64 DEB release|success|1|
|Build aggregate release manifest|success|2|
|Upload aggregate validation artifact|success|1|
|Post Run actions/setup-python@main|success|0|
|Post Run actions/checkout@main|success|0|
|Complete job|success|0|

|artifact|实际ZIP字节|
|---|---:|
|native-tests-linux-arm64|11663|
|native-tests-linux-x86_64|15126|
|native-tests-macos-arm64|15159|
|native-tests-macos-x86_64|15408|
|native-tests-py38-compat-windows-x86_64|18023|
|native-tests-windows-arm64|16394|
|native-tests-windows-x86|17811|
|native-tests-windows-x86_64|16452|
|py-upper-linux-arm64|106413086|
|py-upper-linux-x86_64|122853890|
|py-upper-macos-arm64|62822011|
|py-upper-macos-x86_64|64581345|
|py-upper-release-manifest|549627|
|py-upper-windows-arm64|33521456|
|py-upper-windows-x86|12855067|
|py-upper-windows-x86_64|44074351|
|py38-compat-windows-x86_64|36558487|
|python-tests-3.10.22|11996|
|python-tests-3.11.18|11834|
|python-tests-3.12.16|12049|
|python-tests-3.13.18|11985|
|python-tests-3.14.10|12046|
|python-tests-3.15.2|11881|
|python-tests-3.16.0-alpha.2|11927|
|python-tests-3.7.17|12184|
|python-tests-3.8.18|12189|
|python-tests-3.9.25|12165|
|release-deb-linux-arm64|72361912|
|release-tgz-linux-arm64|72474687|


## 成本与代价

口径：job累计秒是各job开始至结束的执行时长相加；墙钟从run触发开始至最后job结束，含排队，不能互相替代。基线round8的REST `created_at==run_started_at` 为05:57:33Z；本轮公开页面push时间07:26:07Z，最后check-step完成07:34:21Z，步骤结束口径494秒；GitHub run页面明确显示Total duration **8m17s=497秒**，包含步骤结束后的3秒job/run收尾。基线同页面Total duration9m13s=553秒，最后check-step为06:06:43Z即550秒，也相差3秒。因此正式墙钟比较采用同页面553→497秒，不能将553与494混用。本轮job时间由公开graph精确到秒的duration相加；`jobs.json`中started_at为最后完成减duration的推导字段，已标明来源，非伪称REST原始时间。上一轮另从相同公开页面回读，job累计同为2186秒，完成同口径核对。

|指标|round8 5ea620f / 46231344193|round9 50fbd4c / 46237981717|变化|
|---|---:|---:|---:|
|执行job数|19|21|+2|
|job累计秒|2186|2976|+790（+36.14%）|
|累计执行分钟（未计费加权）|36.43|49.60|+13.17|
|整轮墙钟秒（GitHub Total duration）|553|497|-56（-10.13%）|
|artifact实际字节|628898646|629312211|+413565（约0.414 MB）|
|正式目标数|7|7|不变|
|manifest记录数|12710|12800|+90|

最长job为Windows ARM64 448秒，其次Windows x64 414秒、macOS Intel390秒。汇总27秒；下载步骤见上表。这里没有“净省790秒”，实际累计成本上升；墙钟减少不能归因于策略移除，因为runner/cache/排队存在波动。公开仓库使用标准托管runner按GitHub官方规则计算运行免费；没有账户账单API权限，未取得实际账单，49.60不是账单分钟。参见[GitHub计费规则](https://docs.github.com/en/billing/concepts/product-billing/github-actions)。

以上只比较最终单次run，失败诊断和中间成功run另增加消耗，没有合并进最终run数字。本轮旧run未取消，记录在 `round9/runs-summary.json`。


移除concurrency后本轮多个run真实重叠并排队，旧run未取消。所有分支及文档push均跑重活，重复push+PR也不会被项目策略合并；等待/网络重试和缓存占用可能持续到平台上限或磁盘耗尽。actions/*@main及裸依赖会接收上游更新，降低可复现性并扩大上游变动影响，这是取消项目pin后的实际代价，不能声称更稳定。

## 检查名与覆盖承接

`CI / scope`、`aggregate-artifacts`、`CI / required`以及六条不含依赖字符串的native检查名保持；x86原名含`["pyserial==3.5"]`改为`["pyserial"]`，Py38原名含`["PySide2==5.15.2.1"]`改为`["PySide2"]`，这是去pin后矩阵展示名的实际变化；兼容腿由固定 `Build Tool Python 3.8`–`3.14` 改成安装清单的完整补丁号（3.8.18/3.9.25/3.10.22/3.11.18/3.12.16/3.13.18/3.14.10），`Build Tool Python 3.15.2`保持，新增`Build Tool Python 3.7.17`和`Build Tool Python 3.16.0-alpha.2`。required内部检查所有动态版本腿和全部原生产物链成功。

原“快速”门禁删除，原生与汇总承接每次push/PR；Windows默认x64/x86/Py38均跑宿主全量、应用副本、两个完整E2E和doctor，x86/Py38额外目标专项报告单列，不再覆盖全量JUnit。Linux ARM64仍一次release构建经过静态/import/launcher验证；发行包独立上传，aggregate下载后还原路径，七目标/逐文件SHA不减。失败日志和报告使用always上传，是保留失败证据而非允许失败。

现有skip条件全部保留原前提：版本腿没有打开昂贵E2E，两个E2E由八native逐腿执行；平台API只在相应平台验证；3.7安全tar过滤缺失如实显示，实际PBS构建在最新宿主验证；GUI未安装的纯测试宿主由真实GUI产物probe承接。这些既有测试条件已列入逐行清单，不把它们删掉或改成无条件通过。总收集从基线537项增至538项，新增资源策略回归一项。

仓库侧唯一稳定汇总门禁名仍是`CI / required`。当前无可用管理员凭据，远端branch protection/ruleset配置未改写、也未声称已回读；如果远端另有逐版本必需检查，需按以上旧名→新名映射更新。没有通过修改远端规则绕过失败。

## 最终Git状态、diff与未验证边界

最终普通push后的回读：

```text
$ pwd -P
/home/agent/shared_workspace/pc/py_upper
$ git rev-parse --show-toplevel
/home/agent/shared_workspace/pc/py_upper
$ git rev-parse --abbrev-ref HEAD
develop
$ git rev-parse HEAD
50fbd4c195a014623011371f4e748e2cb28796c3
$ git rev-parse origin/develop
50fbd4c195a014623011371f4e748e2cb28796c3
$ git ls-remote origin refs/heads/develop
50fbd4c195a014623011371f4e748e2cb28796c3	refs/heads/develop
$ git rev-list --left-right --count HEAD...origin/develop
0	0
$ git status --porcelain
$ git log --oneline 5ea620f..HEAD
50fbd4c ci: remove serial loopback probe deadline without changing assertions
9eca356 ci: remove implicit pip transfer limits and finalize coverage docs
0c31ecf fix: recognize Windows directory collisions when publishing rebuilt caches
1d23cff ci: retain full-suite and target-specific test reports separately
bf9c2d1 ci: validate all project test paths and require full artifact verification
8527050 fix: preserve full validation across legacy hosts without dependency caps
24fa199 fix: defer annotation-only imports on Python 3.7 and retain import evidence
cd0eacd ci: discover installable Python releases and preserve legacy target compilers
599f763 ci: remove trigger and dependency policy caps and test installable prereleases
```

相对round8基线 `git diff 5ea620f --stat`：

```text
 .github/workflows/validate.yml           | 183 +++++++++++++++++--------------
 README.md                                |  35 ++----
 app/pyproject.toml.example               |   7 +-
 conftest.py                              |  19 ++++
 docs/CONFIGURATION_REFERENCE.md          |  32 +++---
 docs/DEVELOPMENT_GUIDE.md                |  82 +++++---------
 docs/FILE_MAINTENANCE_INDEX.md           |   2 +
 docs/TEST_LAYOUT.md                      |   6 +-
 launcher/CMakeLists.txt                  |   2 +-
 launcher/src/PyUpper.cpp                 |  20 +++-
 pytest.ini                               |   2 +-
 tests/tools/builder/test_cache_leases.py |   6 +-
 tests/tools/test_audit_regressions.py    |  17 ++-
 tests/tools/test_build_tool_compat.py    | 100 +++++------------
 tests/tools/test_egg.py                  |   4 +-
 tests/tools/test_native_deployment.py    |   3 +-
 tests/tools/test_optimization_fixes.py   |   4 +-
 tests/tools/test_test_layout.py          |   5 +-
 tests/tools/test_trim.py                 |  10 +-
 tools/builder/_vendor/tomli/_parser.py   |   7 +-
 tools/builder/_vendor/tomli/_re.py       |   7 +-
 tools/builder/application_build.py       |  20 ++--
 tools/builder/config.py                  |  42 +++----
 tools/builder/egg.py                     |   4 +-
 tools/builder/egg_loader.py              |  27 ++---
 tools/builder/fs.py                      |  21 +++-
 tools/builder/native/deps.py             |   3 +-
 tools/builder/net.py                     |  40 +++----
 tools/builder/package.py                 |   4 +-
 tools/builder/pbs.py                     |   4 +-
 tools/builder/qt_prune.py                |   7 +-
 tools/builder/release.py                 |   3 +-
 tools/builder/toolchain.py               |  10 +-
 tools/builder/wheels.py                  |   2 +-
 tools/check_app_tests.py                 |  15 ++-
 tools/check_comments.py                  |   6 +-
 tools/ci_gui_dependencies.py             |   7 +-
 tools/ci_release.py                      |   2 +-
 tools/desktop_probe.py                   |   5 +-
 tools/requirements.txt                   |   2 +-
 40 files changed, 397 insertions(+), 380 deletions(-)
```

完整diff：[changes.patch](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/changes.patch)，测试策略断言审阅：[test-assertions-review.txt](/home/agent/shared_workspace/pc/py_upper/.tmp/ci-audit/round9/test-assertions-review.txt)。9个普通提交均可单独revert，不改写旧提交。

未验证边界：物理BLE连接/真实显示桌面、macOS14最低系统实机、正式签名公证和安装升级、Zig master跨编译的完整产物（本轮Windows native用MSVC）、未来Python/依赖发布组合。动态发现只是纳入门禁，不是预先承诺所有未来组合成功；失败仍阻止required。cron只由GitHub默认分支读取，本轮未改main，因此不能把develop文件有schedule写成已部署默认分支nightly。remote分支保护管理员设置没有写权限，未声称改过；CI / required在本轮真实出现并必须success。

本轮无需额外用户拍板；以上是证据边界而非待接受的项目策略。旧3.5/3.6的macOS清单条目未在当前runner验证，不将其写成已证明不可安装，也不声称支持。历史round7/8报告保留，未覆盖。
