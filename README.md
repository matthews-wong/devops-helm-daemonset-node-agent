# devops-helm-daemonset-node-agent

A small Helm chart that runs one log-tailing agent per node as a DaemonSet.
It is a worked example of the settings a node-level workload usually gets wrong:

- tolerations so the agent also lands on tainted nodes (control plane, dedicated pools)
- a bounded rolling update (`maxUnavailable`) so a bad image never takes out every node at once
- a read-only `hostPath` mount for `/var/log`, with everything else locked down
- a high `priorityClassName`, so the agent is not evicted before the workloads it observes

## Layout

```
charts/node-agent/    the chart
scripts/              validation helpers
```

## Usage

```sh
helm lint charts/node-agent
helm template node-agent charts/node-agent -f charts/node-agent/values-prod.yaml
helm install node-agent charts/node-agent -n logging --create-namespace
```

## Validation

`make validate` runs `helm lint`, renders both environment value files and checks
the output with `kubeconform`. See the Makefile for the exact commands.

## Design notes

- `tolerations: [{operator: Exists}]` is the default so the agent covers every node.
  Narrow it in your values if some pools should stay unobserved.
- `maxUnavailable` is `1` in prod, so a broken image stops after one node, and `100%`
  in dev for fast iteration.
- The config checksum annotation restarts the pods when the ConfigMap changes.
- `scripts/check_daemonset.py` fails the build if a values change drops a probe, a limit,
  a toleration, or makes the host log mount writable.
- Validated with Helm v4 and kubeconform v0.6.7 against Kubernetes 1.33.
