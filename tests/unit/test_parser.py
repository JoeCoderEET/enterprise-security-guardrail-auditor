from pathlib import Path
import pytest
from scanner.parser import parse_terraform_file, ParsedResource


def test_parse_vulnerable_tf(vulnerable_tf):
    resources = parse_terraform_file(vulnerable_tf)
    assert len(resources) >= 4
    types = {r.resource_type for r in resources}
    assert "aws_s3_bucket" in types
    assert "aws_security_group" in types


def test_parse_clean_tf(clean_tf):
    resources = parse_terraform_file(clean_tf)
    assert len(resources) >= 3


def test_parse_nonexistent_returns_empty():
    result = parse_terraform_file("/nonexistent/path/file.tf")
    assert result == []


def test_parse_invalid_hcl(tmp_path):
    bad_tf = tmp_path / "bad.tf"
    bad_tf.write_text("this is not valid HCL {{{ broken }")
    result = parse_terraform_file(bad_tf)
    assert result == []


def test_parsed_resource_has_all_fields(vulnerable_tf):
    resources = parse_terraform_file(vulnerable_tf)
    for r in resources:
        assert r.resource_type
        assert r.resource_name
        assert isinstance(r.config, dict)
        assert r.source_file
