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
