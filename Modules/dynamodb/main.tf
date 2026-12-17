resource "aws_dynamodb_table" "chat_memory" {
  name         = "${var.project_name}-${var.environment}-chat-memory"
  billing_mode = "PAY_PER_REQUEST"

  hash_key = "user_id"

  attribute {
    name = "user_id"
    type = "S"
  }

  global_secondary_index {
    name            = "conversations-by-activity"
    projection_type = "ALL"

    key_schema {
      attribute_name = "conversation_partition"
      key_type       = "HASH"
    }

    key_schema {
      attribute_name = "last_interaction"
      key_type       = "RANGE"
    }
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }

  attribute {
    name = "conversation_partition"
    type = "S"
  }

  attribute {
    name = "last_interaction"
    type = "S"
  }


  tags = {
    Table_Name  = var.table_name
    Environment = var.environment
    Project     = var.project_name
  }
}

