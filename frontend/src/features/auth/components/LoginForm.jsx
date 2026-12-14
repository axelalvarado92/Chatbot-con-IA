function LoginForm({ onSubmit, loading, error }) {
  return (
    <form className="auth-form" onSubmit={onSubmit}>
      <div className="form-field">
        <label htmlFor="email">Correo electrónico</label>
        <input
          id="email"
          name="email"
          type="email"
          placeholder="nombre@empresa.com"
          autoComplete="username"
          required
        />
      </div>

      <div className="form-field">
        <label htmlFor="password">Contraseña</label>
        <input
          id="password"
          name="password"
          type="password"
          placeholder="Ingresá tu contraseña"
          autoComplete="current-password"
          required
        />
      </div>

      {error && <p className="form-error">{error}</p>}

      <button
        className="primary-button"
        type="submit"
        disabled={loading}
      >
        {loading ? 'Ingresando...' : 'Iniciar sesión'}
      </button>
    </form>
  );
}

export default LoginForm;