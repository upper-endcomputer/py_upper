|文件:行|原值|分类|作用与处理依据|
|---|---|---|---|
|.github/workflows/validate.yml:10|    branches: [develop]|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:11|    tags: ['v*']|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:13|    branches: [develop]|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:19|concurrency:|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:22|  queue: max|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:30|  PYTHON_STABLE: &python-stable '3.15.2'|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:36|    timeout-minutes: 360|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|.github/workflows/validate.yml:43|          fetch-depth: 0|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:73|    timeout-minutes: 360|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|.github/workflows/validate.yml:76|      fail-fast: false|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:78|        python-version: ['3.8', '3.9', '3.10', '3.11', '3.12', '3.13', '3.14', *python-stable]|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:86|          python-version: ${{ matrix.python-version }}|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:107|          python -m pip install -U 'pip<25.1' 'setuptools' 'pytest<8' wheel 'Cython>=3.1,<3.3'|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:122|          retention-days: 90|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:127|    timeout-minutes: 360|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|.github/workflows/validate.yml:129|      fail-fast: false|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:144|            dependencies: '["pyserial==3.5"]'|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:158|            dependencies: '["PySide2==5.15.2.1"]'|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:179|          python-version: ${{ env.PYTHON_STABLE }}|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:195|          BUILDER_CI_DEPENDENCIES: ${{ matrix.dependencies \|\| '["PySide6==6.12.0", "pyserial==3.5", "bleak==3.0.2", "qasync==0.28.0"]' }}|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:238|        run: python -m pip install -U pip setuptools wheel 'Cython>=3.1,<3.3' pytest|自设|项目选择的依赖版本/范围；包自身Requires-Python另行取证，不能混为一谈。|
|.github/workflows/validate.yml:373|          retention-days: 90|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:384|          retention-days: 90|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:396|          retention-days: 90|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:413|          retention-days: 90|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:416|    timeout-minutes: 360|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|.github/workflows/validate.yml:426|          python-version: ${{ env.PYTHON_STABLE }}|自设|调度/版本选择政策；queue:max容量100是外部配额，但选择串行group本身是自设。|
|.github/workflows/validate.yml:510|          retention-days: 90|外部|公开仓库平台上限90天，需遵守仓库/平台设置。|
|.github/workflows/validate.yml:517|    timeout-minutes: 360|外部|GitHub托管单job最长360分钟；配置不能超过平台上限。|
|tools/builder/config.py:54|CYTHON_MIN_PYTHON = (3, 8)|自设|基于此前固定系列写死；最新Cython3.3.2外部Requires-Python已是>=3.9，旧常量不能直接当外部事实。|