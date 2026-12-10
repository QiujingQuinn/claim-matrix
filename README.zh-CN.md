# Claim Matrix · 事实主张与证据治理工具

**版本：0.1.0｜作者：秋鲸 Quinn｜[English](README.md)**

[![Release v0.1.0](https://img.shields.io/badge/release-v0.1.0-blue)](https://github.com/QiujingQuinn/claim-matrix/releases/tag/v0.1.0) [![CI](https://github.com/QiujingQuinn/claim-matrix/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/QiujingQuinn/claim-matrix/actions/workflows/ci.yml) [![Code license](https://img.shields.io/badge/code-Apache--2.0-blue)](LICENSING.md)

**首发：2026-12-10** · [下载正式版本](https://github.com/QiujingQuinn/claim-matrix/releases/tag/v0.1.0) · [快速开始](START-HERE.md) · [固定源码](https://github.com/QiujingQuinn/claim-matrix/tree/v0.1.0) · [私密漏洞反馈](https://github.com/QiujingQuinn/claim-matrix/security/advisories/new)

面向开发者、研究者和企业品牌／知识管理人员的本地事实主张及证据治理工具。登记带范围、期限和版本的主张、人工审查过的证据及其映射，进行发布规则预检、人工输入限定值核对和依赖查询。不会自动核实证据真假、理解实际网页内容、判断法律合规或证明 GEO 效果。示例均为虚构；无第三方运行依赖、无需联网或付费 API。单用户、本机 IPv4 回环界面，不是生产级安全边界；不要暴露于公网或处理敏感数据。

## 核心工作流

登记主张和证据 → 人工审核映射 → 发布预检 → 保存版本与查询已登记依赖。导入导出仅交换记录，不自动采集网页或判定事实真伪。

```mermaid
flowchart LR
  A[主张登记] --> C[人工审核证据映射]
  B[证据登记] --> C
  C --> D[发布预检]
  D --> E[审核或阻断]
  C --> F[版本快照与依赖查询]
```

## 安装及启动

请使用下方已验证平台矩阵中的 Python 版本，并安装当前安全补丁。在独立虚拟环境安装经核验的对应 Wheel，从[正式 Release](https://github.com/QiujingQuinn/claim-matrix/releases/tag/v0.1.0)下载 [Wheel](https://github.com/QiujingQuinn/claim-matrix/releases/download/v0.1.0/qiujing_claim_matrix-0.1.0-py3-none-any.whl) 与 [SHA256SUMS](https://github.com/QiujingQuinn/claim-matrix/releases/download/v0.1.0/SHA256SUMS)，先按[快速开始](START-HERE.md)核验哈希。下方命令在含 Wheel 的目录执行，不要求源码或 `dist/`。不声称已在 PyPI 发布。源码构建参见[构建说明](docs/build.md)。正式自动化验收矩阵与待补测兼容性目标分开记录。


### 平台验收

| 系统 | Python 3.11 | Python 3.12 | Python 3.13 | Python 3.14 |
|---|---|---|---|---|
| Linux | 通过 | 通过 | 通过 | 通过 |
| Windows | 待补测 | 待补测 | 待补测 | 通过 |
| macOS | 待补测 | 待补测 | 待补测 | 通过 |

表中记录 [第四轮 CI](https://github.com/QiujingQuinn/claim-matrix/actions/runs/48489599622) 的自动化构建、安装与测试结果，不代表所有安装环境或浏览器交互已获认证。六组待补测任务因无法取得满足安全基线的 Python 制品而未执行软件测试。正式 CI 矩阵覆盖六组已通过组合；当前提交的实际状态以 [Actions](https://github.com/QiujingQuinn/claim-matrix/actions) 为准。待补测组合尚未验证，并非已知不兼容。验收下限仍分别为 3.11.18、3.12.16、3.13.18 和 3.14.11；应安装当前安全补丁并复核安全公告。

```sh
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: . .venv/bin/activate
python -m pip install --no-index --no-deps qiujing_claim_matrix-0.1.0-py3-none-any.whl
claim-matrix --version
claim-matrix ui --workspace claim-matrix-workspace.sqlite3
```

浏览器打开 `http://127.0.0.1:8765/`（如端口占用，使用 `--port 8766`，打开相应地址）。页首可切换 English／简体中文，共用本地数据库及业务接口；切换会重新加载页面，请先保存或导出草稿。后端诊断、字段键及用户数据不翻译。首次为无数据空工作区，点击“加载虚构示例”并执行全部预检，应显示 4 条主张、3 条允许、1 条阻断。示例评估日期为 2026-12-08，不自动改为今天。2026-12-10，维护者报告在最终 CI 验收 Wheel 上完成 Windows 浏览器五项操作（示例预检、保存恢复、语言切换、XLSX 往返、规则阻断及历史查询），全部通过。该结果不是独立浏览器认证或其他平台交互验证；HTTP 测试不等于浏览器测试。

## 企业工作流

1. 新建、加载虚构示例，或导入本工具的 JSON/XLSX；导入只是草稿，不自动保存。
2. 六类对象分表、按中文表单编辑：事实主张 → 证据 → 证据映射 → 审核证据组 → 冲突与发布依赖。标明来源组、具体证据定位、权限、有效期、必要限定和责任人。复杂限定由名称及类型选择器录入；列表每行一项。先应用表单，再检查关联及校验。引用精确主张版本与证据记录 ID。
3. 执行全部预检；逐项核查实际内容时，手工录入实际字段值并勾选已确认项；值不符或字段缺少会阻断。系统不抽取原文、也不判断实际人工录入是否可信。
4. 填写变更原因并保存，关闭后重开同一数据库恢复最新版本。历史可导出；JSON 与 XLSX 导出为完整内部快照，CSV 为单表交换或报告。保存失败不提交草稿。
5. 已保存的主张语义字段（主体、谓词、值、单位、限定、必要项）和证据内容身份（逻辑 ID、版本、来源组、定位、有效期）在该工作区内不可同键改写，包括草稿已提交版本；使用“新版本”并重新核验证据。状态、披露许可、责任人、复核日期、证据可用性与访问范围可随新快照更新。移除当前记录不删除历史，仍须维护引用；不能在历史键上偷偷更换语义。未保存草稿可自由编辑。保存以当前修订号为条件，旧浏览器页不能覆盖新版本。

数据库默认当前目录 `claim-matrix-workspace.sqlite3`，可通过 `--workspace` 选择另一个本地文件；最多 200 次修订、每个原始快照上限 4 MiB。不同企业建议不同目录和数据库。快照内容 SHA-256 用于检查意外损坏，不认证作者、时间或真实性；SQLite 文件可被有本机权限者改写、复制或删除，未实现防篡改链、认证、加密、多人协作、可信时间戳和细粒度访问控制。退出程序后再复制数据库备份。关闭页面前须提交或导出未保存草稿。

## 原生 Excel

使用 `examples/demo.xlsx`（虚构）或 `examples/blank.xlsx`（空白模板）或界面导出的七表工作簿；不要更改表名、表头、元数据行或日期格式。`meta` 一行，六张数据表与 JSON 一致，主张表把市场、渠道、起止日期与值类型拆列。`value_type` 为 `text / integer / number / boolean`，`value` 按类型录入；日期必须是 `YYYY-MM-DD` 文本，含前导零的 ID 也使用文本。复合字段（`extra_qualifiers`、`required_parts`、`covers`、`evidence_ids`、`single_value_predicates`）仍用 JSON 对象或数组，如 `{}`、`["unit"]`；不熟悉者优先界面表单。仅支持该固定模板的 `.xlsx` 数据交换，不支持 `.xls`、宏、公式、外部链接或通用复杂 Excel。导出字符串作为文本，不执行公式，导入实际公式拒绝。单个文件 ≤4 MiB、压缩展开 ≤16 MiB、每表 ≤5000 行、单元格 ≤32767 字符；HTTP JSON 包装另有大小限制，接近边界的数据建议 CLI。实际测试为本工具与独立 Python XLSX 读写库交互，不是 Microsoft Excel 真机认证。

## CLI / SDK

```sh
claim-matrix init demo.json
claim-matrix validate demo.json
claim-matrix audit demo.json --at 2026-12-08 --output audit.json
claim-matrix audit demo.json --format csv --output audit.csv
claim-matrix gate demo.json CL-01 1 --market M1 --scope direct --at 2026-12-08 --fields entity predicate value unit market channel_scope interval
claim-matrix gate-values demo.json CL-01 1 --market M1 --scope direct --at 2026-12-08 --values examples/manual-values.json
claim-matrix impact demo.json CL-01 1
claim-matrix evidence-impact demo.json EV-04
claim-matrix export-table demo.json claims claims.csv
claim-matrix import-table demo.json claims updated.json claims.csv
claim-matrix export-xlsx demo.json matrix.xlsx
claim-matrix import-xlsx matrix.xlsx imported.json
claim-matrix workspace-save work.sqlite3 imported.json --expected 0 --reason "Initial import"
claim-matrix workspace-history work.sqlite3
claim-matrix workspace-load work.sqlite3 previous.json --revision 1
claim-matrix compare demo.json imported.json
```

`init --empty` 生成空库，使用前调整 `as_of`。`migrate examples/legacy.synthetic.json migrated.json` 迁移原研究合成数据，不推断审批或单值谓词。退出码 0=成功且无规则阻断，1=规则阻断或快照变化，2=非法输入/错误。示例全库 audit 返回 1 属预期；空库 0 条不等于质量通过。`gate` 为声明字段存在性的旧接口；`gate-values` 核对人工输入的具体值（区分类型）；`audit` 假定字段齐全。区间为日粒度半开区间；冲突仅限精确范围内已核验、批准、可披露的当前记录，不含单位转换、部分范围重叠或语义判断。

```python
from claim_matrix import Matrix, load
from claim_matrix.workspace import Workspace
from claim_matrix.xlsx import export_xlsx, import_xlsx
m = Matrix(load('demo.json'))
print(m.audit('2026-12-08'))
print(m.impact('CL-01', 1))
print(Workspace('work.sqlite3').get())
```

## 发布验证与研究依据

[第四轮 CI](https://github.com/QiujingQuinn/claim-matrix/actions/runs/48489599622) 固定提交 `07869824438639e75db5d5c403f1f49295019a53`：六组环境各通过 152 项自动化测试及 33 项原始合成断言，另有独立安全报告任务。Bandit 报告 3 项低严重度提示、无中高严重度提示；pip-audit 未返回指定构建依赖的公告，但不否定 [SECURITY.md](SECURITY.md) 中披露的已知构建风险。报告完成不是安全认证。研究依据：[企业 GEO 工程化实践（五）](https://github.com/QiujingQuinn/qiujing-research/blob/main/GEO/engineering-practice/05/brand-story-to-claim-matrix.md)。软件许可与研究文库版权独立；合成测试不能证明真实业务或 GEO 效果。

## 源码、测试与许可

经验证安装后执行 `python -m unittest discover -s tests -v`、`python baseline/validate_claim_matrix.py`。可选 `tests/browser_smoke.py` 使用 Playwright/Chromium，`tests/comparator_optional.py` 使用 jsonschema 和 openpyxl，均非运行依赖。参见[数据契约](docs/data-contract.md)。a5 已与固定版本 Open Knowledge 0.13.0 实际比较，但任务语义不同，不作总体排名。本工具不校验证据原文件哈希，不自动进行语义事实核查。远端 CI 结果及未验证目标见上方平台验收。许可范围为 Apache-2.0 代码、CC0-1.0 合成示例、CC BY 4.0 文档，详见 [LICENSING.md](LICENSING.md)。内置示例全部为虚构数据。

## 输入限制
拒绝无法映射到实际字段的必要项及无效人工输入。XLSX 导入限制 XML 深度为64、每解析部件节点为30万、单元格文本为32767字符；导出校验生成部件并保留回车字符。数据契约仍为 v1；以前被误接受的不规范快照需要人工修正，不自动迁移或判断语义真伪。
