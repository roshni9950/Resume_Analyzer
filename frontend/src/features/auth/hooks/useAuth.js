import { useMemo, useState } from "react";

import { login, logout } from "../services/authService";


export default function useAuth(initialUser = null) {
  // Track the current signed-in user for the feature.
  const [user, setUser] = useState(initialUser);

  // Surface loading and error state to the page.
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState("");

  const isAuthenticated = useMemo(() => Boolean(user), [user]);

  async function signIn(credentials) {
    setIsLoading(true);
    setError("");

    try {
      const nextUser = await login(credentials);
      setUser(nextUser);
      return nextUser;
    } catch (requestError) {
      const message = requestError instanceof Error
        ? requestError.message
        : "Unable to sign in with the provided credentials.";
      setError(message);
      throw requestError;
    } finally {
      setIsLoading(false);
    }
  }

  function signOut() {
    logout();
    setUser(null);
    setError("");
  }

  return {
    user,
    isAuthenticated,
    isLoading,
    error,
    signIn,
    signOut
  };
}
