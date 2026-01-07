export interface AuthResponse {
  user_id: string;
  is_admin: boolean;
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

export type ModelStatus = "ACTIVE" | "INACTIVE";

export type ModelVersion = {
  versionId: string;
  timestamp: string;
  accuracy: number;
  topK?: number;
  status: ModelStatus;
};

export type ModelPerformance = {
  versionId: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1Score: number;
  testSize: number;
  evaluatedAt: string;
  isActive: boolean;
};