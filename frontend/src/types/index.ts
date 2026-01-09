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
  versionNumber: number;
  timestamp: string;
  accuracy?: number;
  f1Score?: number;
  topK?: number;
  status: ModelStatus;
};

// Teammate's model performance types
export type ModelPerformance = {
  versionId: string;
  versionNumber: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1Score: number;
  testSize: number;
  evaluatedAt: string;
  isActive: boolean;
};

// Training pipeline types
export type TrainingUploadResponse = {
  message: string;
  species_id: string;
  species_name: string;
  uploaded_count: number;
  files: { filename: string; gcs_path: string }[];
};

export type PendingSpecies = {
  species_id: string;
  species_name: string;
  is_original: number;
  created_at: string;
  pending_images: number;
};

export type TrainingStatusResponse = {
  pending_species: PendingSpecies[];
  total_pending_images: number;
  total_used_images: number;
};

export type RetrainResponse = {
  message: string;
  result?: {
    status: string;
    trained_species?: Array<{
      species_id: string;
      species_name: string;
      num_images: number;
      threshold: number;
      accuracy: number;
    }>;
    total_prototypes?: number;
  };
};

export type AcceptModelResponse = {
  message: string;
  result?: {
    status: string;
    message: string;
    prototypes_copied?: number;
  };
};

export type ReloadModelResponse = {
  status: string;
  message: string;
  species_count: number;
  prototype_count: number;
};
