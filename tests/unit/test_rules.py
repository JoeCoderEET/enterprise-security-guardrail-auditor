import pytest
from scanner.rules.base import Severity, SEVERITY_WEIGHTS
from scanner.rules.s3 import S3PublicAclRule, S3MissingVersioningRule
from scanner.rules.networking import SshOpenCidrRule, RdpOpenCidrRule
from scanner.rules.rds import UnencryptedRdsRule, PublicRdsRule
from scanner.rules.iam import IamAdminPolicyRule, HttpOnlyAlbRule
from scanner.rules.registry import RuleRegistry


# ── S3 ────────────────────────────────────────────────────────────────────────

def test_s3_public_acl_detects_public_read():
    findings = S3PublicAclRule().check("aws_s3_bucket", "my-bucket", {"acl": "public-read"})
    assert len(findings) == 1
    assert findings[0].severity == Severity.CRITICAL
    assert findings[0].rule_id == "S3_PUBLIC_ACL"

def test_s3_public_acl_detects_list_value():
    findings = S3PublicAclRule().check("aws_s3_bucket", "my-bucket", {"acl": ["public-read-write"]})
    assert len(findings) == 1

def test_s3_public_acl_passes_private():
    findings = S3PublicAclRule().check("aws_s3_bucket", "my-bucket", {"acl": "private"})
    assert len(findings) == 0

def test_s3_public_acl_passes_no_acl():
    findings = S3PublicAclRule().check("aws_s3_bucket", "my-bucket", {})
    assert len(findings) == 0

def test_s3_no_versioning_detects_missing():
    findings = S3MissingVersioningRule().check("aws_s3_bucket", "b", {})
    assert len(findings) == 1
    assert findings[0].severity == Severity.MEDIUM

def test_s3_no_versioning_passes_enabled():
    config = {"versioning": [{"enabled": True}]}
    findings = S3MissingVersioningRule().check("aws_s3_bucket", "b", config)
    assert len(findings) == 0


# ── Networking ────────────────────────────────────────────────────────────────

def test_ssh_open_cidr_detects():
    config = {"ingress": [{"from_port": 22, "to_port": 22, "protocol": "tcp", "cidr_blocks": ["0.0.0.0/0"]}]}
    findings = SshOpenCidrRule().check("aws_security_group", "sg", config)
    assert len(findings) >= 1
    assert findings[0].severity == Severity.CRITICAL

def test_ssh_open_cidr_passes_restricted():
    config = {"ingress": [{"from_port": 22, "to_port": 22, "protocol": "tcp", "cidr_blocks": ["10.0.0.0/8"]}]}
    assert len(SshOpenCidrRule().check("aws_security_group", "sg", config)) == 0

def test_rdp_open_cidr_detects():
    config = {"ingress": [{"from_port": 3389, "to_port": 3389, "protocol": "tcp", "cidr_blocks": ["0.0.0.0/0"]}]}
    findings = RdpOpenCidrRule().check("aws_security_group", "sg", config)
    assert len(findings) >= 1
    assert findings[0].severity == Severity.CRITICAL

def test_rdp_passes_ipv6_restricted():
    config = {"ingress": [{"from_port": 3389, "to_port": 3389, "protocol": "tcp", "cidr_blocks": ["10.0.0.0/8"]}]}
    assert len(RdpOpenCidrRule().check("aws_security_group", "sg", config)) == 0


# ── RDS ───────────────────────────────────────────────────────────────────────

def test_unencrypted_rds_detects_false():
    findings = UnencryptedRdsRule().check("aws_db_instance", "db", {"storage_encrypted": False})
    assert len(findings) == 1
    assert findings[0].severity == Severity.HIGH

def test_unencrypted_rds_detects_missing():
    findings = UnencryptedRdsRule().check("aws_db_instance", "db", {})
    assert len(findings) == 1

def test_encrypted_rds_passes():
    assert len(UnencryptedRdsRule().check("aws_db_instance", "db", {"storage_encrypted": True})) == 0

def test_public_rds_detects():
    findings = PublicRdsRule().check("aws_db_instance", "db", {"publicly_accessible": True})
    assert len(findings) == 1
    assert findings[0].severity == Severity.HIGH

def test_private_rds_passes():
    assert len(PublicRdsRule().check("aws_db_instance", "db", {"publicly_accessible": False})) == 0


# ── IAM ───────────────────────────────────────────────────────────────────────

def test_iam_admin_policy_detects_json_string():
    policy = '{"Statement": [{"Effect": "Allow", "Action": "*", "Resource": "*"}]}'
    findings = IamAdminPolicyRule().check("aws_iam_role_policy", "p", {"policy": policy})
    assert len(findings) >= 1
    assert findings[0].severity == Severity.CRITICAL

def test_iam_limited_policy_passes():
    policy = '{"Statement": [{"Effect": "Allow", "Action": ["s3:GetObject"], "Resource": "arn:aws:s3:::my-bucket/*"}]}'
    assert len(IamAdminPolicyRule().check("aws_iam_role_policy", "p", {"policy": policy})) == 0

def test_http_alb_detects_forward():
    config = {"port": 80, "default_action": [{"type": "forward"}]}
    findings = HttpOnlyAlbRule().check("aws_lb_listener", "listener", config)
    assert len(findings) >= 1
    assert findings[0].severity == Severity.MEDIUM

def test_https_alb_passes():
    config = {"port": 443, "default_action": [{"type": "forward"}]}
    assert len(HttpOnlyAlbRule().check("aws_lb_listener", "listener", config)) == 0

def test_http_redirect_passes():
    config = {"port": 80, "default_action": [{"type": "redirect"}]}
    assert len(HttpOnlyAlbRule().check("aws_lb_listener", "listener", config)) == 0


# ── Registry ──────────────────────────────────────────────────────────────────

def test_registry_has_eight_rules():
    assert len(RuleRegistry().get_all()) == 8

def test_registry_all_rules_have_required_attributes():
    for rule in RuleRegistry().get_all():
        assert rule.rule_id, f"Rule {rule.__class__.__name__} missing rule_id"
        assert rule.name, f"Rule {rule.rule_id} missing name"
        assert rule.severity, f"Rule {rule.rule_id} missing severity"
        assert rule.supported_resource_types, f"Rule {rule.rule_id} has no supported_resource_types"

def test_registry_all_rules_have_remediation(vulnerable_tf):
    from scanner.parser import parse_terraform_file
    registry = RuleRegistry()
    resources = parse_terraform_file(vulnerable_tf)
    for resource in resources:
        for rule in registry.get_applicable(resource.resource_type):
            findings = rule.check(resource.resource_type, resource.resource_name, resource.config)
            for f in findings:
                assert f.remediation_cmd, f"Rule {f.rule_id} has no remediation_cmd"

def test_severity_weights_defined():
    for sev in Severity:
        assert sev in SEVERITY_WEIGHTS
        assert SEVERITY_WEIGHTS[sev] > 0
