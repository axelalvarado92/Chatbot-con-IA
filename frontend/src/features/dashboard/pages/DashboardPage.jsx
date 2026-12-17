function DashboardPage() {
  return (
    <>
      <div className="content-intro">
        <h2>Bienvenido</h2>

        <p>
          Desde aquí vas a poder administrar tus asistentes virtuales,
          conversaciones y oportunidades comerciales.
        </p>
      </div>

      <section className="dashboard-empty-state">
        <div className="empty-state-mark">AV</div>

        <h2>Tu espacio de trabajo</h2>

        <p>
          A medida que incorporemos los módulos de la plataforma,
          vas a encontrar aquí la información y actividad de tu negocio.
        </p>
      </section>
    </>
  );
}

export default DashboardPage;