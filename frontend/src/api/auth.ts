import type { ApiError, AuthResponse, LoginRequest } from "../types";

// POST request to register a new user
export const registerUser = async (): Promise<AuthResponse> => {
  const response = await fetch("/api/register/", {
    method: "POST",
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || "Registration failed");
  }

  return response.json();
};

// POST request to login with user ID
export const loginUser = async (data: LoginRequest): Promise<AuthResponse> => {
  const response = await fetch("/api/login/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || "Login failed");
  }

  return response.json();
};