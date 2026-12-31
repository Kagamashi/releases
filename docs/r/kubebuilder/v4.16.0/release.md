# Kubebuilder v4.16.0

Kubebuilder v4.16.0: webhook NetworkPolicy and envtest teardown fixes, Helm chart breaking changes, controller-runtime v0.25.0

- Webhook NetworkPolicy fixed: old policy allowed port 443 and a namespace label, blocking all webhook calls when enabled; manually apply the ingress change to port 9443 or your --webhook-port
- envtest AfterSuite no longer retries testEnv.Stop(); suites that passed before may now fail on real shutdown errors (#5838)
- helm/v2-alpha breaking: manager.healthProbe.port now required, serviceAccount.name required when serviceAccount.enabled is false, manager.args rendered through tpl
- Removed: GitHub Models support in autoupdate/v1-alpha and the deprecated --legacy flag for webhooks under api/<version>/
- Upgrades: controller-runtime v0.24.1 to v0.25.0, controller-tools v0.21.0 to v0.22.0, cert-manager v1.21.1, Kubernetes 1.37 dependencies; adds alpha Server-Side Apply scaffolding

## Breaking changes
- autoupdate/v1-alpha: GitHub Models support removed (#5777); run kubebuilder edit --plugins=autoupdate/v1-alpha --force
- helm/v2-alpha: manager.healthProbe.port is new and has no default; chart fails to render without it (#5866, #5888)
- helm/v2-alpha: serviceAccount.name is required when serviceAccount.enabled is false (#5833)
- helm/v2-alpha: values in manager.args are now evaluated as Helm templates via tpl; args containing {{ }} change behaviour (#5927)
- go/v4: deprecated --legacy flag removed for projects with webhooks under api/<version>/; move webhooks to internal/webhook/<version>/ and update to controller-runtime v0.20.0+ interfaces (#5837)

## Security
- alpha update no longer leaves temporary files and Git branches behind on failure (#5705, #5830); not a CVE
- alpha generate output directory deletion no longer uses the shell, removing a shell injection risk (#5920)

Source: https://github.com/kubernetes-sigs/kubebuilder/releases/tag/v4.16.0
Permalink: https://kagamashi.github.io/release-radar/r/kubebuilder/v4.16.0/
