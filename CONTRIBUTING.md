# Contributing / 贡献指南

Use fictional inputs only. Describe the problem, expected and observed behavior, version and OS, and a minimal reproducible example. For changes, run the complete unittest and baseline suites; document changed rules, schema or CLI behavior in both languages. Avoid unrelated changes and preserve attribution. Contributions to original code use Apache-2.0; see [LICENSING.md](LICENSING.md) for other assets. Security reports follow [SECURITY.md](SECURITY.md).

只使用虚构输入。提供问题、预期与实际结果、版本、系统及最小复现。提交改动前运行完整 unittest 和原始断言，双语更新规则、Schema 或 CLI 变化，保留归因，不混入无关改动。代码贡献采用 Apache-2.0，其他资产参见许可说明；安全问题按安全政策私下报告。

## Maintenance / 维护

Dependabot proposals require manual review; no automatic merge. Recheck Action SHAs and dependency advisories; a build-backend update must also update the pinned hash and qualification configuration together, then rerun qualification. Update `manifest.sha256` for every authorized source change. Scheduled audit jobs report findings; medium/high static findings and returned dependency advisories fail the security job for review. Known advisories not returned by scanners remain subject to manual review. Development CI artifacts are not release assets. / Dependabot 更新需人工审核，不自动合并；构建依赖更新须同步固定哈希及验收配置，重新验收；每次授权源码变更同步哈希清单。定期扫描中高严重度静态发现及返回的依赖公告触发失败复核，扫描未返回的已知公告仍须人工检查。开发 CI 制品不是正式发行附件。
