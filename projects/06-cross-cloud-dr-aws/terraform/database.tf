# The database is the subscriber of a logical replication stream from the primary
# PostgreSQL server. It runs all the time so data is already present at failover.

resource "aws_db_subnet_group" "dr" {
  name       = "dbsubnet-${local.name}"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_parameter_group" "logical" {
  name   = "pg-${local.name}-logical"
  family = "postgres16"

  parameter {
    name  = "rds.force_ssl"
    value = "1"
  }

  # Static parameter: takes effect after a reboot of the instance.
  parameter {
    name         = "rds.logical_replication"
    value        = "1"
    apply_method = "pending-reboot"
  }
}

resource "aws_db_instance" "dr" {
  identifier     = "db-${local.name}"
  engine         = "postgres"
  engine_version = "16"
  instance_class = var.db_instance_class

  allocated_storage = var.db_allocated_storage
  storage_type      = "gp3"
  storage_encrypted = true

  username                    = "dr_admin"
  manage_master_user_password = true # stored in AWS Secrets Manager, no password in state

  db_subnet_group_name                = aws_db_subnet_group.dr.name
  vpc_security_group_ids              = [aws_security_group.db.id]
  parameter_group_name                = aws_db_parameter_group.logical.name
  publicly_accessible                 = false
  iam_database_authentication_enabled = true

  # Standard includes seven days. No paid retention, enhanced monitoring or custom KMS key.
  database_insights_mode                = "standard"
  performance_insights_enabled          = true
  performance_insights_retention_period = 7

  multi_az                = false
  backup_retention_period = 7
  deletion_protection     = true
  skip_final_snapshot     = false

  final_snapshot_identifier = "db-${local.name}-final"
  copy_tags_to_snapshot     = true
}
