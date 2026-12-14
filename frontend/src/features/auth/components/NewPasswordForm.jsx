function NewPasswordForm({ onSubmit, loading, error }) {
  return (
    <form className="auth-form" onSubmit={onSubmit}>
      <div className="form-field">
        <label htmlFor="new-password">Nueva contraseña</label>
        <input
          id="new-password"
          name="newPassword"
          type="password"
          placeholder="Ingresá tu nueva contraseña"
          autoComplete="new-password"
          minLength={12}
          required
        />
      </div>

      <div className="form-field">
        <label htmlFor="confirm-password">
          Confirmar contraseña
        </label>
        <input
          id="confirm-password"
          name="confirmPassword"
          type="password"
          placeholder="Repetí la nueva contraseña"
          autoComplete="new-password"
          minLength={12}
          required
        />
      </div>

      {error && <p className="form-error">{error}</p>}

      <button
        className="primary-button"
        type="submit"
        disabled={loading}
      >
        {loading ? 'Actualizando...' : 'Guardar contraseña'}
      </button>
    </form>
  );
}

export default NewPasswordForm;