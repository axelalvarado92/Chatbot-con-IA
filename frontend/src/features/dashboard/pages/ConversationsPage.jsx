
import { useCallback, useEffect, useRef, useState } from 'react';

import {
  getConversations,
  getConversation,
} from '../services/conversationService';

const PAGE_SIZE = 20;

function formatDate(value) {
  if (!value) return 'Sin actividad';

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) {
    return 'Fecha no disponible';
  }

  return new Intl.DateTimeFormat('es-AR', {
    dateStyle: 'short',
    timeStyle: 'short',
  }).format(date);
}

function getLeadStatusLabel(status) {
  if (!status) return 'No calificado';

  const labels = {
    cold: 'Frío',
    warm: 'Templado',
    hot: 'Caliente',
  };

  return labels[status] || status;
}

function ConversationsPage() {
  const [conversations, setConversations] = useState([]);
  const [nextToken, setNextToken] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [selectedConversationId, setSelectedConversationId] = useState(null);
  const [conversationDetail, setConversationDetail] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState('');

  const detailRequestId = useRef(0);

  const loadConversations = useCallback(async (token = null) => {
    setLoading(true);
    setError('');

    try {
      const response = await getConversations({
        limit: PAGE_SIZE,
        next_token: token,
      });

      setConversations(response.conversations || []);
      setNextToken(response.next_token || null);
    } catch (err) {
      console.error('Error cargando conversaciones:', err);
      setError(err.message || 'No se pudieron cargar las conversaciones.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    async function initialize() {
      await loadConversations();
    }

    initialize();
  }, [loadConversations]);

  async function handleSelectConversation(userId) {
    if (selectedConversationId === userId) {
      detailRequestId.current += 1;
      setSelectedConversationId(null);
      setConversationDetail(null);
      setDetailError('');
      setDetailLoading(false);
      return;
    }

    const requestId = ++detailRequestId.current;

    setSelectedConversationId(userId);
    setConversationDetail(null);
    setDetailError('');
    setDetailLoading(true);

    try {
      const response = await getConversation(userId);

      if (requestId !== detailRequestId.current) return;

      if (!response.conversation) {
        throw new Error('No se pudo recuperar el detalle de la conversación.');
      }

      setConversationDetail(response.conversation);
    } catch (err) {
      if (requestId !== detailRequestId.current) return;

      console.error('Error cargando detalle:', err);
      setDetailError(
        err.message || 'No se pudo cargar el detalle de la conversación.'
      );
    } finally {
      if (requestId === detailRequestId.current) {
        setDetailLoading(false);
      }
    }
  }

  return (
    <>
      <div className="content-intro">
        <h2>Conversaciones</h2>
        <p>
          Consultá y gestioná las conversaciones mantenidas por los asistentes.
        </p>
      </div>

      <section className="conversations-section">
        <div className="conversations-header">
          <div>
            <h2>Historial de conversaciones</h2>
            <p>Interacciones registradas por los asistentes.</p>
          </div>

          <button
            className="conversations-refresh"
            type="button"
            onClick={() => loadConversations()}
            disabled={loading}
          >
            Actualizar
          </button>
        </div>

        {loading && (
          <div className="conversations-message">
            Cargando conversaciones...
          </div>
        )}

        {!loading && error && (
          <div className="conversations-message conversations-error" role="alert">
            <p>{error}</p>
            <button
              type="button"
              className="conversations-retry"
              onClick={() => loadConversations()}
            >
              Reintentar
            </button>
          </div>
        )}

        {!loading && !error && conversations.length === 0 && (
          <div className="conversations-message">
            Todavía no hay conversaciones registradas.
          </div>
        )}

        {!loading && !error && conversations.length > 0 && (
          <>
            <div className="conversations-table-wrapper">
              <table className="conversations-table">
                <thead>
                  <tr>
                    <th>Contacto</th>
                    <th>Canal</th>
                    <th>Estado del lead</th>
                    <th>Responsable</th>
                    <th>Última interacción</th>
                  </tr>
                </thead>

                <tbody>
                  {conversations.map((conversation) => (
                    <tr
                      key={conversation.user_id}
                      className={
                        selectedConversationId === conversation.user_id
                          ? 'conversation-row-selected'
                          : ''
                      }
                    >
                      <td>
                        <button
                          type="button"
                          className="conversation-contact-button"
                          onClick={() =>
                            handleSelectConversation(conversation.user_id)
                          }
                        >
                          <div className="conversation-contact">
                            <strong>
                              {conversation.name || 'Contacto sin nombre'}
                            </strong>
                            <span>
                              {conversation.phone_contact || 'Sin teléfono'}
                            </span>
                          </div>
                        </button>
                      </td>

                      <td>
                        {conversation.channel || 'No disponible'}
                      </td>

                      <td>
                        <span className="conversation-status">
                          {getLeadStatusLabel(conversation.lead_status)}
                        </span>
                      </td>

                      <td>
                        {conversation.conversation_owner === 'human'
                          ? 'Humano'
                          : 'Asistente'}
                      </td>

                      <td>
                        {formatDate(conversation.last_interaction)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {selectedConversationId && (
              <section className="conversation-detail">
                <div className="conversation-detail-header">
                  <div>
                    <h3>Detalle de conversación</h3>
                    <p>Información del contacto e historial de mensajes.</p>
                  </div>

                  <button
                    type="button"
                    className="conversations-refresh"
                    onClick={() => handleSelectConversation(selectedConversationId)}
                  >
                    Cerrar
                  </button>
                </div>

                {detailLoading && (
                  <div className="conversations-message">
                    Cargando detalle...
                  </div>
                )}

                {!detailLoading && detailError && (
                  <div
                    className="conversations-message conversations-error"
                    role="alert"
                  >
                    {detailError}
                  </div>
                )}

                {!detailLoading && !detailError && conversationDetail && (
                  <>
                    <div className="conversation-detail-info">
                      <div>
                        <span>Contacto</span>
                        <strong>
                          {conversationDetail.name || 'Sin nombre'}
                        </strong>
                      </div>

                      <div>
                        <span>Teléfono</span>
                        <strong>
                          {conversationDetail.phone_contact || 'Sin teléfono'}
                        </strong>
                      </div>

                      <div>
                        <span>Canal</span>
                        <strong>
                          {conversationDetail.channel || 'No disponible'}
                        </strong>
                      </div>

                      <div>
                        <span>Responsable</span>
                        <strong>
                          {conversationDetail.conversation_owner === 'human'
                            ? 'Humano'
                            : 'Asistente'}
                        </strong>
                      </div>

                      <div>
                        <span>Estado del lead</span>
                        <strong>
                          {getLeadStatusLabel(conversationDetail.lead_status)}
                        </strong>
                      </div>

                      <div>
                        <span>Última interacción</span>
                        <strong>
                          {formatDate(conversationDetail.last_interaction)}
                        </strong>
                      </div>
                    </div>

                    <div className="conversation-history">
                      <h4>Historial de mensajes</h4>

                      {conversationDetail.history?.length > 0 ? (
                        <div className="conversation-messages">
                          {conversationDetail.history.map((message, index) => (
                            <div
                              className="conversation-message-pair"
                              key={index}
                            >
                              {message.user && (
                                <div className="conversation-message-user">
                                  <span>Usuario</span>
                                  <p>{message.user}</p>
                                </div>
                              )}

                              {message.assistant && (
                                <div className="conversation-message-assistant">
                                  <span>Asistente</span>
                                  <p>{message.assistant}</p>
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      ) : (
                        <div className="conversations-message">
                          Esta conversación todavía no tiene mensajes registrados.
                        </div>
                      )}
                    </div>
                  </>
                )}
              </section>
            )}

            <div className="conversations-pagination">
              <span>
                Mostrando {conversations.length} conversaciones
              </span>

              <button
                type="button"
                className="conversations-refresh"
                onClick={() => loadConversations(nextToken)}
                disabled={!nextToken || loading}
              >
                Siguiente
              </button>
            </div>
          </>
        )}
      </section>
    </>
  );
}

export default ConversationsPage;
