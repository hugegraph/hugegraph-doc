---
title: "Quick Start"
linkTitle: "Quick Start"
weight: 3
no_list: true
description: "Start HugeGraph with Docker or Helm All-in-One in minutes, run a Gremlin or Cypher query, and choose your next component."
---

With **Kubernetes**, start with **Helm single-node All-in-One** for the full stack. Without Kubernetes, run Apache HugeGraph locally with **Docker Compose / Docker** in **three minutes**.

## 1. Start HugeGraph

Without Kubernetes, prefer **Docker Compose (Server + Hubble)** so you get the visual workbench out of the box:

```bash {tab="Docker Compose (Server + Hubble)"}
# Server (8080) + Hubble (8088), Compose v2.23.1+
curl -fsSL https://raw.githubusercontent.com/apache/hugegraph/master/docker/docker-compose.yml \
  | docker compose -f - up -d --wait

# Optional: add Vermeer graph computing (6688, latest, auth=none)
curl -fsSL https://raw.githubusercontent.com/apache/hugegraph/master/docker/docker-compose.yml \
  | docker compose -f - --profile vermeer up -d --wait
```
```bash {tab="Docker (Server only)"}
# No visual UI; this example uses the current image
docker run -d --name hugegraph-server \
  -p 127.0.0.1:8080:8080 \
  -e PRELOAD=true \
  hugegraph/hugegraph:latest
```

> Ports bind to `127.0.0.1` by default. See the [Docker Compose guide](/docs/guides/hugegraph-docker-cluster/) for stop commands, overrides, and HStore topologies.

### Optional: Helm minimal All-in-One (K8s)

With Kubernetes available, one command brings up the full **1 PD + 1 Store + 1 Server + Hubble + Vermeer (graph computing)** stack:

```bash
helm pull oci://ghcr.io/hugegraph/hugegraph-helm --devel --untar
helm install hugegraph ./hugegraph-helm -n hugegraph \
  -f ./hugegraph-helm/values-single.yaml \
  --set vermeer.enabled=true \
  --create-namespace --wait --timeout 10m
```

See [Kubernetes / Helm](/docs/quickstart/hugegraph/hugegraph-helm/) for distributed clusters and full options.

## 2. Wait and check readiness

The following readiness and query examples target the Docker setup on current master. For Helm, first forward the Server service with `kubectl -n hugegraph
port-forward svc/hugegraph-server 8080:8080`. Helm enables authentication by default; obtain the generated admin password as described in the [Helm
guide](/docs/quickstart/hugegraph/hugegraph-helm/#4-authentication-and-secrets) and add `-u admin:<password>` to authenticated requests. The examples below
target current master; for 1.7.0 use the {{< version-doc-link version="1.7" path="docs/" label="1.7 documentation" />}}.

After about 15–30 seconds, check the version endpoint:

```bash
curl -fsS http://127.0.0.1:8080/versions
```

A JSON version response indicates that Server is ready.

## 3. Run your first graph query

For an authenticated Server, supply the appropriate authorization header; see the [authentication guide](/docs/config/config-authentication/).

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

{{< asciinema file="/casts/quickstart-demo.cast" title="Quick Start walkthrough (Docker + PRELOAD=true startup, readiness, and queries)" speed="1" idleTimeLimit="2" markers="0.2:Start Server,2.53:Check /versions,5.42:Cypher query,9.43:Gremlin query" >}}

## Choose your next step

- [Graph query example](/docs/language/hugegraph-example/) — Build a schema and a graph of people, then compare Gremlin 3.8 and Cypher
- [HugeGraph-Hubble](/docs/quickstart/toolchain/hugegraph-hubble/) — Manage and query graphs in a visual workbench
- [Kubernetes / Helm deployment](/docs/quickstart/hugegraph/hugegraph-helm/) — Deploy a distributed cluster with Server, PD, Store, and Hubble
- [Graph computing](/docs/quickstart/computing/) — Run PageRank, community detection, and other OLAP algorithms
- [HugeGraph-AI](/docs/quickstart/hugegraph-ai/) — Build graph question answering, ontology, and agent tools
- [SeaTunnel / Loader import](/docs/quickstart/toolchain/import/) — Import data in bulk or migrate graphs with SeaTunnel 3.0+
{.cards}

> Clean up the test environment:
> - **Docker (Server only):** `docker rm -f hugegraph-server`
> - **Docker Compose (streamed, no local file):** `curl -fsSL https://raw.githubusercontent.com/apache/hugegraph/master/docker/docker-compose.yml | docker compose -f - down` (add `--profile vermeer` if you started Vermeer)
