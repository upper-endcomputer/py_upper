import json,collections,re
from pathlib import Path
p=Path('.tmp/ci-audit/round9');rows=json.loads((p/'inventory.json').read_text());policies=json.loads((p/'policies.json').read_text());locations={}
for s in policies:
 for n in s['original_lines']:locations.setdefault((s['file'],n),[]).append(s)
counts=collections.Counter()
for r in rows:
 f,v,n=r['file'],r['value'],r['line'];matched=locations.get((f,n),[])
 if matched:
  c='自设';reason='；'.join(s['id']+' '+s['current'] for s in matched);status='已解除'
 elif 'timeout-minutes: 360' in v or 'retention-days: 90' in v:
  c='外部';reason='E01/E02 GitHub官方公开仓库90天/托管job360分钟配额，不能由仓库加大';status='平台最大值保留'
 elif f in ('CHANGELOG.md','HISTORY.md') or f.startswith(('docs/APP_LAYER_', 'docs/TEST_LAYOUT_VERIFICATION','docs/benchmarks')):
  c='非现行限制';reason='历史事实、原始验证输出或实测样本；修改会伪造历史，现行支持面见README';status='证据保留'
 elif f.startswith('tests/'):
  c='测试契约/样本';reason='测试输入、期望、跨平台前提或安全负例；版本/范围旧策略的改动详见test-policy-diff.patch，其余断言未放宽';status='保留断言'
 elif f in ('README.md','docs/DEVELOPMENT_GUIDE.md','docs/CONFIGURATION_REFERENCE.md'):
  c='文档/契约';reason='S43同步当前依赖、动态矩阵与平台事实；产品示例/参数与协议约束不当支持版本上下限';status='现行说明已同步'
 elif f=='docs/TEST_LAYOUT.md':
  c='文档/契约';reason='S24/S25已删除目录白名单说明；历史计数保留并标明非当前门槛';status='当前规则已同步'
 elif f.startswith('docs/'):
  c='文档/契约';reason='维护接口、历史证据、测试结果或产品设计约定；不是执行器版本门禁';status='保留语义'
 elif f.startswith('tools/builder/_vendor/'):
  c='外部/上游语法';reason='TOML1.0控制字符/语法与Python递归能力；typing.Final运行期导入已修复，未改变TOML断言';status='语法保留'
 elif f.startswith(('launcher/src/sha3.h','tools/builder/vendor/')):
  c='协议/外部ABI';reason='Keccak轮数/位宽或上游MemoryModule与PE布局；受铁律保护，不能为解除资源策略改坏格式或内存安全';status='保留算法/ABI'
 elif f.startswith(('launcher/', 'tools/builder/native/')):
  c='正确性契约/语法命中';reason='C/C++ include、PE/ELF/Mach-O头长度、符号或原生架构验证；实际策略项已列S27/S38，未删除ABI检查';status='保护验证'
 elif f=='.github/workflows/validate.yml':
  c='验证职责/语法命中';reason='矩阵命名/目标平台分工、needs、always证据上传及七目标校验；不是过滤push/PR的条件。S01-S23改变策略，原生8腿保留';status='覆盖保留或增强'
 elif f.startswith('app/src/'):
  c='应用语义';reason='应用状态、版本值、Qt能力分支与配置字符串语法；不限制CI解释器选择';status='保留行为'
 elif f in ('app/pyproject.toml','app/pyproject.toml.example'):
  c='构建输入/外部ABI';reason='可编辑的精确runtime和产品版本、默认全源include=*、wheel坏架构负载排除；依赖pin与范围已解除';status='保留可编辑配置与ABI防护'
 elif f.startswith('.vscode/'):
  c='编辑器保护';reason='不让编辑器执行构建产物中的解释器；防止写坏签名包，非CI门禁排除';status='保护产物不变性'
 elif f.startswith('tools/builder/'):
  c='正确性契约/语法命中';reason='输入类型与路径安全、缓存摘要、目标ABI/原生闭包、可选产物/资源的处理；不能按数值命中删除。独立调度/版本/资源策略见S06-S41';status='保留断言与数据语义'
 elif f in ('tools/check_app_tests.py','tools/ci_gui_dependencies.py','tools/ci_release.py','tools/desktop_probe.py'):
  c='验证职责';reason='纯应用独立性与实际目标/Qt/发行内容验证；S29-S32取消固定版本/截止。SHA/路径/失败断言仍强制';status='验证保留'
 else:
  c='非限制命中';reason='源文件命名、迭代、作用域或注释用词；实际政策变更见策略表';status='无解除对象'
 r.update(classification=c,reason=reason,status=status)
 current=Path(f)
 if current.is_file():
  text=current.read_text(encoding='utf-8').splitlines();hits=[i for i,line in enumerate(text,1) if line==v]
  r['current_location']=f+':'+','.join(map(str,hits)) if hits else '原文已变更：见全量diff与策略表'
 counts[c]+=1
(p/'inventory-classified.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
(p/'inventory-classified.md').write_text('# 基线逐行候选审阅表\n\n表中1342行是正则候选，不能当成1342项独立限制。语法/协议/测试输入不是可取消的资源或版本门槛；不能把项目安全断言伪装为外部配额。\n\n|基线文件:行|原值|性质|处理/现值|现定位|\n|---|---|---|---|---|\n'+'\n'.join('|'+r['file']+':'+str(r['line'])+'|'+r['value'].replace('|','\\|')+'|'+r['classification']+'|'+r['status']+'；'+r['reason'].replace('|','\\|')+'|'+r['current_location']+'|' for r in rows)+'\n')
(p/'classification-counts.json').write_text(json.dumps(dict(counts),ensure_ascii=False,indent=2));print(dict(counts))
