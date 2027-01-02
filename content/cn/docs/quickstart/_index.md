---
title: "快速上手"
linkTitle: "快速上手"
weight: 3
no_list: true
description: "3 分钟用 Docker 或 Helm All-in-One 启动 HugeGraph（含示例图或全组件栈）、执行首个 Gremlin / Cypher 查询，并选择下一步组件。"
---

有 **Kubernetes** 时，优先用 **Helm 单机 All-in-One** 一次启动全栈；无 K8s 时，用 **Docker Compose / Docker** 在本地 **3 分钟**跑通 Apache HugeGraph。

## 1. 启动 HugeGraph

本地无 Kubernetes 时，优先用 **Docker Compose（Server + Hubble）** 开箱即带可视化界面：

```bash {tab="Docker Compose（Server + Hubble）"}
# Server (8080) + Hubble (8088), Compose v2.23.1+
curl -fsSL https://raw.githubusercontent.com/apache/hugegraph/master/docker/docker-compose.yml \
  | docker compose -f - up -d --wait

# 可选：加 Vermeer 图计算 (6688, latest, auth=none)
curl -fsSL https://raw.githubusercontent.com/apache/hugegraph/master/docker/docker-compose.yml \
  | docker compose -f - --profile vermeer up -d --wait
```
```bash {tab="Docker 单机（仅 Server）"}
# 无可视化界面；此示例使用当前镜像
docker run -d --name hugegraph-server \
  -p 127.0.0.1:8080:8080 \
  -e PRELOAD=true \
  hugegraph/hugegraph:latest
```

> 默认仅绑定 `127.0.0.1`；停止命令、端口变量与多节点拓扑见 [Docker Compose 指南](/cn/docs/guides/hugegraph-docker-cluster/)。

### 可选：Helm 最小全功能 All-in-One（K8s）

有 Kubernetes 环境时，一条命令即可拉起 **1 PD + 1 Store + 1 Server + Hubble + Vermeer（图计算）** 完整体验栈：

```bash
helm pull oci://ghcr.io/hugegraph/hugegraph-helm --devel --untar
helm install hugegraph ./hugegraph-helm -n hugegraph \
  -f ./hugegraph-helm/values-single.yaml \
  --set vermeer.enabled=true \
  --create-namespace --wait --timeout 10m
```

分布式集群与更多参数详见 [Kubernetes / Helm 部署](/cn/docs/quickstart/hugegraph/hugegraph-helm/)。

## 2. 等待并探活

以下探活和查询示例适用于当前主线的 Docker 部署。Helm 部署请先运行 `kubectl -n hugegraph port-forward svc/hugegraph-server 8080:8080`。Helm 默认启用鉴权，请按 [Helm 指南](/cn/docs/quickstart/hugegraph/hugegraph-helm/) 获取管理员密码，并在需要鉴权的请求中添加 `-u admin:<password>`。以下示例适用于当前主线；1.7.0 请参考 {{< version-doc-link version="1.7" path="docs/" label="1.7 文档" />}}。

约 15–30 秒后检查服务端版本接口：

```bash
curl -fsS http://127.0.0.1:8080/versions
```

看到 JSON 版本信息即表示 Server 已就绪。

## 3. 执行你的第一个图查询

启用鉴权时，请提供相应的授权请求头，参见[鉴权指南](/cn/docs/config/config-authentication/)。

```bash {tab="Cypher"}
curl -fsS -X POST http://127.0.0.1:8080/graphspaces/DEFAULT/graphs/hugegraph/cypher \
  -H "Content-Type: application/json" \
  -d '{"cypher":"MATCH (n) RETURN n LIMIT 5"}'
```
```bash {tab="Gremlin"}
curl -fsS -X POST http://127.0.0.1:8080/gremlin \
  -H "Content-Type: application/json" \
  -d '{"gremlin":"g.V().limit(5).valueMap(true)","aliases":{"graph":"DEFAULT-hugegraph","g":"__g_DEFAULT-hugegraph"}}'
```

{{< asciinema file="/casts/quickstart-demo.cast" title="快速上手实录（Docker + PRELOAD=true 启动、探活与查询）" speed="1" idleTimeLimit="2" markers="0.2:启动 Server,2.53:探活 /versions,5.42:Cypher 查询,9.43:Gremlin 查询" >}}

## 下一步按场景选择

- [图查询示例](/cn/docs/language/hugegraph-example/) — 从零建模 Schema、写入人物关系图谱并对比 Gremlin 3.8 / Cypher
- [HugeGraph-Hubble](/cn/docs/quickstart/toolchain/hugegraph-hubble/) — 打开 Web 可视化工作台管理图与执行 Text2GQL
- [Kubernetes / Helm 部署](/cn/docs/quickstart/hugegraph/hugegraph-helm/) — 生产级分布式集群（Server + PD + Store + Hubble）
- [图计算（Vermeer / Computer）](/cn/docs/quickstart/computing/) — 运行 PageRank、社区发现与环检测等 OLAP 算法
- [HugeGraph-AI（GraphRAG / Ontogeny / MCP）](/cn/docs/quickstart/hugegraph-ai/) — 构建知识图谱问答、本体平台与 Agent 工具
- [SeaTunnel / Loader 数据导入](/cn/docs/quickstart/toolchain/import/) — 批量导入或通过 SeaTunnel 3.0+ 做跨库图迁移
{.cards}

> 清理测试环境：
> - **Docker 单机**：`docker rm -f hugegraph-server`
> - **Docker Compose（无本地文件）**：`curl -fsSL https://raw.githubusercontent.com/apache/hugegraph/master/docker/docker-compose.yml | docker compose -f - down`（若启用了 Vermeer，加 `--profile vermeer`）
