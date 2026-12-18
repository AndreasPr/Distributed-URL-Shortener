"""Copy canonical monitoring assets into Kubernetes manifests.

Developers run this after editing the Prometheus rules or dashboard.
Importing this file also rewrites the rules ConfigMap and dashboard section
on disk. No changes are applied to a cluster.
"""

from pathlib import Path

import yaml


class MonitoringDumper(yaml.SafeDumper):
    """Keep block scalar formatting local to generated monitoring YAML."""

    pass


def represent_text(
    dumper: MonitoringDumper, value: str
) -> yaml.nodes.ScalarNode:
    """Preserve multiline rules as literal blocks when emitting YAML.

    Args:
        dumper: ConfigMap serializer receiving the scalar.
        value: Text from a manifest field or the canonical rules file.

    Returns:
        A string scalar node with literal style for multiline values.
    """
    return dumper.represent_scalar(
        "tag:yaml.org,2002:str", value, style="|" if "\n" in value else None
    )


MonitoringDumper.add_representer(str, represent_text)

ROOT = Path(__file__).resolve().parents[1]
rules = (ROOT / "prometheus/rules/slo.yml").read_text()
config = {
    "apiVersion": "v1",
    "kind": "ConfigMap",
    "metadata": {"name": "prometheus-rules", "namespace": "url-shortener"},
    "data": {"slo.yml": rules},
}
(ROOT / "k8s/base/prometheus/rules-configmap.yaml").write_text(
    yaml.dump(config, Dumper=MonitoringDumper, sort_keys=False)
)
p = ROOT / "k8s/base/grafana/deployment.yaml"
s = p.read_text()
start = s.index("  url-shortener-dashboard.json: |")
end = s.index("\n---", start)
content = (ROOT / "grafana/dashboards/url-shortener-dashboard.json").read_text()
s = (
    s[:start]
    + "  url-shortener-dashboard.json: |\n"
    + "".join("    " + line + "\n" for line in content.splitlines())
    + s[end:]
)
p.write_text(s)
