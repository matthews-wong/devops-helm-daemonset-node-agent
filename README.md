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
