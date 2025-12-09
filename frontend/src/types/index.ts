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

// Image quality types
export type CheckQualityRequest = {
  image: string;
};

export type CheckQualityResponse = {
  is_acceptable: boolean;
  issues: string[];
};

// Auth types
export type AuthResponse = {
  user_id: string;
  is_admin: boolean;

};

export type LoginRequest = {
  user_id: string;
};
