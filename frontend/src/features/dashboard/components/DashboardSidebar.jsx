import { NavLink } from 'react-router-dom';

const navigationItems = [
  { label: 'Resumen', path: '/dashboard' },
  { label: 'Asistentes', path: '/dashboard/assistants' },
  { label: 'Playground', path: '/dashboard/playground' },
  { label: 'Conversaciones', path: '/dashboard/conversations' },
  { label: 'Leads', path: '/dashboard/leads' },
  { label: 'Configuración', path: '/dashboard/settings' },
];

function DashboardSidebar() {
  return (
    <aside className="dashboard-sidebar">
      <div className="sidebar-brand">
        <div className="brand-mark">AV</div>

        <div className="sidebar-brand-text">
          <strong>Asistente Virtual</strong>
          <span>Plataforma de gestión</span>
        </div>
      </div>

      <div className="sidebar-section">
        <span className="sidebar-section-label">GENERAL</span>

        <nav
          className="sidebar-navigation"
          aria-label="Navegación principal"
        >
          {navigationItems.map((item) => (
            <NavLink
              key={item.path}
              to={item.path}
              end={item.path === '/dashboard'}
              className={({ isActive }) =>
                `navigation-item ${isActive ? 'active' : ''}`
              }
            >
              {item.label}
            </NavLink>
          ))}
        </nav>
      </div>

      <div className="sidebar-footer">
        <span>ASISTENTE VIRTUAL</span>
        <p>Entorno de administración</p>
      </div>
    </aside>
  );
}

export default DashboardSidebar;