resource "aws_apigatewayv2_api" "http_api" {
  name          = "${var.project_name}-${var.environment}-api"
  protocol_type = "HTTP"

  cors_configuration {
    allow_origins = [
      "https://misvacacionesya.online",
      "http://localhost:5173",
      "http://localhost:5174",
    ]

    allow_methods = [
      "POST",
      "OPTIONS"
    ]

    allow_headers = [
      "content-type",
      "authorization"
    ]

    max_age = 300
  }
}

resource "aws_apigatewayv2_authorizer" "jwt" {
  count = var.enable_jwt_authorizer ? 1 : 0

  api_id           = aws_apigatewayv2_api.http_api.id
  name             = "${var.project_name}-${var.environment}-jwt"
  authorizer_type  = "JWT"
  identity_sources = ["$request.header.Authorization"]

  jwt_configuration {
    audience = [var.jwt_audience]
    issuer   = var.jwt_issuer
  }
}

resource "aws_apigatewayv2_integration" "lambda_integration" {
  api_id                    = aws_apigatewayv2_api.http_api.id
  integration_type          = "AWS_PROXY"
  integration_method        = "POST"
  integration_uri           = var.lambda_invoke_arn
  payload_format_version    = "2.0"

}

resource "aws_apigatewayv2_route" "chat_ia" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "POST /chat"
  target    = "integrations/${aws_apigatewayv2_integration.lambda_integration.id}"
}

resource "aws_apigatewayv2_route" "chat_control" {
  api_id    = aws_apigatewayv2_api.http_api.id
  route_key = "POST /control"
  target    = "integrations/${aws_apigatewayv2_integration.lambda_integration.id}"

  authorization_type = (
    length(aws_apigatewayv2_authorizer.jwt) > 0
  ) ? "JWT" : "NONE"

  authorizer_id = (
    length(aws_apigatewayv2_authorizer.jwt) > 0
  ) ? aws_apigatewayv2_authorizer.jwt[0].id : null
}

data "aws_caller_identity" "current" {

}
### permitir que apigateway invoque lambda ###
resource "aws_lambda_permission" "api_permission" {
  statement_id  = "AllowAPIGatewayInvoke"
  action        = "lambda:InvokeFunction"
  function_name = var.function_name
  principal     = "apigateway.amazonaws.com"

  source_arn = "arn:aws:execute-api:${var.region}:${data.aws_caller_identity.current.account_id}:${aws_apigatewayv2_api.http_api.id}/*/*"
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.http_api.id
  name        = "$default"
  auto_deploy = true
}