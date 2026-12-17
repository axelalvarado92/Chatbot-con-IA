import { getSession } from './authService';

const API_URL = import.meta.env.VITE_API_URL;

// Realizar solicitudes autenticadas al backend
export async function apiRequest(
  path,
  {
    method = 'GET',
    body,
  } = {}
) {
  if (!API_URL) {
    throw new Error('La URL de la API no está configurada.');
  }

  const { idToken } = await getSession();

  if (!idToken) {
    throw new Error('No hay una sesión autenticada.');
  }

  const response = await fetch(
    `${API_URL.replace(/\/+$/, '')}${path}`,
    {
      method,
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${idToken}`,
      },
      ...(body !== undefined && {
        body: JSON.stringify(body),
      }),
    }
  );

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(
      data?.error ||
      data?.message ||
      `Error en la API: ${response.status}`
    );
  }

  return data;
}
