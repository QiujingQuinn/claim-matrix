# Contributing / 贡献指南

Use fictional inputs only. Describe the problem, expected and observed behavior, version and OS, and a minimal reproducible example. For changes, run the complete unittest and baseline suites; document changed rules, schema or CLI behavior in both languages. Avoid unrelated changes and preserve attribution. Contributions to original code use Apache-2.0; see [LICENSING.md](LICENSING.md) for other assets. Security reports follow [SECURITY.md](SECURITY.md).

只使用虚构输入。提供问题、预期与实际结果、版本、系统及最小复现。提交改动前运行完整 unittest 和原始断言，双语更新规则、Schema 或 CLI 变化，保留归因，不混入无关改动。代码贡献采用 Apache-2.0，其他资产参见许可说明；安全问题按安全政策私下报告。

## Maintenance / 维护

Dependabot proposals require manual review; no automatic merge. Recheck Action SHAs and dependency advisories; a build-backend update must also update the pinned hash and qualification configuration together, then rerun qualification. Update `manifest.sha256` for every authorized source change. Scheduled audit jobs report findings; medium/high static findings and returned dependency advisories fail the security job for review. Known advisories not returned by scanners remain subject to manual review. Development CI artifacts are not release assets. / Dependabot 更新需人工审核，不自动合并；构建依赖更新须同步固定哈希及验收配置，重新验收；每次授权源码变更同步哈希清单。定期扫描中高严重度静态发现及返回的依赖公告触发失败复核，扫描未返回的已知公告仍须人工检查。开发 CI 制品不是正式发行附件。

### Dependency update and integrity review / 依赖更新与完整性审核

CI tests pushes to `main`, pull requests targeting `main`, and manual dispatches; tags do not trigger a duplicate build on the current workflow. Scheduled runs perform security reporting only. The released tag retains its original workflow. Cancelled runner jobs are not successful tests; retry the cancelled job from Actions. Do not use `continue-on-error` to hide a required test failure.

Dependabot opens review proposals, not automatic approvals. A proposal changing a listed file is expected to fail qualification until the maintainer reviews the actual diff, verifies upstream release provenance, full Action SHA or dependency version, and updates the corresponding manifest entry. On the proposal branch after reviewing the exact change, run:

```sh
python scripts/refresh_manifest.py .github/workflows/ci.yml
```

For a reviewed build dependency change, update all associated pins and backend hashes together, then explicitly list every reviewed changed manifest path. The helper refuses unlisted paths, missing files, symlinks, duplicates and any unrelated hash mismatch; it never adds new entries or runs automatically in CI. Inspect the diff, commit the manifest on the proposal branch and require the full qualification and security checks before a manual merge. New files or removals require an explicit manifest-list review. Do not update a released tag or replace its wheel to repair CI.

当前工作流仅在 main 推送、目标为 main 的 PR 及手动触发时执行构建测试；定时任务只做安全扫描，新配置不因 Tag 重复构建。已发布 Tag 保留历史工作流。运行器取消不等于通过，应在 Actions 中重试对应任务，不以忽略错误代替测试。

Dependabot 仅提出审核申请。清单所列文件发生变化后，预检应保持阻断，直至维护者核查实际差异、上游来源、完整 Action SHA 或依赖版本，并在提案分支使用上方命令更新指定文件的哈希。构建依赖变更须同步全部固定版本及后端哈希，并显式列出每个已审核变更路径。工具拒绝未列入清单的路径、缺失文件、符号链接、重复条目及其他文件的哈希不匹配，不自动添加条目，也不在 CI 自动运行。检查差异后提交清单，完整验收及安全扫描通过方可人工合并；新增或删除文件须单独复核清单范围。不为修复 CI 修改正式 Tag 或替换 Wheel。
