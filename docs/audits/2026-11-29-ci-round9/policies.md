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
