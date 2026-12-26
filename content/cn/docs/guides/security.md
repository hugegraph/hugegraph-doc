---
title: "报告安全问题"
linkTitle: "安全公告"
weight: 7
---

## 报告 Apache HugeGraph 的安全问题

> [!WARNING]
> **生产环境安全要求**
>
> HugeGraph 默认不启用用户认证。生产环境必须启用认证与授权、将 `white_ip.status` 设为 `enable` 并启用和维护 IP 白名单，同时按最小权限为账号授权；不得将 Gremlin、Cypher 等查询接口直接暴露到公网。白名单管理方式见 [IP 白名单 API](/cn/docs/clients/restful-api/other/)。生产部署还必须隔离 Server 进程，可使用 [Docker 或 Kubernetes](/cn/docs/quickstart/hugegraph/hugegraph-server/#31-使用-docker-容器-便于测试) 等容器环境。
>
> Server 标准配置将鉴权代理的审计记录写入 `audit-*.log`。部署时必须保留并限制这些日志的读取权限。`auth.audit_log_rate` 只控制每用户的最大日志输出速率，不是审计日志的启停开关。

从 1.8.0 起，默认的 Groovy 脚本模式（`policy`）会检查 Gremlin 查询和任务、Schema 模板及 Store 扫描过滤条件。
请保持认证与授权开启，通过 REST 管理接口操作账号和角色。升级前请验证已有脚本、序列化器和插件，并移除安装 SecurityManager 的 JVM 参数。

启用鉴权后，`policy` 模式会在执行脚本或字节码前检查目标图的 `GREMLIN` 资源权限（`EXECUTE`）。即使只计算常量表达式，也需要此权限。
在多图部署中发起同步查询时，请用 `aliases` 指定目标图或遍历源。每个目标都要通过检查。同步查询省略别名时，用户需要对所有已注册图拥有执行权限。
异步 Gremlin 任务由请求 URL 指定目标图，请勿传入 `aliases`。提交任务还需要目标图的任务权限。图数据的读写权限需单独授予。

迁移期间如需恢复旧行为，可在受影响的 Server 和 Store JVM 上设置 `-Dhugegraph.script.security.mode=legacy` 并重启。
这会关闭新增的脚本检查。请限制网络访问，使用 Java 17 至 23，并保持 Server 安全检查开启（`-s true`）。
Java 24 及以上版本无法安装 `HugeSecurityManager`，请保留 `policy` 模式。迁移完成后移除该参数并逐一重启。

> [!WARNING]
> **漏洞报告范围**
>
> 近期社区已收到较多关于图查询语言灵活性的安全反馈。在 HugeGraph 安全体系整体重构完成前，对于在**不启用或跳过 Auth 系统/避开授权身份**的前提下执行 DSL 查询的情况，此类已知风险将**不再单独视为新漏洞**进行处理。
>
> 如果在**已开启 Auth 系统**的环境中仍能以**匿名或未授权身份访问**并利用漏洞，或者成功**绕过 IP 白名单 / 逃逸容器**造成严重越权或底层系统破坏，仍属于高危安全漏洞，欢迎向社区报告。

遵循 ASF 的规范，HugeGraph 社区对**解决修复**项目中的安全问题保持非常积极和开放的态度。

我们强烈建议用户首先向我们的独立安全邮件列表报告此类问题，相关详细的流程规范请参考 [ASF SEC](https://www.apache.org/security/committers.html) 守则。

请注意，安全邮件组适用于报告**未公开**的安全漏洞并跟进漏洞处理的过程。常规的软件 `Bug/Error` 报告应该使用 `Github Issue/Discussion`  或是 `HugeGraph-Dev` 邮箱组。发送到安全邮件组但与安全问题无关的邮件将被忽略。

独立的安全邮件 (组) 地址为： `security@hugegraph.apache.org` 

安全漏洞处理大体流程如下：

- 报告人私下向 Apache HugeGraph SEC 邮件组报告漏洞 (尽可能包括复现的版本/相关说明/复现方式/影响范围等)
- HugeGraph 项目安全团队与报告人私下合作/商讨漏洞解决方案 (初步确认后可申请 `CVE` 编号予以登记)
- 项目创建一个新版本的受漏洞影响的软件包，以提供修复程序
- 合适的时间可公开漏洞的大体问题 & 描述如何应用修复程序 (遵循 ASF 规范，公告中不应携带复现细节等敏感信息)
- 正式的 CVE 发布及相关流程同 ASF-SEC 页面

## 已发现的安全漏洞 (CVEs)

### [HugeGraph](https://github.com/apache/hugegraph) 主仓库 (Server/PD/Store)

- [CVE-2024-27348](https://www.cve.org/CVERecord?id=CVE-2024-27348): HugeGraph-Server - Command execution in gremlin
- [CVE-2024-27349](https://www.cve.org/CVERecord?id=CVE-2024-27349): HugeGraph-Server - Bypass whitelist in Auth mode
- [CVE-2024-43441](https://www.cve.org/CVERecord?id=CVE-2024-43441): HugeGraph-Server - Fixed JWT Token (Secret)
- [CVE-2025-26866](https://www.cve.org/CVERecord?id=CVE-2025-26866): HugeGraph-Server - RAFT and deserialization vulnerability

### [HugeGraph-Toolchain](https://github.com/apache/hugegraph-toolchain) 仓库 (Hubble/Loader/Client/Tools/..)

- [CVE-2024-27347](https://www.cve.org/CVERecord?id=CVE-2024-27347): HugeGraph-Hubble - SSRF in Hubble connection page
