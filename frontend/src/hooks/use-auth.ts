import { useMutation } from "@tanstack/react-query";
import { registerUser, loginUser } from "@/api/auth";
import { type AuthResponse, type LoginRequest } from "@/types";

/**
 * Wraps the POST request mutation for registering a new user using TanStack Query.
 */
export const useRegister = () => {
  return useMutation<AuthResponse, Error, void>({
    mutationKey: ["register"],
    mutationFn: registerUser,
  });
};

/**
 * Wraps the POST request mutation for logging in a user using TanStack Query.
 */
export const useLogin = () => {
  return useMutation<AuthResponse, Error, LoginRequest>({
    mutationKey: ["login"],
    mutationFn: loginUser,
  });
};
