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

// GET request to fetch current user info (admin status from server)
export const getCurrentUser = async (userId: string): Promise<AuthResponse> => {
  const response = await fetch(`/api/me/?userId=${userId}`, {
    method: "GET",
  });

  if (!response.ok) {
    const errorData = (await response.json()) as ApiError;
    throw new Error(errorData.error || "Failed to fetch user info");
  }

  return response.json();
};