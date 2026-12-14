variable "function_name" {
    description = "Nombre de la función Lambda a integrar con API Gateway"
    type        = string
    default = ""
  
}

variable "lambda_invoke_arn" {
    description = "ARN de la función Lambda a integrar con API Gateway"
    type        = string
    default = ""
}

variable "project_name" {
    description = "Nombre del proyecto"
    type        = string
    default = "Chat_ia"
}

variable "environment" {
    description = "Entorno de despliegue"
    type        = string
    default = "dev"
  
}

variable "region" {
    description = "Región de AWS"
    type        = string
    default = "us-east-1"
}

variable "jwt_issuer" {
  description = "Issuer del Cognito User Pool"
  type        = string
  default     = ""
}

variable "jwt_audience" {
  description = "Client ID del Cognito User Pool"
  type        = string
  default     = ""
}

variable "enable_jwt_authorizer" {
  description = "Habilita la autenticación JWT en API Gateway"
  type        = bool
  default     = false
}