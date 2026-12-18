import { useRef, useState } from 'react';

import { sendPlaygroundMessage } from '../services/conversationService';

function PlaygroundPage() {
  const [conversationId] = useState(
    () => `playground#${crypto.randomUUID()}`
  );

  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const messagesEndRef = useRef(null);

  async function handleSendMessage(event) {
    event.preventDefault();

    const message = input.trim();

    if (!message || loading) return;

    setInput('');
    setError('');
    setLoading(true);

    setMessages((previous) => [
      ...previous,
      {
        role: 'user',
        content: message,
      },
    ]);

    try {
      const response = await sendPlaygroundMessage(
        conversationId,
        message
      );

      if (!response.success) {
        throw new Error(
          response.error || 'No se pudo procesar el mensaje.'
        );
      }

      setMessages((previous) => [
        ...previous,
        {
          role: 'assistant',
          content: response.answer || 'El asistente no devolvió una respuesta.',
          metadata: {
            intent: response.intent,
            nextAction: response.next_action,
            leadStatus: response.lead_status,
          },
        },
      ]);
    } catch (err) {
      console.error('Error en Playground:', err);

      setError(
        err.message || 'No se pudo enviar el mensaje.'
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <div className="content-intro">
        <h2>Playground</h2>
        <p>
          Probá y evaluá el comportamiento de tus asistentes antes de
          habilitarlos en producción.
        </p>
      </div>

      <section className="playground-section">
        <div className="playground-header">
          <div>
            <h2>Chat de pruebas</h2>
            <p>
              Las interacciones se almacenan en un entorno aislado de producción.
            </p>
          </div>
        </div>

        <div className="playground-messages">
          {messages.length === 0 && (
            <div className="playground-empty">
              <p>Iniciá una conversación para probar tu asistente.</p>
            </div>
          )}

          {messages.map((message, index) => (
            <div
              key={index}
              className={`playground-message playground-message-${message.role}`}
            >
              <span>
                {message.role === 'user' ? 'Vos' : 'Asistente'}
              </span>

              <p>{message.content}</p>

              {message.role === 'assistant' && message.metadata && (
                <div className="playground-metadata">
                  {message.metadata.intent && (
                    <span>
                      Intención: {message.metadata.intent}
                    </span>
                  )}

                  {message.metadata.nextAction && (
                    <span>
                      Acción: {message.metadata.nextAction}
                    </span>
                  )}

                  {message.metadata.leadStatus && (
                    <span>
                      Estado del lead: {message.metadata.leadStatus}
                    </span>
                  )}
                </div>
              )}
            </div>
          ))}

          {loading && (
            <div className="playground-loading">
              El asistente está escribiendo...
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {error && (
          <div className="playground-error" role="alert">
            {error}
          </div>
        )}

        <form
          className="playground-form"
          onSubmit={handleSendMessage}
        >
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            placeholder="Escribí un mensaje..."
            rows={2}
            disabled={loading}
          />

          <button
            type="submit"
            disabled={loading || !input.trim()}
          >
            Enviar
          </button>
        </form>
      </section>
    </>
  );
}

export default PlaygroundPage;
