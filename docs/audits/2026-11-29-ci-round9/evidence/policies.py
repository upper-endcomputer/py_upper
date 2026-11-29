import json,subprocess,re
from pathlib import Path
root=Path.cwd();base='5ea620fbbf3c7ca7be5a0eb1a000df1559080acb';out=root/'.tmp/ci-audit/round9'
# Each row is one independent policy, not one regex hit.
rows=[
('分支过滤','.github/workflows/validate.yml',r'branches:', 'develop only','push/PR无分支过滤','触发契约解析on结构，严格相等'),
('tag过滤','.github/workflows/validate.yml',r"tags:","v* only","push无tag过滤","同上；未创建tag"),
('路径/事件重活过滤','.github/workflows/validate.yml',r"full = os.environ",'非CI变更走快速路径','所有触发full=true','native/aggregate必跑'),
('手工Python矩阵及稳定版截止','.github/workflows/validate.yml',r'python-version: \[','3.8至3.15.2固定8项','官方可安装清单每minor最新，含alpha/beta/rc','10腿真实测试，不设置stable过滤'),
('固定宿主与汇总解释器','.github/workflows/validate.yml',r'PYTHON_STABLE:', '3.15.2','scope输出最新可安装3.16 alpha','native/aggregate setup-python与实际job成功'),
('宿主Python最低拒绝','.\u200b',r'','3.8硬下限','删除CYTHON_MIN_PYTHON与两个拒绝分支','3.7全量测试与应用副本真实成功'),
('pip版本上限','.github/workflows/validate.yml',r'pip<','pip<25.1','pip','上游Requires-Python由pip执行'),
('pytest版本上限','.github/workflows/validate.yml',r'pytest<','pytest<8','pytest','各版安装可用pytest后全量运行'),
('Cython范围','tools/builder/application_build.py',r'^CYTHON_REQUIREMENT','>=3.1,<3.3','Cython（无范围）','可识别版本包括未来major；旧目标用独立目标解释器解析编译器'),
('setuptools区间与环境分支','app/pyproject.toml.example',r'setuptools>=','>=71,<72与>=77分支','setuptools','模板和本地副本已解除'),
('模板Cython范围','app/pyproject.toml.example',r'Cython>=','>=3.1,<3.3','Cython','TOML解析/真实构建'),
('tomli范围','tools/requirements.txt',r'tomli>=','>=2,<3','tomli；仅stdlib不存在时需要','保留Python<3.11条件是stdlib能力分支'),
('PySide6 pin','.github/workflows/validate.yml',r'BUILDER_CI_DEPENDENCIES:', 'PySide6==6.12.0','PySide6','resolved Qt与shiboken版本/元数据一致验证'),
('pyserial pin','.github/workflows/validate.yml',r'pyserial==','pyserial==3.5','pyserial','x86真实构建及GUI串口回环'),
('bleak pin','.github/workflows/validate.yml',r'bleak==','bleak==3.0.2','bleak','真实目标BLE导入/API；不冒充无线实测'),
('qasync pin','.github/workflows/validate.yml',r'qasync==','qasync==0.28.0','qasync','真实Qt事件循环协程'),
('PySide2 pin','.github/workflows/validate.yml',r'PySide2==','PySide2==5.15.2.1','PySide2','Windows3.8真实构建/GUI专项'),
('Action版本钉住','.github/workflows/validate.yml',r'uses: actions/','checkout/cache/upload/download/setup固定major','actions/*@main','最终SHA真实runner验收；上游变化会直接暴露'),
('串行并发组','.github/workflows/validate.yml',r'^concurrency:','同ref串行+queue:max','不设置concurrency/max-parallel','旧运行未取消；并行受平台账户配额'),
('注释门禁单版本过滤','.github/workflows/validate.yml',r'if: matrix.python-version','仅PYTHON_STABLE','每个版本执行','维护门禁全项目148文件0问题'),
('Windows宿主步骤过滤','.github/workflows/validate.yml',r"if: matrix.os != 'windows-2025'",'x86/Py38不跑宿主全量/app/E2E/doctor','8native均执行；专项另存JUnit','单测+专项两份报告，避免覆盖原报告'),
('native条件跳过','.github/workflows/validate.yml',r"if: needs.scope.outputs.full",'full=false可跳过','删除if，native必跑','required强制success'),
('required接受部分覆盖','.github/workflows/validate.yml',r"expected = 'success'",'false模式接受native/aggregate skipped','full必须true；所有needs必须success','原缺失/失败负例保留并增加拒绝partial'),
('测试目录白名单','tests/tools/test_test_layout.py',r'assert all\(Path\(p\).parent','只允许3个目录','全仓Git项目文件；严格对比真实收集集合','未忽略未跟踪测试纳入；无重复与无漏测断言保留'),
('pytest路径限定','pytest.ini',r'testpaths','testpaths=tests','根conftest按项目归属；取消testpaths和目录递归排除','CI pytest无路径参数；全仓本地535P3S'),
('维护门禁只查已跟踪','tools/check_comments.py',r'git.*ls-files', 'git ls-files','cached + others --exclude-standard','不设目录白名单；生成/第三方安装树不当第一方源文件'),
('CMake版本门槛','launcher/CMakeLists.txt',r'cmake_minimum_required','3.25','使用实际安装CMAKE_VERSION的policy语义','真实8native构建；不声明任意旧CMake均可用'),
('Zig默认固定release','tools/builder/toolchain.py',r'^ZIG_VERSION','0.16.0','master；操作者显式选择仍允许','下载仍校验上游SHA；本轮native用MSVC，Zig跨编译未重实测'),
('Qt探针固定版本','tools/ci_gui_dependencies.py',r'assert PySide6','==6.12.0','模块版本==shiboken==两者安装元数据版本','版本一致性断言未放松'),
('GUI依赖探针截止','tools/ci_gui_dependencies.py',r'timeout=60','60秒','移除；受job360分钟限制','真实目标probe成功'),
('发行冒烟截止','tools/ci_release.py',r'timeout=60','60秒','移除；受job360分钟限制','TGZ/DEB提取与launcher冒烟成功'),
('桌面探针截止','tools/desktop_probe.py',r'started > 10','10秒','默认等待；仅操作者显式--timeout截止','本轮未做物理桌面验收，不能冒充已测'),
('HTTP默认请求/重试截止','tools/builder/net.py',r'^DEFAULT_(TIMEOUT|RETRIES)','45秒/4次','默认None，不截断；可显式配置','重试回归/真实公开下载'),
('HTTP参数数值夹紧','tools/builder/net.py',r'maximum:','次数<=10；timeout 1..300','无上界，非负API语义保留；0=无截止','1000次/36000秒严格回归'),
('Retry-After截断','tools/builder/net.py',r'^MAX_BACKOFF','最多20秒','尊重服务端合法值，不截断','100秒精确断言；非法NaN/Inf/负数负例保持'),
('Windows文件占用重试上限','tools/builder/fs.py',r'^_BUSY_ATTEMPTS','30次','默认None','显式次数的错误诊断与原文件保护断言保持'),
('Python缓存数量','tools/builder/egg_loader.py',r'^CACHE_KEEP','2','None，不默认淘汰','显式清理时仍验证活跃租约/非本进程缓存不误删'),
('Native缓存数量','launcher/src/PyUpper.cpp',r'constexpr std::size_t kKeep','当前+前一版本','默认limit=0=无限；显式清理保留租约','C++探针新增默认保留证据，原活跃/释放断言保持'),
('缓存发布重试次数','tools/builder/egg_loader.py',r'^CACHE_ATTEMPTS','3','仅目录竞争继续；真实文件系统错误抛出','缓存安全81项通过，真实E2E通过'),
('诊断输出行上限','tools/builder/toolchain.py',r'def _output_tail','40行','None，输出全部诊断','原异常语义不变'),
('pip项目默认截止','tools/builder/config.py',r'^PIP_(TIMEOUT|RETRIES)_DEFAULT','120秒/10次','仅传递操作者显式配置；否则由pip自身默认处理','默认参数严格为空，配置优先级断言保留'),
('串口回环探针截止','tools/ci_gui_dependencies.py',r'timeout=1','1秒','默认阻塞读取；受job截止约束','保留write/read长度及内容严格断言；真实GUI目标执行'),
('过时支持口径','README.md',r'Python 新版本接入','3.8..3.15/只稳定/旧pin/旧queue','README/开发/配置/测试布局同步当前规则','全文rg核对；历史报告保留不改写'),
]
rows[5]=('宿主Python最低拒绝','tools/builder/config.py',r'^CYTHON_MIN_PYTHON','3.8硬下限','删除常量及拒绝分支','3.7全量与应用副本成功')
policies=[]
for i,(name,file,pat,old,new,proof) in enumerate(rows,1):
 try: text=subprocess.check_output(['git','show',base+':'+file],text=True)
 except subprocess.CalledProcessError:text=''
 matches=[n for n,l in enumerate(text.splitlines(),1) if re.search(pat,l)]
 policies.append(dict(id='S%02d'%i,name=name,file=file,original_lines=matches,original=old,current=new,classification='自设',status='已解除',proof=proof))
(out/'policies.json').write_text(json.dumps(policies,ensure_ascii=False,indent=2))
(out/'policies.md').write_text('|编号|基线文件:行|自设策略|原值 → 现值|验证/影响|\n|---|---|---|---|---|\n'+'\n'.join('|'+x['id']+'|'+x['file']+':'+','.join(map(str,x['original_lines']))+'|'+x['name']+'|'+x['original']+' → '+x['current']+'|'+x['proof']+'|' for x in policies)+'\n')
print('independent policies',len(policies))
