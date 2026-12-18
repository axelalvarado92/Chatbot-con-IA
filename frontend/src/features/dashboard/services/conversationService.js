import { apiRequest } from '../../../services/apiService';

// Obtener conversaciones con paginación
export async function getConversations({
  limit = 20,
  next_token = null,
  environment = 'production',
} = {}) {
  return await apiRequest('/control', {
    method: 'POST',
    body: {
      action: 'list',
      limit,
      environment,
      ...(next_token && {
        next_token,
      }),
    },
  });
}

// Obtener el detalle de una conversación
export async function getConversation(
  userId,
  environment = 'production'
) {
  return await apiRequest('/control', {
    method: 'POST',
    body: {
      action: 'detail',
      user_id: userId,
      environment,
    },
  });
}

// Enviar un mensaje al asistente en el Playground
export async function sendPlaygroundMessage(userId, message) {
  return await apiRequest('/control', {
    method: 'POST',
    body: {
      action: 'playground_message',
      environment: 'playground',
      user_id: userId,
      message,
    },
  });
}