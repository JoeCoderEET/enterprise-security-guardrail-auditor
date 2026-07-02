from scanner.rules.base import BaseRule
from scanner.rules.s3 import S3PublicAclRule, S3MissingVersioningRule
from scanner.rules.networking import SshOpenCidrRule, RdpOpenCidrRule
from scanner.rules.rds import UnencryptedRdsRule, PublicRdsRule
from scanner.rules.iam import IamAdminPolicyRule, HttpOnlyAlbRule


class RuleRegistry:
    def __init__(self) -> None:
        self._rules: list[BaseRule] = [
            S3PublicAclRule(),
            S3MissingVersioningRule(),
            SshOpenCidrRule(),
            RdpOpenCidrRule(),
            UnencryptedRdsRule(),
            PublicRdsRule(),
            IamAdminPolicyRule(),
            HttpOnlyAlbRule(),
        ]

    def get_all(self) -> list[BaseRule]:
        return list(self._rules)

    def get_applicable(self, resource_type: str) -> list[BaseRule]:
        return [r for r in self._rules if resource_type in r.supported_resource_types]

    def register(self, rule: BaseRule) -> None:
        self._rules.append(rule)
