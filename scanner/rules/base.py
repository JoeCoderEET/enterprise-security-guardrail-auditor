from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional


class Severity(str, Enum):
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


SEVERITY_WEIGHTS: dict[str, int] = {
    Severity.CRITICAL: 40,
    Severity.HIGH: 20,
    Severity.MEDIUM: 10,
    Severity.LOW: 5,
}


@dataclass
class RuleFinding:
    rule_id: str
    severity: Severity
    resource_type: str
    resource_name: str
    description: str
    remediation_cmd: str = ""
    line_number: Optional[int] = None


class BaseRule(ABC):
    rule_id: str = ""
    name: str = ""
    description: str = ""
    severity: Severity = Severity.LOW
    supported_resource_types: list[str] = field(default_factory=list)

    @abstractmethod
    def check(self, resource_type: str, resource_name: str, config: dict[str, Any]) -> list[RuleFinding]:
        ...

    def applies_to(self, resource_type: str) -> bool:
        return resource_type in self.supported_resource_types
