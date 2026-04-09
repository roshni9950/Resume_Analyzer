const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";


async function readJson(response) {
  const payload = await response.json();

  if (!response.ok) {
    throw new Error(payload.detail || "The request failed.");
  }

  return payload;
}


export async function getApiStatus() {
  const response = await fetch(`${API_BASE_URL}/`);
  return readJson(response);
}


export async function analyzeResume(file) {
  const formData = new FormData();
  formData.append("file", file);

  const response = await fetch(`${API_BASE_URL}/analyze`, {
    method: "POST",
    body: formData
  });

  return readJson(response);
}
