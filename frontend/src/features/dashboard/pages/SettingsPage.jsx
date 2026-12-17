function SettingsPage() {
  return (
    <>
      <div className="content-intro">
        <h2>Configuración</h2>
        <p>
          Administrá los parámetros generales de la plataforma y sus implementaciones.
        </p>
      </div>

      <section className="dashboard-empty-state">
        <div className="empty-state-mark">CF</div>
        <h2>Configuración de la plataforma</h2>
        <p>
          Aquí vas a poder gestionar las configuraciones de los negocios,
          las funcionalidades disponibles y las integraciones.
        </p>
      </section>
    </>
  );
}

export default SettingsPage;