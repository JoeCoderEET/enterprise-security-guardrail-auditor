resource "aws_s3_bucket" "secure_data" {
  bucket = "acme-secure-data-prod"

  versioning {
    enabled = true
  }
}

resource "aws_security_group" "app_sg" {
  name        = "app-sg"
  description = "Application security group - restricted ingress"

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["10.0.0.0/8"]
  }
}

resource "aws_db_instance" "secure_db" {
  identifier          = "secure-prod-db"
  engine              = "postgres"
  instance_class      = "db.t3.micro"
  allocated_storage   = 20
  storage_encrypted   = true
  publicly_accessible = false
  username            = "admin"
  password            = "changeme123"
}

resource "aws_iam_role_policy" "limited_policy" {
  name   = "limited-s3-read"
  role   = "app-role"
  policy = "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":[\"s3:GetObject\",\"s3:ListBucket\"],\"Resource\":\"arn:aws:s3:::acme-secure-data-prod/*\"}]}"
}

resource "aws_lb_listener" "https_listener" {
  load_balancer_arn = "arn:aws:elasticloadbalancing:ca-central-1:123456789012:loadbalancer/app/my-lb/abc123"
  port              = 443
  protocol          = "HTTPS"

  default_action {
    type             = "forward"
    target_group_arn = "arn:aws:elasticloadbalancing:ca-central-1:123456789012:targetgroup/my-tg/abc123"
  }
}
