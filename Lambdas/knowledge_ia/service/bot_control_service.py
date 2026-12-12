from service.bot_pause_service import (
    bot_esta_pausado,
    pausar_bot,
    activar_bot
)

def puede_responder(memory, config, channel):

    # La web siempre responde
    if channel == "web":
        return True

    # Chat pausado temporalmente
    if bot_esta_pausado(memory):
        return False

    # Bot global
    if not config.get("bot_enabled", True):
        return False

    return True

def es_administrador(user_id, config):

    if not user_id:
        return False

    numero = user_id.split("@")[0]

    administradores = config.get("admin_phone", [])

    if isinstance(administradores, str):
        administradores = [administradores]

    return numero in administradores

def es_comando_admin(texto):
    if not texto:
        return False

    texto = texto.strip().lower()

    return (
        texto.startswith("#bot")
        or texto.startswith("#chat")
    )