import uuid
from google.cloud import storage
import os

def get_gcs_client():
    """Get GCS client with service account authentication."""
    # Use GOOGLE_APPLICATION_CREDENTIALS if set, otherwise use default credentials
    credentials_path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if credentials_path and os.path.exists(credentials_path):
        return storage.Client.from_service_account_json(credentials_path)
    else:
        # Try default credentials (if running on GCP or with default auth)
        return storage.Client()

def upload_to_gcs(file):
    """Uploads a Django InMemoryUploadedFile to GCS and returns a public URL."""
    client = get_gcs_client()
    bucket_name = os.environ.get("GCS_BUCKET_NAME")
    
    if not bucket_name:
        raise ValueError("GCS_BUCKET_NAME environment variable not set")

    bucket = client.bucket(bucket_name)

    blob_name = f"uploads/{uuid.uuid4()}_{file.name}"
    blob = bucket.blob(blob_name)

    # Upload
    blob.upload_from_file(
        file,
        content_type=file.content_type
    )

    # If bucket is public:
    public_url = f"https://storage.googleapis.com/{bucket_name}/{blob_name}"

    return public_url