# Claim Matrix 0.1.0 · 快速开始 / Quick start

[English README](README.md) · [中文 README](README.zh-CN.md) · [Official release / 正式发行版](https://github.com/QiujingQuinn/claim-matrix/releases/tag/v0.1.0)

## 1. Download / 下载

Create a new local directory. Download the [Wheel](https://github.com/QiujingQuinn/claim-matrix/releases/download/v0.1.0/qiujing_claim_matrix-0.1.0-py3-none-any.whl) and [SHA256SUMS](https://github.com/QiujingQuinn/claim-matrix/releases/download/v0.1.0/SHA256SUMS) into it. Install a currently security-patched Python in the verified matrix (Windows/macOS 3.14; Linux 3.11–3.14). No PyPI package is claimed. / 新建本地目录，下载两个正式附件，安装已验证且具当前安全补丁的 Python。无需下载源码；未发布 PyPI。

## 2. Verify / 核验

Run in that directory. Compare the output with `SHA256SUMS`; do not install if it differs. / 在该目录运行并与校验文件比对，不一致立即停止。

Windows PowerShell:

```powershell
Get-FileHash ./qiujing_claim_matrix-0.1.0-py3-none-any.whl -Algorithm SHA256
Get-Content ./SHA256SUMS
```

Linux:

```sh
sha256sum -c SHA256SUMS
```

macOS:

```sh
shasum -a 256 -c SHA256SUMS
```

Expected SHA-256 / 正式制品预期哈希：`2e7097a59eec109b4be9847f9e8902d59459379e0c302e09ad9d812d9428c84a`. Hashes check integrity, not signatures or software safety. / 哈希仅用于完整性检查，不等于签名或安全认证。

## 3. Install and start / 安装启动

Windows PowerShell (Python 3.14 launcher):

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install --no-index --no-deps qiujing_claim_matrix-0.1.0-py3-none-any.whl
.venv\Scripts\python.exe -m claim_matrix --version
.venv\Scripts\python.exe -m claim_matrix ui --workspace claim-matrix-workspace.sqlite3
```

Linux/macOS (ensure `python3` selects a verified security-patched interpreter / 确认解释器符合已验证安全版本)：

```sh
python3 --version
python3 -m venv .venv
.venv/bin/python -m pip install --no-index --no-deps qiujing_claim_matrix-0.1.0-py3-none-any.whl
.venv/bin/python -m claim_matrix --version
.venv/bin/python -m claim_matrix ui --workspace claim-matrix-workspace.sqlite3
```

Open http://127.0.0.1:8765/ and load the fictional demo: four claims, three allowed and one blocked. / 浏览器打开本机地址，加载虚构示例并执行全部预检：4 条主张、3 条允许、1 条阻断。保存或导出草稿后再切换语言；停止服务后备份工作区。 Save/export drafts before switching languages; back up after stopping the server. Do not expose the server to a network or process sensitive data. / 不得将服务暴露到网络或处理敏感数据。

## 4. Optional source checkout / 可选源码方式

Download the tagged source from the release and create `dist/` inside the extracted source directory. Put the verified Wheel there, then use `start-windows.cmd` or `bash start-linux-macos.sh`. These launchers use the available local interpreter; verify its version and existing virtual environment first. / 若使用源码自带启动脚本，在解压后的源码根目录新建 `dist/`，放入已核验的 Wheel，再运行脚本；先确认本地解释器及已有虚拟环境符合支持范围。 For developers see [build instructions](docs/build.md), [data contract](docs/data-contract.md) and the [README](README.md). The tagged source and release wheel remain immutable in this documentation update; main may contain newer documentation. / 此次文档更新不改变已发布 Tag 和 Wheel，main 可含更新的文档。
