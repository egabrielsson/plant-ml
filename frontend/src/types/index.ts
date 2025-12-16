export interface User {
  id: string;
  name: string;
  email: string;
  role: 'admin' | 'user';
  avatar?: string;
}

export enum View {
  LANDING = 'LANDING',
  LOGIN = 'LOGIN',
  SCANNER = 'SCANNER',
  GARDEN = 'GARDEN',
  ADMIN = 'ADMIN'
}

export type ProcessImageRequest = {
  image: string;
};

export type ProcessImageResponse = {
  status: string;
  message: string;
  is_acceptable: boolean;
  issues: string[];
};

export interface LoginRequest {
  user_id: string;
}

export interface AuthResponse extends User {}

export interface ApiError {
  error: string;
}

export type PlantPrediction = {
  species_name: string;
  species_id: string;
  confidence: number;
};

export type PredictionItem = {
  prediction_id: string;
  rank: number;
  species_id: string;
  species_name: string;
  confidence: number;
};

export type PredictionGroup = {
  prediction_id: string;
  created_at: string;
  predictions: PredictionItem[];
};

export type MyPredictionsResponse = {
  predictions: PredictionGroup[];
};