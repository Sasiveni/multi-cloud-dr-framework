output "vpc_id" {
  value = aws_vpc.primary.id
}

output "s3_backup_bucket_name" {
  value = aws_s3_bucket.dr_backups.id
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.primary.name
}

output "rds_endpoint" {
  value = aws_db_instance.primary.endpoint
}

output "cloudwatch_log_group" {
  value = aws_cloudwatch_log_group.api.name
}
