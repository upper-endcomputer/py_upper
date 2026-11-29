import importlib.util
from pathlib import Path
import sys
root=Path.cwd();sys.path.insert(0,str(root/'tools'))
spec=importlib.util.spec_from_file_location('contract',root/'tests/tools/test_build_tool_compat.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
original=root/'.github/workflows/validate.yml'
candidate=root/'.tmp/ci-audit/round9/unfiltered.yml'
candidate.write_text(original.read_text().replace('    branches: [develop]\n','').replace("    tags: ['v*']\n",''))
m.VALIDATION_WORKFLOW=candidate
m.test_ci_triggers_are_scoped_to_develop()
