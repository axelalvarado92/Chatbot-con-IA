import { apiRequest } from '../../../services/apiService';

// Obtener conversaciones con paginación
export async function getConversations({
  limit = 20,
  next_token = null,
} = {}) {
  return await apiRequest('/control', {
    method: 'POST',
    body: {
      action: 'list',
      limit,
      ...(next_token && {
        next_token,
      }),
    },
  });
}

// Obtener el detalle de una conversación
export async function getConversation(userId) {
  return await apiRequest('/control', {
    method: 'POST',
    body: {
      action: 'detail',
      user_id: userId,
    },
  });
}
