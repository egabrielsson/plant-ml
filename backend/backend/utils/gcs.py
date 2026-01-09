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


def file_exists_in_gcs(blob_name: str) -> bool:
    """Check if the given blob path exists in the configured GCS bucket.

    blob_name should be a path relative to the bucket root
    "models/resnet50_original.tar".
    """
    print("[gcs_utils] Checking existence of blob in GCS:", blob_name)
    try:
        if not blob_name:
            return False

        bucket_name = os.environ.get("GCS_BUCKET_NAME")
        print("[gcs_utils] Using bucket:", bucket_name)
        if not bucket_name:
            # Without the bucket configured we treat as not existing
            return False

        client = get_gcs_client()
        print("[gcs_utils] GCS client obtained")
        bucket = client.bucket(bucket_name)
        print("[gcs_utils] Bucket object obtained")
        blob = bucket.blob(blob_name)
        print("[gcs_utils] Blob existence check result:", blob.exists())
        return blob.exists()
    except Exception as e:
        # Be conservative: on any error, do not expose the entry
        print(f"[gcs_utils] ERROR checking blob existence: {type(e).__name__}: {e}")
        return False


def upload_training_image_to_gcs(file, species_name: str):
    """Upload a training image to GCS in the training/new_species folder structure."""
    client = get_gcs_client()
    bucket_name = os.environ.get("GCS_BUCKET_NAME")
    
    if not bucket_name:
        raise ValueError("GCS_BUCKET_NAME environment variable not set")

    bucket = client.bucket(bucket_name)
    
    # Normalize species name for folder (lowercase, underscores)
    folder_name = species_name.lower().replace(" ", "_")
    blob_name = f"training/new_species/{folder_name}/{uuid.uuid4()}_{file.name}"
    blob = bucket.blob(blob_name)

    blob.upload_from_file(file, content_type=file.content_type)

    return blob_name