function wait(durationMs) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, durationMs);
  });
}


export async function login({ email, password }) {
  await wait(400);

  if (!email) {
    throw new Error("Email is required to sign in.");
  }

  if (!password) {
    throw new Error("Password is required to sign in.");
  }

  return {
    id: "demo-user",
    name: "Demo Recruiter",
    email
  };
}


export function logout() {
  return true;
}
