resource "aws_s3_bucket" "app_data" {
  bucket = "acme-app-data-prod"
  acl    = "public-read"
}

resource "aws_security_group" "bastion" {
  name        = "bastion-sg"
  description = "Allow SSH and RDP from anywhere"

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 3389
    to_port     = 3389
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_db_instance" "main" {
  identifier          = "prod-db"
  engine              = "postgres"
  instance_class      = "db.t3.micro"
  allocated_storage   = 20
  storage_encrypted   = false
  publicly_accessible = true
  username            = "admin"
  password            = "changeme123"
}

resource "aws_iam_role_policy" "admin_override" {
  name   = "admin-override"
  role   = "app-role"
  policy = "{\"Version\":\"2012-10-17\",\"Statement\":[{\"Effect\":\"Allow\",\"Action\":\"*\",\"Resource\":\"*\"}]}"
}

resource "aws_lb_listener" "http_forward" {
  load_balancer_arn = "arn:aws:elasticloadbalancing:ca-central-1:123456789012:loadbalancer/app/my-lb/abc123"
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = "arn:aws:elasticloadbalancing:ca-central-1:123456789012:targetgroup/my-tg/abc123"
  }
}
