# Security / 安全

Claim Matrix is a single-user, local loopback application, not an authenticated multi-user service. Keep the OS and Python security-patched, use trusted non-sensitive inputs, and back up your local workspace. Do not expose the HTTP server to a network. Local records and hashes are not tamper-proof. HTTP header, token, CSP, input-size, JSON and XML checks are defense in depth, not a guarantee against denial of service or local access.

Report suspected vulnerabilities privately via [Report a vulnerability privately](https://github.com/QiujingQuinn/claim-matrix/security/advisories/new) (when enabled), or a private channel agreed with the maintainer. Do not post exploit details, credentials, personal records or workspace files in public issues. Include version, OS, minimal fictional reproduction, and expected/observed behavior. The maintainer reports enabling private vulnerability reporting. If the form is unavailable, ask for a private contact without disclosing vulnerability details. No response SLA is promised.

构建安全：截至 2026-12-10，setuptools 84.2.1 存在 CVE-2026-145817（Unicode 文件排除匹配问题）。只使用显式白名单的干净源码目录构建，逐成员核对 Wheel 与 RECORD，不依赖排除规则保护私有文件；此措施降低相关风险但不修复第三方漏洞。构建前重新核查公告和补丁。参见 [build](docs/build.md)。

Build security: as of 2026-12-10, setuptools 84.2.1 is affected by CVE-2026-145817 (Unicode exclusion mismatch). Build from an explicitly allowlisted clean tree and verify every wheel member and RECORD; never rely on exclusion patterns to protect private files. This mitigates the specific inclusion risk but does not patch the dependency. Recheck advisories before building.

本软件为本机单用户应用，不提供多用户认证或生产隔离。及时更新系统及 Python 安全补丁，使用获授权的非敏感输入并备份本地工作区。不得将 HTTP 服务暴露到网络。记录与哈希不是防篡改保障。请求头、令牌、CSP、输入大小、JSON/XML 检查属于纵深防御，不保证免受拒绝服务或本地访问。

安全问题请使用[私密漏洞报告入口](https://github.com/QiujingQuinn/claim-matrix/security/advisories/new)（如已启用）或与维护者约定的私密渠道。禁止在公开 Issue 中提供漏洞细节、凭证、个人记录或工作区文件。请附版本、系统、虚构最小复现及预期/实际结果。维护者已确认启用私密报告；如入口不可用，仅询问私密联系方式，不披露漏洞细节。不承诺响应时限。
