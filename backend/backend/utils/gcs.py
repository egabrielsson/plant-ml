import uuid
from google.cloud import storage
import os

def upload_to_gcs(file):
    """Uploads a Django InMemoryUploadedFile to GCS and returns a public URL."""
    client = storage.Client()
    bucket_name = os.environ.get("GCS_BUCKET_NAME")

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