---
title: "HugeGraph Computing (OLAP)"
linkTitle: "HugeGraph Computing (OLAP)"
weight: 4
icon: fa-solid fa-diagram-project
---

The HugeGraph-Computer repository contains two graph computing systems with different deployment and runtime models. Start with **Go Vermeer** for general graph algorithms. Consider **Java Computer** (BSP/Pregel) only at **10B–100B+ edge scale**, where massive-dataset and HDD-backed execution are required. Both can connect to HugeGraph, but their configuration and job entry points are not interchangeable.

### Default entry: Vermeer (in-memory real-time whole-graph computing)

```text {lineNos=false wrap=false}
   ┌──────────┐   metadata   ┌──────────┐
   │  Master  │ ───────────► │    PD    │
   └────┬─────┘              └──────────┘
        │ schedule
        ▼
   ┌──────────┐     scan     ┌──────────┐
   │ Workers  │ ───────────► │  Store   │
   │          │  REST write  ├──────────┤
   │          │ ───────────► │  Server  │ (output.type=hugegraph)
   └──────────┘              └──────────┘
```

With `load.type=hugegraph`, the Vermeer master queries PD for partition metadata and workers scan HStore Store partitions directly. Workers write results through the Server REST API only when `output.type=hugegraph`; other input sources or output settings do not require those connections.

> [!DETAILS]- Java Computer (for 10B–100B+ scale and HDD-backed workloads only)
>
> ```text {lineNos=false wrap=false}
>    ┌──────────┐    submit    ┌──────────┐    BSP     ┌──────────┐
>    │  Config  │ ───────────► │  Master  │ ◄────────► │   etcd   │
>    └──────────┘              └────┬─────┘            └──────────┘
>                                   │ coordinate
>                                   ▼
>                              ┌──────────┐    REST    ┌──────────┐
>                              │ Workers  │ ◄────────► │  Server  │
>                              │          │    HDFS    ├──────────┤
>                              │          │ ◄────────► │   HDFS   │ (optional)
>                              └──────────┘            └──────────┘
> ```
>
> Job configuration can be submitted through the Kubernetes Operator or YARN. Workers read graph data through the HugeGraph Server REST API and can write results back according to the output configuration. With HDFS input or output, workers access HDFS directly. The master uses etcd to coordinate BSP jobs.

- [Vermeer Quick Start](./hugegraph-vermeer.md) — Memory-first high-performance graph computing engine for fast OLAP algorithms.
- [Computer Quick Start](./hugegraph-computer.md) — Distributed Java BSP/Pregel computing framework for large-scale iterative graph analysis.
- [Computer Configuration Reference](./hugegraph-computer-config.md) — Configuration properties for Computer jobs and Kubernetes CRD resources.
- [OLAP Algorithms](/docs/quickstart/computing/olap-algorithms/) — Browse built-in algorithms and their output types.
- [Vermeer Operations](/docs/quickstart/computing/vermeer-operations/) — Manage credentials, readiness, and scheduling.
- [OLAP Upgrade](/docs/quickstart/computing/olap-upgrade/) — Upgrade Computer and Vermeer to 1.8.0.
- [Vermeer REST API](/docs/clients/restful-api/vermeer/) — Explore Master routes and administration endpoints.
- [Vermeer Python Client](/docs/quickstart/hugegraph-ai/vermeer-python-client/) — Submit Vermeer tasks from Python.
- [Computer Source Code](https://github.com/apache/hugegraph-computer) — Source repository containing both Vermeer and Computer engines.
{.cards}
