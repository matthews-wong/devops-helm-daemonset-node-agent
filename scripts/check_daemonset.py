"""Check a rendered node-agent DaemonSet for the settings a node-level agent needs."""
import sys

import yaml

REQUIRED_PROBES = ("startupProbe", "livenessProbe", "readinessProbe")


def find_daemonset(docs):
    for doc in docs:
        if doc and doc.get("kind") == "DaemonSet":
            return doc
    raise ValueError("no DaemonSet in the rendered manifests")


def check(daemonset):
    problems = []
    spec = daemonset["spec"]["template"]["spec"]
    name = daemonset["metadata"]["name"]

    if not spec.get("tolerations"):
        problems.append(f"{name}: no tolerations, tainted nodes would run without an agent")
    if not spec.get("priorityClassName"):
        problems.append(f"{name}: priorityClassName is not set")
    if "maxUnavailable" not in daemonset["spec"]["updateStrategy"].get("rollingUpdate", {}):
        problems.append(f"{name}: rolling update has no maxUnavailable")

    volumes = {v["name"]: v for v in spec.get("volumes", [])}
    for container in spec["containers"]:
        cname = container["name"]
        for probe in REQUIRED_PROBES:
            if probe not in container:
                problems.append(f"{name}/{cname}: missing {probe}")
        limits = container.get("resources", {}).get("limits", {})
        if not {"cpu", "memory"} <= set(limits):
            problems.append(f"{name}/{cname}: cpu and memory limits are both required")
        sc = container.get("securityContext", {})
        if sc.get("readOnlyRootFilesystem") is not True:
            problems.append(f"{name}/{cname}: root filesystem must be read-only")
        if sc.get("allowPrivilegeEscalation") is not False:
            problems.append(f"{name}/{cname}: allowPrivilegeEscalation must be false")
        if sc.get("capabilities", {}).get("drop") != ["ALL"]:
            problems.append(f"{name}/{cname}: capabilities must drop ALL")
        for mount in container.get("volumeMounts", []):
            volume = volumes.get(mount["name"], {})
            if "hostPath" in volume and mount.get("readOnly") is not True:
                problems.append(
                    f"{name}/{cname}: hostPath volume {mount['name']} is mounted read-write"
                )
    return problems


def main(argv):
    if len(argv) != 2:
        print("usage: check_daemonset.py <rendered.yaml>", file=sys.stderr)
        return 2
    with open(argv[1], encoding="utf-8") as handle:
        problems = check(find_daemonset(yaml.safe_load_all(handle)))
    for problem in problems:
        print(problem)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
