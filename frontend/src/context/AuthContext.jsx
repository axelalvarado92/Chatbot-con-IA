import {
  useEffect,
  useState,
} from 'react';

import { AuthContext } from './authContext';

import {
  completeNewPassword as completeNewPasswordService,
  getSession,
  login as loginService,
  logout as logoutService,
} from '../services/authService';

export function AuthProvider({ children }) {
  const [status, setStatus] = useState('checking');

  useEffect(() => {
    let isMounted = true;

    async function restoreSession() {
      try {
        const session = await getSession();

        if (isMounted) {
          setStatus(
            session.accessToken ? 'authenticated' : 'unauthenticated'
          );
        }
      } catch (error) {
        console.error('Error recuperando la sesión:', error);

        if (isMounted) {
          setStatus('unauthenticated');
        }
      }
    }

    restoreSession();

    return () => {
      isMounted = false;
    };
  }, []);

  async function login(email, password) {
    const result = await loginService(email, password);

    if (result.isSignedIn) {
      await getSession();
      setStatus('authenticated');
    }

    return result;
  }

  async function completeNewPassword(newPassword) {
    const result = await completeNewPasswordService(newPassword);

    if (result.isSignedIn) {
      await getSession();
      setStatus('authenticated');
    }

    return result;
  }

  async function logout() {
    await logoutService();
    setStatus('unauthenticated');
  }

  const value = {
    status,
    isAuthenticated: status === 'authenticated',
    login,
    completeNewPassword,
    logout,
  };

  return (
    <AuthContext.Provider value={value}>
      {children}
    </AuthContext.Provider>
  );
}