import base64
import json
from boto3.dynamodb.conditions import Key

DEFAULT_LIMIT = 20
MAX_LIMIT = 50

def listar_conversaciones(table, limit=DEFAULT_LIMIT, next_token=None):

    limit = max(1, min(int(limit), MAX_LIMIT))

    query_kwargs = {
        "IndexName": "conversations-by-activity",
        "KeyConditionExpression": Key("conversation_partition").eq("ALL"),
        "ScanIndexForward": False,
        "ProjectionExpression": (
            "user_id, #name, phone_contact, #channel, "
            "created_at, last_interaction, conversation_owner, "
            "bot_disabled_until, lead_status"
        ),
        "ExpressionAttributeNames": {
            "#name": "name",
            "#channel": "channel"
        },
        "Limit": limit
    }

    if next_token:
        try:
            decoded_token = base64.urlsafe_b64decode(
                next_token.encode("utf-8")
            )

            query_kwargs["ExclusiveStartKey"] = json.loads(
                decoded_token.decode("utf-8")
            )

        except Exception:
            raise ValueError("Token de paginación inválido")

    response = table.query(**query_kwargs)

    conversations = response.get("Items", [])

    last_key = response.get("LastEvaluatedKey")

    encoded_token = None

    if last_key:
        encoded_token = base64.urlsafe_b64encode(
            json.dumps(last_key).encode("utf-8")
        ).decode("utf-8")

    return {
        "conversations": conversations,
        "next_token": encoded_token
    }

def obtener_detalle_conversacion(table, user_id):

    if not user_id:
        raise ValueError("El identificador de la conversación es obligatorio")

    response = table.get_item(
        Key={
            "user_id": user_id
        }
    )

    conversation = response.get("Item")

    if not conversation:
        return None

    return conversation


