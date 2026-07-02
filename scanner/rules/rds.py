from typing import Any
from scanner.rules.base import BaseRule, RuleFinding, Severity


class UnencryptedRdsRule(BaseRule):
    rule_id = "UNENCRYPTED_RDS"
    name = "RDS Storage Not Encrypted"
    description = "RDS instance does not have storage encryption enabled"
    severity = Severity.HIGH
    supported_resource_types = ["aws_db_instance", "aws_rds_cluster"]

    def check(self, resource_type: str, resource_name: str, config: dict[str, Any]) -> list[RuleFinding]:
        encrypted = config.get("storage_encrypted", False)
        if isinstance(encrypted, list):
            encrypted = encrypted[0]
        if str(encrypted).lower() not in ("true", "1"):
            return [RuleFinding(
                rule_id=self.rule_id, severity=self.severity,
                resource_type=resource_type, resource_name=resource_name,
                description=f"RDS instance '{resource_name}' does not have storage_encrypted = true",
                remediation_cmd=f"aws rds modify-db-instance --db-instance-identifier {resource_name} --storage-encrypted --apply-immediately",
            )]
        return []


class PublicRdsRule(BaseRule):
    rule_id = "PUBLIC_RDS"
    name = "RDS Publicly Accessible"
    description = "RDS instance is publicly accessible from the internet"
    severity = Severity.HIGH
    supported_resource_types = ["aws_db_instance"]

    def check(self, resource_type: str, resource_name: str, config: dict[str, Any]) -> list[RuleFinding]:
        public = config.get("publicly_accessible", False)
        if isinstance(public, list):
            public = public[0]
        if str(public).lower() in ("true", "1"):
            return [RuleFinding(
                rule_id=self.rule_id, severity=self.severity,
                resource_type=resource_type, resource_name=resource_name,
                description=f"RDS instance '{resource_name}' has publicly_accessible = true",
                remediation_cmd=f"aws rds modify-db-instance --db-instance-identifier {resource_name} --no-publicly-accessible --apply-immediately",
            )]
        return []
