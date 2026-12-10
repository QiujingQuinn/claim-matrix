# Build and verify / 构建与验证

Use a clean source tree from the reviewed source archive and a supported security-patched Python. Never add workspace files or unrelated data. Build with a verified build backend and inspect the wheel member names and RECORD before installation. Run `python scripts/qualify.py . /path/to/setuptools-84.2.1-py3-none-any.whl /path/to/new-output` (obtain the backend from the official PyPI release; SHA-256 is checked by the script); it copies only the reviewed manifest entries, checks the backend hash, builds offline, validates every wheel member, installs into a fresh virtual environment and runs all tests. The builder is not a runtime dependency.

在已审查源码包的干净目录中，使用已安装安全补丁的 Python 构建。不得混入工作区或无关资料。使用经校验的构建工具，安装前核对 Wheel 成员及 RECORD。运行 `python scripts/qualify.py . /path/to/setuptools-84.2.1-py3-none-any.whl /path/to/new-output`（从 PyPI 官方发布页获取构建依赖，脚本会校验 SHA-256），该流程仅复制审核清单文件，校验构建工具、离线构建、逐成员检查、干净安装并执行全部测试。构建工具不是运行依赖。

Current build backend / 当前构建工具: setuptools 84.2.1. See [SECURITY.md](../SECURITY.md) for the known build-time issue and mitigation. Do not assume a passing test suite certifies all platforms or eliminates security risks.
