import { useState } from 'react';
import { useNavigate, Outlet } from 'react-router-dom';

import { useAuth } from '../../../context/useAuth';

import DashboardSidebar from './DashboardSidebar';

function DashboardLayout() {
  const { logout } = useAuth();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function handleLogout() {
    setLoading(true);
    setError('');

    try {
      await logout();
      navigate('/login', { replace: true });
    } catch (err) {
      console.error('Error al cerrar sesión:', err);
      setError('No se pudo cerrar la sesión.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="dashboard-layout">
      <DashboardSidebar />

      <main className="dashboard-main">
        <header className="dashboard-header">
          <div>
            <span className="header-eyebrow">PANEL DE CONTROL</span>
            <h1>Asistente Virtual</h1>
          </div>

          <div className="header-account">
            <div className="account-avatar">A</div>
            <span>Administrador</span>
          </div>
        </header>

        <div className="dashboard-content">
          {error && (
            <p className="form-error dashboard-error" role="alert">
              {error}
            </p>
          )}

          <Outlet />
        </div>

        <footer className="dashboard-footer">
          <span>Plataforma de gestión de asistentes virtuales</span>

          <button
            className="logout-button"
            type="button"
            onClick={handleLogout}
            disabled={loading}
          >
            {loading ? 'Cerrando sesión...' : 'Cerrar sesión'}
          </button>
        </footer>
      </main>
    </div>
  );
}

export default DashboardLayout;