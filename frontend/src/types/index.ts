export type ProcessImageRequest = {
  image: string;
};

export type ProcessImageResponse = {
  status: string;
  message: string;
};

export type ApiError = {
  error: string;
};

// Auth types
export type AuthResponse = {
  user_id: string;
};

export type LoginRequest = {
  user_id: string;
};
