export type ProcessImageRequest = {
  image: string;
};

export type ProcessImageResponse = {
  status: string;
  message: string;
  is_acceptable: boolean;
  issues: string[];
};

export type ApiError = {
  error: string;
};

// Auth types
export type AuthResponse = {
  user_id: string;
  is_admin: boolean;

};

export type LoginRequest = {
  user_id: string;
};
