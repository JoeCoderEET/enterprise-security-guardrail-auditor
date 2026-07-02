# Remediation Guide

This guide covers every rule the auditor enforces. For each rule you will find:

- A one-sentence summary of the risk
- The Terraform fix (before and after)
- The equivalent AWS CLI fix for live environments
- A verification step to confirm the issue is resolved

After applying any fix, re-upload the updated `.tf` file to confirm the risk score has dropped.

---

## S3_PUBLIC_ACL — Remove Public S3 Bucket ACL

Public bucket ACLs expose every object in the bucket to the internet with no authentication.

### Terraform Fix

**Before:**
```hcl
resource "aws_s3_bucket" "example" {
  bucket = "my-company-data"
  acl    = "public-read"
}
```

**After:**
```hcl
resource "aws_s3_bucket" "example" {
  bucket = "my-company-data"
  acl    = "private"
}
```

If you are on provider version 4+, use the separate resource instead of the inline `acl` argument:

```hcl
resource "aws_s3_bucket_acl" "example" {
  bucket = aws_s3_bucket.example.id
  acl    = "private"
}
```

### AWS CLI Fix

```bash
aws s3api put-bucket-acl \
  --bucket BUCKET_NAME \
  --acl private
```

### Verification

```bash
aws s3api get-bucket-acl --bucket BUCKET_NAME
```

The `Grants` list should contain only the bucket owner with `FULL_CONTROL`. No `AllUsers` or `AuthenticatedUsers` grantees should appear.

---

## S3_NO_VERSIONING — Enable S3 Bucket Versioning

Without versioning, any accidental deletion or overwrite of an object is permanent and unrecoverable.

### Terraform Fix

**Before:**
```hcl
resource "aws_s3_bucket" "example" {
  bucket = "my-company-data"
}
```

**After:**
```hcl
resource "aws_s3_bucket" "example" {
  bucket = "my-company-data"

  versioning {
    enabled = true
  }
}
```

On provider version 4+:

```hcl
resource "aws_s3_bucket_versioning" "example" {
  bucket = aws_s3_bucket.example.id

  versioning_configuration {
    status = "Enabled"
  }
}
```

### AWS CLI Fix

```bash
aws s3api put-bucket-versioning \
  --bucket BUCKET_NAME \
  --versioning-configuration Status=Enabled
```

### Verification

```bash
aws s3api get-bucket-versioning --bucket BUCKET_NAME
```

The response should contain `"Status": "Enabled"`.

---

## SSH_OPEN_CIDR — Restrict SSH Access

Port 22 open to `0.0.0.0/0` exposes every instance in the security group to brute-force SSH attacks from anywhere on the internet.

### Terraform Fix

**Before:**
```hcl
resource "aws_security_group" "web" {
  name = "web-sg"

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
```

**After:**
```hcl
resource "aws_security_group" "web" {
  name = "web-sg"

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["YOUR_CORPORATE_CIDR/32"]  # e.g. "203.0.113.10/32"
  }
}
```

If you use AWS Systems Manager Session Manager, remove the SSH ingress rule entirely — SSM does not require an open port.

### AWS CLI Fix

```bash
# Remove the open rule
aws ec2 revoke-security-group-ingress \
  --group-id SECURITY_GROUP_ID \
  --protocol tcp \
  --port 22 \
  --cidr 0.0.0.0/0

# Add a restricted rule
aws ec2 authorize-security-group-ingress \
  --group-id SECURITY_GROUP_ID \
  --protocol tcp \
  --port 22 \
  --cidr YOUR_CORPORATE_CIDR/32
```

### Verification

```bash
aws ec2 describe-security-groups \
  --group-ids SECURITY_GROUP_ID \
  --query "SecurityGroups[0].IpPermissions[?FromPort==\`22\`]"
```

Confirm that `0.0.0.0/0` and `::/0` no longer appear in the `IpRanges` or `Ipv6Ranges` for port 22.

---

## RDP_OPEN_CIDR — Restrict RDP Access

Port 3389 open to `0.0.0.0/0` exposes Windows instances to Remote Desktop exploits and credential attacks from the public internet.

### Terraform Fix

**Before:**
```hcl
resource "aws_security_group" "windows" {
  name = "windows-sg"

  ingress {
    from_port   = 3389
    to_port     = 3389
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}
```

**After:**
```hcl
resource "aws_security_group" "windows" {
  name = "windows-sg"

  ingress {
    from_port   = 3389
    to_port     = 3389
    protocol    = "tcp"
    cidr_blocks = ["YOUR_CORPORATE_CIDR/32"]
  }
}
```

Prefer AWS Systems Manager Fleet Manager for RDP over open port 3389 wherever possible.

### AWS CLI Fix

```bash
# Remove the open rule
aws ec2 revoke-security-group-ingress \
  --group-id SECURITY_GROUP_ID \
  --protocol tcp \
  --port 3389 \
  --cidr 0.0.0.0/0

# Add a restricted rule
aws ec2 authorize-security-group-ingress \
  --group-id SECURITY_GROUP_ID \
  --protocol tcp \
  --port 3389 \
  --cidr YOUR_CORPORATE_CIDR/32
```

### Verification

```bash
aws ec2 describe-security-groups \
  --group-ids SECURITY_GROUP_ID \
  --query "SecurityGroups[0].IpPermissions[?FromPort==\`3389\`]"
```

Confirm `0.0.0.0/0` and `::/0` are absent from the result.

---

## UNENCRYPTED_RDS — Enable RDS Storage Encryption

An unencrypted RDS instance stores data in plaintext on disk; if the storage media or a snapshot is accessed outside AWS, the data is readable.

### Terraform Fix

**Before:**
```hcl
resource "aws_db_instance" "main" {
  identifier        = "prod-db"
  engine            = "postgres"
  instance_class    = "db.t3.medium"
  storage_encrypted = false
}
```

**After:**
```hcl
resource "aws_db_instance" "main" {
  identifier        = "prod-db"
  engine            = "postgres"
  instance_class    = "db.t3.medium"
  storage_encrypted = true
  kms_key_id        = aws_kms_key.rds.arn  # optional: use a customer-managed key
}
```

Note: `storage_encrypted` cannot be changed on a running instance. You must take a snapshot, copy it with encryption enabled, and restore from the encrypted snapshot.

### AWS CLI Fix

```bash
# Step 1: Create an encrypted snapshot copy
aws rds copy-db-snapshot \
  --source-db-snapshot-identifier SNAPSHOT_IDENTIFIER \
  --target-db-snapshot-identifier SNAPSHOT_IDENTIFIER-encrypted \
  --kms-key-id KMS_KEY_ARN

# Step 2: Restore a new instance from the encrypted snapshot
aws rds restore-db-instance-from-db-snapshot \
  --db-instance-identifier NEW_DB_INSTANCE_IDENTIFIER \
  --db-snapshot-identifier SNAPSHOT_IDENTIFIER-encrypted \
  --storage-encrypted
```

### Verification

```bash
aws rds describe-db-instances \
  --db-instance-identifier DB_INSTANCE_IDENTIFIER \
  --query "DBInstances[0].StorageEncrypted"
```

The response should be `true`.

---

## PUBLIC_RDS — Disable Public RDS Accessibility

An RDS instance with `publicly_accessible = true` has its database port routed to a public IP, bypassing VPC isolation.

### Terraform Fix

**Before:**
```hcl
resource "aws_db_instance" "main" {
  identifier         = "prod-db"
  engine             = "postgres"
  publicly_accessible = true
}
```

**After:**
```hcl
resource "aws_db_instance" "main" {
  identifier         = "prod-db"
  engine             = "postgres"
  publicly_accessible = false
}
```

### AWS CLI Fix

```bash
aws rds modify-db-instance \
  --db-instance-identifier DB_INSTANCE_IDENTIFIER \
  --no-publicly-accessible \
  --apply-immediately
```

### Verification

```bash
aws rds describe-db-instances \
  --db-instance-identifier DB_INSTANCE_IDENTIFIER \
  --query "DBInstances[0].PubliclyAccessible"
```

The response should be `false`. Also confirm `Endpoint.Address` no longer resolves to a public IP.

---

## IAM_ADMIN_POLICY — Remove Wildcard IAM Admin Policy

An IAM policy with `Action: "*"` and `Resource: "*"` grants full control of every AWS service and resource; one compromised credential equals full account takeover.

### Terraform Fix

**Before:**
```hcl
resource "aws_iam_policy" "admin" {
  name = "super-admin"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect   = "Allow"
      Action   = "*"
      Resource = "*"
    }]
  })
}
```

**After — least-privilege example for a deployment role:**
```hcl
resource "aws_iam_policy" "deploy" {
  name = "deploy-role-policy"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "s3:GetObject",
          "s3:PutObject",
          "ec2:DescribeInstances"
        ]
        Resource = [
          "arn:aws:s3:::MY_DEPLOYMENT_BUCKET/*",
          "arn:aws:ec2:REGION:ACCOUNT_ID:instance/*"
        ]
      }
    ]
  })
}
```

Replace the wildcard actions and resources with only what the role genuinely requires. Use IAM Access Analyzer to generate least-privilege policies from CloudTrail activity.

### AWS CLI Fix

```bash
# Detach the policy from all principals before deleting
aws iam detach-role-policy \
  --role-name ROLE_NAME \
  --policy-arn POLICY_ARN

# Delete the overly permissive policy version
aws iam delete-policy \
  --policy-arn POLICY_ARN
```

### Verification

```bash
aws iam get-policy-version \
  --policy-arn POLICY_ARN \
  --version-id v1 \
  --query "PolicyVersion.Document.Statement[?Action=='*']"
```

The result should be an empty list `[]`.

---

## HTTP_ONLY_ALB — Add HTTPS Redirect to ALB

An ALB listener on port 80 with no redirect sends traffic in plaintext, making it susceptible to interception on the network path between clients and the load balancer.

### Terraform Fix

**Before:**
```hcl
resource "aws_alb_listener" "http" {
  load_balancer_arn = aws_alb.main.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app.arn
  }
}
```

**After — redirect HTTP to HTTPS:**
```hcl
resource "aws_alb_listener" "http" {
  load_balancer_arn = aws_alb.main.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type = "redirect"

    redirect {
      port        = "443"
      protocol    = "HTTPS"
      status_code = "HTTP_301"
    }
  }
}

resource "aws_alb_listener" "https" {
  load_balancer_arn = aws_alb.main.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = aws_acm_certificate.main.arn

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.app.arn
  }
}
```

### AWS CLI Fix

```bash
# Modify the port-80 listener to redirect to HTTPS
aws elbv2 modify-listener \
  --listener-arn LISTENER_ARN \
  --default-actions '[{
    "Type": "redirect",
    "RedirectConfig": {
      "Protocol": "HTTPS",
      "Port": "443",
      "StatusCode": "HTTP_301"
    }
  }]'
```

### Verification

```bash
aws elbv2 describe-listeners \
  --listener-arns LISTENER_ARN \
  --query "Listeners[0].DefaultActions"
```

The `Type` field should be `redirect` and `RedirectConfig.Protocol` should be `HTTPS`. You can also verify by running:

```bash
curl -I http://YOUR_ALB_DNS_NAME
```

The response should be a `301 Moved Permanently` pointing to the `https://` equivalent URL.
