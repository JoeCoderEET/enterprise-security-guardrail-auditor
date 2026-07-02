from typing import Any
from scanner.rules.base import BaseRule, RuleFinding, Severity

OPEN_CIDRS = {"0.0.0.0/0", "::/0"}


def _ingress_open_on_port(config: dict[str, Any], port: int) -> bool:
    ingress = config.get("ingress", [])
    if isinstance(ingress, dict):
        ingress = [ingress]
    for rule in ingress:
        if isinstance(rule, list):
            rule = rule[0]
        from_port = int(rule.get("from_port", -1))
        to_port = int(rule.get("to_port", -1))
        cidrs = rule.get("cidr_blocks", [])
        if isinstance(cidrs, str):
            cidrs = [cidrs]
        if from_port <= port <= to_port and any(c in OPEN_CIDRS for c in cidrs):
            return True
    return False


class SshOpenCidrRule(BaseRule):
    rule_id = "SSH_OPEN_CIDR"
    name = "SSH Open to Internet"
    description = "Security group allows SSH (port 22) from 0.0.0.0/0"
    severity = Severity.CRITICAL
    supported_resource_types = ["aws_security_group"]

    def check(self, resource_type: str, resource_name: str, config: dict[str, Any]) -> list[RuleFinding]:
        if _ingress_open_on_port(config, 22):
            return [RuleFinding(
                rule_id=self.rule_id, severity=self.severity,
                resource_type=resource_type, resource_name=resource_name,
                description=f"Security group '{resource_name}' allows SSH (port 22) from 0.0.0.0/0",
                remediation_cmd="Remove the ingress rule for port 22 from 0.0.0.0/0 in Terraform and run terraform apply",
            )]
        return []


class RdpOpenCidrRule(BaseRule):
    rule_id = "RDP_OPEN_CIDR"
    name = "RDP Open to Internet"
    description = "Security group allows RDP (port 3389) from 0.0.0.0/0"
    severity = Severity.CRITICAL
    supported_resource_types = ["aws_security_group"]

    def check(self, resource_type: str, resource_name: str, config: dict[str, Any]) -> list[RuleFinding]:
        if _ingress_open_on_port(config, 3389):
            return [RuleFinding(
                rule_id=self.rule_id, severity=self.severity,
                resource_type=resource_type, resource_name=resource_name,
                description=f"Security group '{resource_name}' allows RDP (port 3389) from 0.0.0.0/0",
                remediation_cmd="Remove the ingress rule for port 3389 from 0.0.0.0/0 in Terraform and run terraform apply",
            )]
        return []
