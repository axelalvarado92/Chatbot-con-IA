function ConversationsPage() {
  return (
    <>
      <div className="content-intro">
        <h2>Conversaciones</h2>
        <p>
          Consultá y gestioná las conversaciones mantenidas por los asistentes.
        </p>
      </div>

      <section className="dashboard-empty-state">
        <div className="empty-state-mark">CV</div>
        <h2>Gestión de conversaciones</h2>
        <p>
          Aquí vas a poder consultar el historial de interacciones,
          revisar conversaciones y facilitar la intervención humana.
        </p>
      </section>
    </>
  );
}

export default ConversationsPage;