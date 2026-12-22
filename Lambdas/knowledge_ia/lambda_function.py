import json
import boto3
import os
import requests
import re
import uuid
import sys
import time
from openai import OpenAI
from decimal import Decimal
from datetime import datetime
import traceback

from service.app_config_service import (
    cargar_settings
)

from service.ai_service import (
    obtener_respuesta_ai,
)

from service.user_context_service import (
    preparar_contexto_usuario
)

from service.conversation_service import (
    verificar_timeout_conversacion
)

from service.request_service import (
    parse_request
)

from service.helpers import (
    convert_decimals,
    extraer_telefono,
    normalizar_extracciones,
    formatear_historial
)

from service.config_service import (
    obtener_o_crear_configuracion,
    guardar_configuracion,
    obtener_configuracion,
    
)

from service.lead_service import (
    calcular_estado_lead,
    obtener_campos_faltantes
)

from service.bot_control_service import (
    puede_responder,
    es_administrador,
    es_comando_admin
)

from service.bot_pause_service import (
    pausar_bot,
    activar_bot,
    bot_esta_pausado
)

from service.memory_service import (
    obtener_memoria,
    sincronizar_memoria,
    guardar_memoria
)

from service.conversation_admin_service import (
    listar_conversaciones,
    obtener_detalle_conversacion
)

from service.whatsapp_service import (
    guardar_estado_chat
)

from service.memory_update_service import actualizar_memoria

from service.audit_service import (
    guardar_auditoria
)

from service.whatsapp_service import (
    enviar_respuesta_whatcrm,
    responder_whatsapp,
    procesar_comando_admin
)

from service.prompt_service import (
    obtener_prompt,
)

from service.knowledge_service import (
    obtener_knowledge
)

from service.business_service import cargar_business_config

from service.business_hours_service import (
    esta_en_horario_laboral
)

from service.bitrix_service import enviar_lead_bitrix
from service.crm_eligibility_service import evaluar_elegibilidad_crm

# --- CLIENTES ---
s3 = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def lambda_handler(event, context):

    print("RAW EVENT:", json.dumps(event, default=str), flush=True)
    sys.stdout.flush()

    path = event.get("rawPath", "")
    method = (
        event.get("requestContext", {})
        .get("http", {})
        .get("method", "")
    )

    print("PATH:", path)
    print("METHOD:", method)       
    
    # =====================================================
    # 0. Inicialización de la aplicación
    # =====================================================
    
    try:
        # Configuración Inicial
        TABLE_NAME             = os.environ.get("TABLE_NAME")
        PLAYGROUND_TABLE_NAME  = os.environ.get("PLAYGROUND_TABLE_NAME")
        BUCKET_NAME            = os.environ.get("BUCKET_NAME")
        KNOWLEDGE_FILE         = os.environ.get("KNOWLEDGE_FILE")
        BITRIX_WEBHOOK         = os.environ.get("BITRIX_WEBHOOK_URL")
        BUSINESS_FILE          = os.environ.get("BUSINESS_FILE", "business.json")
        PROMPT_FILE            = os.environ.get("PROMPT_FILE", "prompt.json")
        AUDIT_BUCKET           = os.environ.get("AUDIT_BUCKET")
        WHATCRM_INSTANCE       = os.environ.get("WHATCRM_INSTANCE")
        WHATCRM_TOKEN          = os.environ.get("WHATCRM_TOKEN")
        DEBUG_WHATSAPP         = os.environ.get("DEBUG_WHATSAPP", "false").lower() == "true"
        SEND_WHATSAPP_MESSAGES = os.environ.get("SEND_WHATSAPP_MESSAGES", "true").lower() == "true"
        CONFIG_TABLE_NAME      = os.environ.get("CONFIG_TABLE_NAME")

        

        try:
            
            settings = cargar_settings(
                BUCKET_NAME,
                PROMPT_FILE,
                KNOWLEDGE_FILE,
                BUSINESS_FILE
            )
            
            agency_knowledge = settings["knowledge"]
            prompt_config = settings["prompt"]
            business_config = settings["business"]

            table = dynamodb.Table(TABLE_NAME)

            playground_table = (
                dynamodb.Table(PLAYGROUND_TABLE_NAME)
                if PLAYGROUND_TABLE_NAME
                else None
            )
            
            config_table = dynamodb.Table(CONFIG_TABLE_NAME)
            
            config = obtener_o_crear_configuracion(
                    config_table,
                    business_config
                )
            
    # =====================================================
    # 1. Recepción y validación de la solicitud
    # =====================================================
            # Parseo del body
            raw_body = event.get("body", "{}")
            body = json.loads(raw_body)

            # =====================================================
            # Endpoint de administración
            # =====================================================
            
            if path == "/control" and method == "POST":
                print(">>> ENTRO AL ENDPOINT CONTROL <<<")

                # Verificar que el usuario pertenezca al grupo admin de Cognito
                claims = (
                    event.get("requestContext", {})
                    .get("authorizer", {})
                    .get("jwt", {})
                    .get("claims", {})
                )

                cognito_groups = claims.get("cognito:groups", [])

                if isinstance(cognito_groups, str):
                    cognito_groups = [
                        group.strip()
                        for group in cognito_groups.strip("[]").split(",")
                        if group.strip()
                    ]

                if "admin" not in cognito_groups:
                    print("ACCESO ADMINISTRATIVO DENEGADO")

                    return {
                        "statusCode": 403,
                        "body": json.dumps({
                            "success": False,
                            "error": "No tienes permisos para realizar esta operación"
                        })
                    }
                
                print("Solicitud de administración recibida")
                body = json.loads(
                    event.get("body", "{}")
                )
                
                action = body.get("action")
                print(f"ACTION: {action}")
                
                environment = body.get("environment", "production")
                
                if environment not in ("production", "playground"):
                    return {
                        "statusCode": 400,
                        "body": json.dumps({
                            "success": False,
                            "error": "Entorno inválido"
                        })
                    }
                
                if environment == "playground":
                    if playground_table is None:
                        return {
                            "statusCode": 500,
                            "body": json.dumps({
                                "success": False,
                                "error": "La tabla Playground no está configurada"
                            })
                        }
                
                    selected_table = playground_table
                else:
                    selected_table = table
                
                print(f"ENVIRONMENT: {environment}")
                
                chat_id = body.get("chat_id")
                days = body.get("days", 15)


                if action == "playground_message":

                    # El Playground siempre utiliza su propia tabla.
                    if playground_table is None:
                        return {
                            "statusCode": 500,
                            "body": json.dumps({
                                "success": False,
                                "error": "La tabla Playground no está configurada"
                            })
                        }

                    user_id = body.get("user_id")
                    user_question = body.get("message")

                    # Validar identificador exclusivo de Playground.
                    if (
                        not isinstance(user_id, str)
                        or not user_id.startswith("playground#")
                        or not user_id.removeprefix("playground#").strip()
                        or len(user_id) > 100
                    ):
                        return {
                            "statusCode": 400,
                            "body": json.dumps({
                                "success": False,
                                "error": "Identificador de conversación Playground inválido"
                            })
                        }

                    # Validar mensaje.
                    if (
                        not isinstance(user_question, str)
                        or not user_question.strip()
                        or len(user_question) > 5000
                    ):
                        return {
                            "statusCode": 400,
                            "body": json.dumps({
                                "success": False,
                                "error": "El mensaje es obligatorio y no puede superar los 5000 caracteres"
                            })
                        }

                    user_question = user_question.strip()

                    # El Playground utiliza las reglas del canal web.
                    policy = business_config.get(
                        "channels",
                        {}
                    ).get("web")

                    if not isinstance(policy, dict):
                        return {
                            "statusCode": 500,
                            "body": json.dumps({
                                "success": False,
                                "error": "No se encontró la política del canal web"
                            })
                        }

                    channel = "playground"

                    # 1. Recuperar memoria aislada y detectar rechazos.
                    memory = preparar_contexto_usuario(
                        table=playground_table,
                        user_id=user_id,
                        user_question=user_question,
                        business_config=business_config
                    )

                    # 2. Analizar campos pendientes.
                    required_fields = business_config.get(
                        "required_fields",
                        []
                    )

                    optional_fields = business_config.get(
                        "optional_fields",
                        []
                    )

                    required_fields, faltantes = obtener_campos_faltantes(
                        memory,
                        required_fields,
                        business_config
                    )

                    faltantes_texto = ", ".join(faltantes)

                    # 3. Generar respuesta con el motor existente.
                    ai_response = obtener_respuesta_ai(
                        client=client,
                        prompt_config=prompt_config,
                        agency_knowledge=agency_knowledge,
                        memory=memory,
                        user_question=user_question,
                        faltantes_texto=faltantes_texto,
                        required_fields=required_fields,
                        optional_fields=optional_fields,
                        channel=channel,
                        business_config=business_config
                    )

                    extracted = ai_response.get(
                        "extracted_data",
                        {}
                    )

                    # 4. Actualizar memoria en modo simulado.
                    memory = actualizar_memoria(
                        memory=memory,
                        extracted=extracted,
                        user_question=user_question,
                        business_config=business_config,
                        ai_response=ai_response,
                        required_fields=required_fields,
                        policy=policy,
                        channel=channel,
                        simulate=True
                    )

                    # 5. Calcular estado del lead sin integraciones externas.
                    lead_management = business_config.get(
                        "lead_management",
                        {}
                    )

                    new_status = None

                    if lead_management.get("enabled", False):
                        new_status = calcular_estado_lead(
                            memory=memory,
                            required_fields=required_fields,
                            policy=policy
                        )

                    # 6. Guardar exclusivamente en DynamoDB Playground.
                    guardar_memoria(
                        table=playground_table,
                        memory=memory,
                        user_question=user_question,
                        ai_response=ai_response,
                        new_status=new_status,
                        channel=channel
                    )

                    # 7. Devolver resultado al frontend.
                    return {
                        "statusCode": 200,
                        "body": json.dumps({
                            "success": True,
                            "user_id": user_id,
                            "answer": ai_response.get("answer", ""),
                            "extracted_data": extracted,
                            "intent": ai_response.get("intent"),
                            "confidence": ai_response.get("confidence"),
                            "next_action": ai_response.get("next_action"),
                            "lead_status": new_status,
                            "memory": memory # Solo devolvemos memory en desarrollo en prod esto hay que quitarlo
                        }, default=str)
                    }

                elif action == "list":

                    try:
                        result = listar_conversaciones(
                            table=selected_table,
                            limit=body.get("limit", 20),
                            next_token=body.get("next_token")
                        )

                    except ValueError as error:
                        return {
                            "statusCode": 400,
                            "body": json.dumps({
                                "success": False,
                                "error": str(error)
                            })
                        }

                    return {
                        "statusCode": 200,
                        "body": json.dumps(
                            {
                                "success": True,
                                **result
                            },
                            default=str
                        )
                    }

                elif action == "detail":

                    user_id = body.get("user_id")

                    if not isinstance(user_id, str) or not user_id.strip():
                        return {
                            "statusCode": 400,
                            "body": json.dumps({
                                "success": False,
                                "error": "El identificador de la conversación es obligatorio"
                            })
                        }

                    conversation = obtener_detalle_conversacion(
                        table=selected_table,
                        user_id=user_id.strip()
                    )

                    if not conversation:
                        return {
                            "statusCode": 404,
                            "body": json.dumps({
                                "success": False,
                                "error": "No se encontró la conversación"
                            })
                        }

                    return {
                        "statusCode": 200,
                        "body": json.dumps({
                            "success": True,
                            "conversation": conversation
                        }, default=str)
                    }

                
                elif action == "playground_message":

                    if playground_table is None:
                        return {
                            "statusCode": 500,
                            "body": json.dumps({
                                "success": False,
                                "error": "La tabla Playground no está configurada"
                            })
                        }

                    user_id = body.get("user_id")
                    user_question = body.get("message")

                    if (
                        not isinstance(user_id, str)
                        or not user_id.startswith("playground#")
                    ):
                        return {
                            "statusCode": 400,
                            "body": json.dumps({
                                "success": False,
                                "error": "Identificador de conversación Playground inválido"
                            })
                        }

                    if (
                        not isinstance(user_question, str)
                        or not user_question.strip()
                    ):
                        return {
                            "statusCode": 400,
                            "body": json.dumps({
                                "success": False,
                                "error": "El mensaje no puede estar vacío"
                            })
                        }

                    user_question = user_question.strip()

                    if len(user_question) > 5000:
                        return {
                            "statusCode": 400,
                            "body": json.dumps({
                                "success": False,
                                "error": "El mensaje supera el límite permitido"
                            })
                        }

                    channel = "playground"
                    policy = business_config.get(
                        "channels",
                        {}
                    ).get("web", {})

                    memory = preparar_contexto_usuario(
                        table=playground_table,
                        user_id=user_id,
                        user_question=user_question,
                        business_config=business_config
                    )

                    required_fields = business_config.get(
                        "required_fields",
                        []
                    )

                    optional_fields = business_config.get(
                        "optional_fields",
                        []
                    )

                    required_fields, faltantes = obtener_campos_faltantes(
                        memory,
                        required_fields,
                        business_config
                    )

                    faltantes_texto = ", ".join(faltantes)

                    ai_response = obtener_respuesta_ai(
                        client=client,
                        prompt_config=prompt_config,
                        agency_knowledge=agency_knowledge,
                        memory=memory,
                        user_question=user_question,
                        faltantes_texto=faltantes_texto,
                        required_fields=required_fields,
                        optional_fields=optional_fields,
                        channel=channel,
                        business_config=business_config
                    )

                    extracted = ai_response.get(
                        "extracted_data",
                        {}
                    )

                    memory = actualizar_memoria(
                        memory=memory,
                        extracted=extracted,
                        user_question=user_question,
                        business_config=business_config,
                        ai_response=ai_response,
                        required_fields=required_fields,
                        policy=policy,
                        channel=channel,
                        simulate=True
                    )

                    lead_management = business_config.get(
                        "lead_management",
                        {}
                    )

                    new_status = None

                    if lead_management.get("enabled", False):
                        new_status = calcular_estado_lead(
                            memory=memory,
                            required_fields=required_fields,
                            policy=policy
                        )

                    guardar_memoria(
                        table=playground_table,
                        memory=memory,
                        user_question=user_question,
                        ai_response=ai_response,
                        new_status=new_status,
                        channel=channel
                    )

                    return {
                        "statusCode": 200,
                        "body": json.dumps({
                            "success": True,
                            "user_id": user_id,
                            "answer": ai_response.get("answer", ""),
                            "intent": ai_response.get("intent"),
                            "next_action": ai_response.get("next_action"),
                            "lead_status": new_status,
                            "memory": memory
                        }, default=str)
                    }


                elif action == "pause":

                    memory = obtener_memoria(
                        table,
                        chat_id,
                        business_config
                    )
                
                    memory = pausar_bot(
                        memory,
                        days
                    )
                
                    guardar_estado_chat(
                        table,
                        memory
                    )
                
                    return {
                        "statusCode": 200,
                        "body": json.dumps({
                            "success": True,
                            "chat_id": chat_id,
                            "paused_until": memory["bot_disabled_until"]
                        })
                    }
    
                elif action == "resume":
    
                    memory = obtener_memoria(
                        table,
                        chat_id,
                        business_config
                    )
                
                    memory = activar_bot(
                        memory
                    )
                
                    guardar_estado_chat(
                        table,
                        memory
                    )
                
                    return {
                        "statusCode": 200,
                        "body": json.dumps({
                            "success": True,
                            "chat_id": chat_id,
                            "message": "Chat reactivado"
                        })
                    }

                else:
                    return {
                        "statusCode": 400,
                        "body": json.dumps({
                            "error": f"Acción desconocida: {action}"
                        })
                    }

            # Eventos ACK de WhatCRM
            if "acks" in body:
            
                print("Evento ACK ignorado")
            
                return {
                    "statusCode": 200,
                    "body": json.dumps({
                        "status": "ack_ignored"
                    })
                }
        
            user_id = None
            chat_id = None
            user_question = None
            channel = None
        
            request = parse_request(
                body,
                business_config
            )

            print(
                "REQUEST PARSEADO:",
                json.dumps(request, default=str),
                flush=True
            )
            
            if request is None:
            
                return {
                    "statusCode": 200,
                    "body": json.dumps({
                        "ok": True
                    })
                }
            
            channel = request["channel"]
            policy = request["policy"]
            user_id = request["user_id"]
            chat_id = request["chat_id"]
            sender_id = request.get("sender_id")
            user_question = request["question"]
            
            print(f"Canal: {channel}")
            print(f"Usuario: {user_id}")
            print(f"Chat: {chat_id}")
            print(f"Pregunta: {user_question}")
        
        except Exception as parse_err:
        
            print("ERROR PARSEO")
            print(str(parse_err))
        
            return {
                "statusCode": 400,
                "body": json.dumps({
                    "error": str(parse_err)
                })
            }
    
    # =====================================================
    # 2. Preparar contexto del usuario
    # =====================================================
    
        memory = preparar_contexto_usuario(
            table=table,
            user_id=user_id,
            user_question=user_question,
            business_config=business_config
        )
        
        print(
            "MEMORIA RECUPERADA:",
            json.dumps(memory, default=str),
            flush=True
        )
        
        conversation_owner_before = memory.get("conversation_owner")

        memory = verificar_timeout_conversacion(
            memory,
            business_config
        )
        
        if (
            conversation_owner_before == "human"
            and memory.get("conversation_owner") == "bot"
        ):
            guardar_estado_chat(
                table,
                memory
            )
        
        chat_pausado = bot_esta_pausado(memory)
        
        print(
            "DEBUG PAUSA - chat_pausado:",
            chat_pausado,
            flush=True
        )
        
        if chat_pausado:
        
            print("BOT PAUSADO PARA ESTE CHAT")
        
            if not es_comando_admin(user_question):
        
                return {
                    "statusCode": 200,
                    "body": json.dumps({
                        "ok": True
                    })
                }
       
    # =====================================================
    # 3. Analizar estado del lead
    # =====================================================
        required_fields = business_config.get(
            "required_fields",
            []
        )

        optional_fields = business_config.get(
            "optional_fields",
            []
        )

        required_fields, faltantes = obtener_campos_faltantes(
            memory,
            required_fields,
            business_config
        )
        
        faltantes_texto = ", ".join(faltantes)
        
    # =====================================================
    # 4. Validaciones previas al procesamiento
    # =====================================================
        # Comandos de administración
        print("Pregunta:", repr(user_question))
        print("Es comando:", es_comando_admin(user_question))

        if (
            channel == "whatsapp"
            and es_comando_admin(user_question)
        ):
        
            if not es_administrador(sender_id, config):
        
                print("COMANDO ADMINISTRATIVO NO AUTORIZADO")
        
                return {
                    "statusCode": 200,
                    "body": json.dumps({
                        "status": "unauthorized"
                    })
                }
        
            print(">>> ENTRANDO A PROCESAR_COMANDO_ADMIN <<<")
        
            respuesta = procesar_comando_admin(
                memory=memory,
                table=table,
                comando=user_question,
                user_id=sender_id,
                config=config,
                config_table=config_table,
                business_config=business_config,
                bucket_name=BUCKET_NAME,
                business_file=BUSINESS_FILE,
                send_messages=SEND_WHATSAPP_MESSAGES,
                instance=WHATCRM_INSTANCE,
                token=WHATCRM_TOKEN,
            )
        
            if respuesta:
                return respuesta

            return {
                "statusCode": 200,
                "body": json.dumps({
                    "answer": "Comando no reconocido. Utiliza #bot help para consultar los comandos disponibles."
                })
            }

        if memory.get("conversation_owner") == "human":

            print("Conversación bajo atención humana.")
        
            return {
                "statusCode": 200,
                "body": json.dumps({
                    "status": "human_handoff"
                })
            }

        if not puede_responder(memory, config, channel):

            print("Bot deshabilitado para esta conversación.")
        
            return {
                "statusCode": 200,
                "body": json.dumps({
                    "status": "bot_disabled"
                })
            }
        
        # Validar horario laboral  
        if (
            channel == "whatsapp"
            and not esta_en_horario_laboral(business_config)
        ):

            respuesta = business_config.get(
                "outside_hours_message",
                "🕒 En este momento estamos fuera de nuestro horario de atención."
            )
        
            responder_whatsapp(
                respuesta,
                user_id,
                SEND_WHATSAPP_MESSAGES,
                WHATCRM_INSTANCE,
                WHATCRM_TOKEN
            )
        
            return {
                "statusCode": 200,
                "body": json.dumps({
                    "answer": respuesta
                })
            }

    # =====================================================
    # 5. Generación de respuesta con IA
    # =====================================================
        ai_response = obtener_respuesta_ai(
            client=client,
            prompt_config=prompt_config,
            agency_knowledge=agency_knowledge,
            memory=memory,
            user_question=user_question,
            faltantes_texto=faltantes_texto,
            required_fields=required_fields,
            optional_fields=optional_fields,
            channel=channel,
            business_config=business_config,
        )

        extracted = ai_response.get("extracted_data", {})
        print("=== EXTRACTED BEFORE SYNC ===", extracted)
        print("=== AI_RESPONSE KEYS ===", ai_response.keys()) 
    
    # =====================================================
    # 6. Actualización del contexto del usuario
    # =====================================================
        # Actualizar Memoria
        memory = actualizar_memoria(
            memory=memory,
            extracted=extracted,
            user_question=user_question,
            business_config=business_config,
            ai_response=ai_response,
            required_fields=required_fields,
            policy=policy,
            channel=channel
        )
   
    # =====================================================
    # 7. GESTIÓN DE LEAD
    # =====================================================
        
        lead_management = business_config.get(
            "lead_management",
            {}
        )
        
        lead_management_enabled = lead_management.get(
            "enabled",
            False
        )
        
        new_status = None

        if lead_management_enabled:
        
            new_status = calcular_estado_lead(
                memory=memory,
                required_fields=required_fields,
                policy=policy
            )
        
        crm_config = business_config.get("crm", {})

        crm_eligibility = evaluar_elegibilidad_crm(
            memory=memory,
            channel=channel,
            crm_config=crm_config
        )

        if (
            crm_config.get("enabled", False)
            and crm_eligibility
            and crm_eligibility.get("eligible", False)
            and BITRIX_WEBHOOK
        ):
            enviar_lead_bitrix(
                memory=memory,
                user_id=user_id,
                user_question=user_question,
                ai_response=ai_response,
                business_config=business_config,
                BITRIX_WEBHOOK=BITRIX_WEBHOOK
            )

    # =====================================================
    # 8. Persistencia
    # =====================================================    
        # 6. Guardar Memoria
        guardar_memoria(
            table=table,
            memory=memory,
            user_question=user_question,
            ai_response=ai_response,
            new_status=new_status,
            channel=channel
         )

        if AUDIT_BUCKET:

            guardar_auditoria(
                bucket=AUDIT_BUCKET,
                user_id=user_id,
                user_question=user_question,
                ai_answer=ai_response.get("answer"),
                memory=memory,
                lead_status=new_status
            )

    # =====================================================
    # 9. Envío de la respuesta
    # =====================================================
        
        if channel == "whatsapp":

            respuesta_texto = ai_response.get("answer", "")
        
            responder_whatsapp(
                respuesta_texto,
                user_id,
                SEND_WHATSAPP_MESSAGES,
                WHATCRM_INSTANCE,
                WHATCRM_TOKEN
            )
        
            debug_response = {
                "status": "sent"
            }
            if DEBUG_WHATSAPP:
                debug_response.update({
                    "answer": ai_response.get("answer"),
                    "memory": convert_decimals(memory),
                    "lead_status": memory.get("lead_status"),
                    "user_type": memory.get("user_type"),
                    "budget_status": memory.get("budget_status"),
                    "channel": channel,
                    "lead_sent": memory.get("lead_sent"),
                    "lead_id": memory.get("lead_id"),
                    "phone_contact": memory.get("phone_contact"),
                    "budget_unknown": memory.get("budget_unknown"),
                    "send_whatsapp_messages": SEND_WHATSAPP_MESSAGES
                })

            return {
                "statusCode": 200,
                "body": json.dumps(
                    convert_decimals(debug_response)
                )
            }
        
        elif channel == "web":
        
            return {
                "statusCode": 200,
                "body": json.dumps({
                "answer": ai_response.get("answer")
                })
            }
        
        else:
        
            return {
                "statusCode": 500,
                "body": json.dumps({
                    "error": "Canal desconocido"
                })
            }
        
    # =====================================================
    # Manejo global de errores
    # =====================================================

    except Exception as e:
        print("========== ERROR GENERAL ==========")
        traceback.print_exc()
    
        return {
            "statusCode": 500,
            "body": json.dumps({
                "answer": "Lo siento, tuve un error interno."
            })
        }