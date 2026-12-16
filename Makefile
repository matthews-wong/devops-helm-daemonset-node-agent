CHART := charts/node-agent
K8S_VERSION := 1.33.0
ENVS := dev prod

.PHONY: validate lint render test

validate: lint render test

lint:
	helm lint $(CHART) $(foreach e,$(ENVS),-f $(CHART)/values-$(e).yaml)

render:
	@for env in $(ENVS); do \
		helm template node-agent $(CHART) -f $(CHART)/values-$$env.yaml > /tmp/node-agent-$$env.yaml || exit 1; \
		kubeconform -strict -summary -kubernetes-version $(K8S_VERSION) /tmp/node-agent-$$env.yaml || exit 1; \
		python3 scripts/check_daemonset.py /tmp/node-agent-$$env.yaml || exit 1; \
	done

test:
	python3 -m unittest discover -s tests -t .
