import json
from typing import Any
from scanner.rules.base import BaseRule, RuleFinding, Severity


class IamAdminPolicyRule(BaseRule):
    rule_id = "IAM_ADMIN_POLICY"
    name = "IAM Wildcard Admin Policy"
    description = "IAM policy grants Action=* and Resource=* (full admin access)"
    severity = Severity.CRITICAL
    supported_resource_types = ["aws_iam_role_policy", "aws_iam_policy", "aws_iam_user_policy"]

    def _has_admin_statement(self, policy_doc: Any) -> bool:
        if isinstance(policy_doc, str):
            try:
                policy_doc = json.loads(policy_doc)
            except (json.JSONDecodeError, TypeError):
                return False
        if isinstance(policy_doc, list):
            policy_doc = policy_doc[0]
        if not isinstance(policy_doc, dict):
            return False
        statements = policy_doc.get("Statement", policy_doc.get("statement", []))
        if isinstance(statements, dict):
            statements = [statements]
        for stmt in statements:
            action = stmt.get("Action", stmt.get("action", ""))
            resource = stmt.get("Resource", stmt.get("resource", ""))
            if isinstance(action, list):
                action = action[0] if action else ""
            if isinstance(resource, list):
                resource = resource[0] if resource else ""
            if str(action) == "*" and str(resource) == "*":
                return True
        return False

    def check(self, resource_type: str, resource_name: str, config: dict[str, Any]) -> list[RuleFinding]:
        policy = config.get("policy")
        if policy and self._has_admin_statement(policy):
            return [RuleFinding(
                rule_id=self.rule_id, severity=self.severity,
                resource_type=resource_type, resource_name=resource_name,
                description=f"IAM policy '{resource_name}' grants Action=* and Resource=* (full admin)",
                remediation_cmd="Replace wildcard IAM policy with least-privilege permissions scoped to specific actions and resources",
            )]
        return []


class HttpOnlyAlbRule(BaseRule):
    rule_id = "HTTP_ONLY_ALB"
    name = "ALB HTTP Without HTTPS Redirect"
    description = "Load balancer listener on port 80 forwards traffic without redirecting to HTTPS"
    severity = Severity.MEDIUM
    supported_resource_types = ["aws_lb_listener", "aws_alb_listener"]

    def check(self, resource_type: str, resource_name: str, config: dict[str, Any]) -> list[RuleFinding]:
        port = config.get("port", 0)
        if isinstance(port, list):
            port = port[0]
        try:
            port = int(port)
        except (ValueError, TypeError):
            return []
        if port != 80:
            return []
        action = config.get("default_action", {})
        if isinstance(action, list):
            action = action[0]
        action_type = str(action.get("type", "")).lower() if isinstance(action, dict) else ""
        if action_type != "redirect":
            return [RuleFinding(
                rule_id=self.rule_id, severity=self.severity,
                resource_type=resource_type, resource_name=resource_name,
                description=f"ALB listener '{resource_name}' serves HTTP on port 80 without redirecting to HTTPS",
                remediation_cmd="Add a redirect action to the port 80 listener: type='redirect', redirect.protocol='HTTPS', redirect.status_code='HTTP_301'",
            )]
        return []
