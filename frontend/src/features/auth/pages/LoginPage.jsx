import { useState } from "react";

import Button from "../../../shared/ui/Button";
import useDocumentTitle from "../../../shared/hooks/useDocumentTitle";
import AuthStatus from "../components/AuthStatus";
import useAuth from "../hooks/useAuth";


export default function LoginPage() {
  useDocumentTitle("Login | Resume Analyzer");

  // Keep the demo form state local to the login page.
  const [email, setEmail] = useState("demo@resume-analyzer.dev");
  const [password, setPassword] = useState("");

  const {
    error,
    isAuthenticated,
    isLoading,
    signIn,
    signOut,
    user
  } = useAuth();

  async function handleSubmit(event) {
    event.preventDefault();
    await signIn({ email, password });
  }

  return (
    <section className="panel auth-page">
      <div className="panel-heading">
        <h2>Auth Feature Example</h2>
        <span className="mini-badge">Feature: auth</span>
      </div>

      <p className="feature-copy">
        This page demonstrates how authentication pages, hooks, services, and components can stay
        inside a self-contained feature folder.
      </p>

      <AuthStatus error={error} isAuthenticated={isAuthenticated} user={user} />

      <form className="auth-form" onSubmit={handleSubmit}>
        <label className="form-field" htmlFor="email">
          <span>Email</span>
          <input
            id="email"
            className="input"
            name="email"
            type="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
          />
        </label>

        <label className="form-field" htmlFor="password">
          <span>Password</span>
          <input
            id="password"
            className="input"
            name="password"
            type="password"
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            placeholder="Type any password"
          />
        </label>

        <div className="auth-actions">
          <Button disabled={isLoading} type="submit">
            {isLoading ? "Signing in..." : "Sign In"}
          </Button>
          <Button
            disabled={!isAuthenticated}
            onClick={signOut}
            type="button"
            variant="secondary"
          >
            Sign Out
          </Button>
        </div>
      </form>
    </section>
  );
}
