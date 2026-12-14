import {
  signIn,
  confirmSignIn,
  signOut,
  fetchAuthSession,
} from 'aws-amplify/auth';

// Iniciar sesión con correo y contraseña
export async function login(email, password) {
  return await signIn({
    username: email.trim().toLowerCase(),
    password,
  });
}

// Confirmar el cambio de contraseña obligatorio
export async function completeNewPassword(newPassword) {
  return await confirmSignIn({
    challengeResponse: newPassword,
  });
}

// Cerrar sesión
export async function logout() {
  return await signOut();
}

// Obtener la sesión y sus tokens
export async function getSession() {
  const session = await fetchAuthSession();

  return {
    accessToken: session.tokens?.accessToken?.toString(),
    idToken: session.tokens?.idToken?.toString(),
  };
}
