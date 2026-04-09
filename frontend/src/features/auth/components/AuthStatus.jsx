export default function AuthStatus({ error, isAuthenticated, user }) {
  if (error) {
    return <p className="auth-status auth-status--error">{error}</p>;
  }

  if (!isAuthenticated) {
    return <p className="auth-status">Use the demo credentials flow to simulate sign-in.</p>;
  }

  return (
    <p className="auth-status auth-status--success">
      Signed in as <strong>{user.name}</strong> ({user.email})
    </p>
  );
}
