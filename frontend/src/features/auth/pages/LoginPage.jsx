import { useState } from 'react';
import { Navigate, useNavigate } from 'react-router-dom';

import { useAuth } from '../../../context/useAuth';

import LoginForm from '../components/LoginForm';
import NewPasswordForm from '../components/NewPasswordForm';

function LoginPage() {
  const { status, login, completeNewPassword } = useAuth();

  const navigate = useNavigate();

  const [step, setStep] = useState('login');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function handleLogin(event) {
    event.preventDefault();
    setError('');

    const formData = new FormData(event.currentTarget);
    const email = formData.get('email');
    const password = formData.get('password');

    setLoading(true);

    try {
      const result = await login(email, password);

      if (result.isSignedIn) {
        navigate('/dashboard', { replace: true });
      } else if (
        result.nextStep.signInStep ===
        'CONFIRM_SIGN_IN_WITH_NEW_PASSWORD_REQUIRED'
      ) {
        setStep('new-password');
      } else {
        setError('La cuenta requiere un paso de autenticación no implementado.');
      }
    } catch (err) {
      console.error('Error de autenticación:', err);
      setError('No se pudo iniciar sesión. Verificá tus credenciales.');
    } finally {
      setLoading(false);
    }
  }

  async function handleNewPassword(event) {
    event.preventDefault();
    setError('');

    const formData = new FormData(event.currentTarget);
    const newPassword = formData.get('newPassword');
    const confirmPassword = formData.get('confirmPassword');

    if (newPassword !== confirmPassword) {
      setError('Las contraseñas no coinciden.');
      return;
    }

    if (newPassword.length < 12) {
      setError('La contraseña debe tener al menos 12 caracteres.');
      return;
    }

    setLoading(true);

    try {
      const result = await completeNewPassword(newPassword);

      if (result.isSignedIn) {
        navigate('/dashboard', { replace: true });
      } else {
        setError('Cognito solicitó otro paso de autenticación no implementado.');
      }
    } catch (err) {
      console.error('Error al cambiar la contraseña:', err);
      setError('No se pudo actualizar la contraseña. Verificá los requisitos.');
    } finally {
      setLoading(false);
    }
  }

  if (status === 'checking') {
    return (
      <main className="auth-layout">
        <section className="auth-card">
          <div className="brand-mark">AV</div>
          <div className="auth-heading">
            <h1>Verificando sesión</h1>
            <p className="auth-description">
              Comprobando tu autenticación...
            </p>
          </div>
        </section>
      </main>
    );
  }

  if (status === 'authenticated') {
    return <Navigate to="/dashboard" replace />;
  }

  return (
    <main className="auth-layout">
      <section className="auth-card">
        <div className="brand-mark">AV</div>

        <div className="auth-heading">
          <span className="eyebrow">ASISTENTE VIRTUAL</span>

          <h1>
            {step === 'login'
              ? 'Bienvenido'
              : 'Actualizá tu contraseña'}
          </h1>

          <p className="auth-description">
            {step === 'login'
              ? 'Ingresá a tu cuenta para continuar.'
              : 'Por seguridad, necesitás establecer una nueva contraseña.'}
          </p>
        </div>

        {step === 'login' ? (
          <LoginForm
            onSubmit={handleLogin}
            loading={loading}
            error={error}
          />
        ) : (
          <NewPasswordForm
            onSubmit={handleNewPassword}
            loading={loading}
            error={error}
          />
        )}

        <p className="auth-footer">
          Acceso privado · Plataforma de gestión
        </p>
      </section>
    </main>
  );
}

export default LoginPage;