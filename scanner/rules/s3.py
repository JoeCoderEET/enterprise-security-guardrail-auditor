from typing import Any
from scanner.rules.base import BaseRule, RuleFinding, Severity


class S3PublicAclRule(BaseRule):
    rule_id = "S3_PUBLIC_ACL"
    name = "S3 Bucket Public ACL"
    description = "S3 bucket has a public ACL exposing data to the internet"
    severity = Severity.CRITICAL
    supported_resource_types = ["aws_s3_bucket"]

    def check(self, resource_type: str, resource_name: str, config: dict[str, Any]) -> list[RuleFinding]:
        public_acls = {"public-read", "public-read-write", "authenticated-read", "public"}
        acl = config.get("acl", "private")
        if isinstance(acl, list):
            acl = acl[0]
        if str(acl) in public_acls:
            return [RuleFinding(
                rule_id=self.rule_id, severity=self.severity,
                resource_type=resource_type, resource_name=resource_name,
                description=f"S3 bucket '{resource_name}' has ACL '{acl}' which allows public access",
                remediation_cmd=f"aws s3api put-bucket-acl --bucket {resource_name} --acl private",
            )]
        return []


class S3MissingVersioningRule(BaseRule):
    rule_id = "S3_NO_VERSIONING"
    name = "S3 Bucket Missing Versioning"
    description = "S3 bucket does not have versioning enabled, risking unrecoverable data loss"
    severity = Severity.MEDIUM
    supported_resource_types = ["aws_s3_bucket"]

    def check(self, resource_type: str, resource_name: str, config: dict[str, Any]) -> list[RuleFinding]:
        versioning = config.get("versioning")
        if not versioning:
            enabled = False
        else:
            v = versioning[0] if isinstance(versioning, list) else versioning
            enabled = str(v.get("enabled", False)).lower() in ("true", "1")
        if not enabled:
            return [RuleFinding(
                rule_id=self.rule_id, severity=self.severity,
                resource_type=resource_type, resource_name=resource_name,
                description=f"S3 bucket '{resource_name}' does not have versioning enabled",
                remediation_cmd=f"aws s3api put-bucket-versioning --bucket {resource_name} --versioning-configuration Status=Enabled",
            )]
        return []
